"""Rebuild the outreach comparison from two public OULAD tables."""
import argparse
import hashlib
import json
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parent
URL = "https://archive.ics.uci.edu/static/public/349/open+university+learning+analytics+dataset.zip"
HASHES = {
    "studentRegistration.csv": "bbc87a0de1fe2a9ec6decce1ca6c1a02cf17b54ad3bdcc673fc6413b41c61d47",
    "studentVle.csv": "52668253d876c5becbcb72185977152700cecab2942aca807fecc3dd54b937f0",
}
SEED = 73
BUDGET = 10


def source(path):
    """Accept a local archive or cache the public download for repeat runs."""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            tmp = Path(temp.name)
        try:
            with urllib.request.urlopen(URL, timeout=120) as response, tmp.open("wb") as out:
                shutil.copyfileobj(response, out)
            verify(tmp)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    return path


def verify(path):
    with zipfile.ZipFile(path) as archive:
        for name, expected in HASHES.items():
            with archive.open(name) as data:
                if hashlib.file_digest(data, "sha256").hexdigest() != expected:
                    raise ValueError(f"Unexpected {name}. Check the UCI release.")


def cohort(path):
    verify(path)
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path) as archive, duckdb.connect() as db:
        db.execute("SET threads=2")
        for table, name in zip(["registrations", "activity"], HASHES):
            file = Path(tmp) / name
            with archive.open(name) as data, file.open("wb") as out:
                shutil.copyfileobj(data, out)
            db.read_csv(str(file), na_values="?").create_view(table)
        flow = db.sql("""
            SELECT count(*) AS registrations,
                   count(*) FILTER (WHERE date_registration IS NULL) AS unknown_start,
                   count(*) FILTER (WHERE date_registration > 27) AS late_start,
                   count(*) FILTER (WHERE date_registration <= 27 AND date_unregistration <= 27)
                       AS left_by_cutoff
            FROM registrations
        """).df().iloc[0].to_dict()
        frame = db.sql((ROOT / "cohort.sql").read_text()).df()
    if not frame.id_student.is_unique or frame.isna().any().any():
        raise ValueError("Expected one complete row per person")
    flow["other_eligible_records"] = flow["registrations"] - sum(
        flow[key] for key in ("unknown_start", "late_start", "left_by_cutoff")
    ) - len(frame)
    flow["people"] = len(frame)
    return frame, flow


def features(frame):
    x = frame[["gap", "week1", "week2", "week3", "week4"]].copy()
    x["log_clicks"] = np.log1p(frame.clicks)
    x["log_recent"] = np.log1p(frame.recent_clicks)
    return x


def size(n, pct):
    return max(1, n * pct // 100)


def order(scores, tie):
    return np.lexsort((tie, -np.asarray(scores, dtype=float)))


def rankings(frame, models):
    scores = {"recency": frame.gap.to_numpy()}
    for name, model in models.items():
        scores[name] = model.predict_proba(features(frame))[:, 1]
    tie = np.random.default_rng(SEED).permutation(len(frame))
    return scores, {name: order(s, tie) for name, s in scores.items()}


def evaluate(frame, models):
    y = frame.event.to_numpy()
    scores, ranks = rankings(frame, models)
    rows, metrics = [], {}
    for name, rank in ranks.items():
        cumulative = y[rank].cumsum()
        for pct in range(1, 31):
            k = size(len(y), pct)
            rows.append(dict(method=name, pct=pct, k=k, hits=int(cumulative[k-1])))
        metrics[name] = dict(
            hits=int(cumulative[size(len(y), BUDGET)-1]),
            average_precision=round(float(average_precision_score(y, scores[name])), 5),
        )
    return dict(n=len(y), events=int(y.sum()), rows=rows, metrics=metrics), ranks


def sensitivity(frame, models, chosen, repeats=1000):
    """Paired test-set resamples, fixed fits, recomputed rankings and fresh ties."""
    y = frame.event.to_numpy()
    scores, _ = rankings(frame, models)
    rng = np.random.default_rng(SEED)
    n, k = len(frame), size(len(frame), BUDGET)
    differences = []
    for _ in range(repeats):
        sample = rng.integers(n, size=n)
        tie = rng.permutation(n)
        def hits(method):
            top = order(scores[method][sample], tie)[:k]
            return int(y[sample[top]].sum())
        differences.append(hits(chosen) - hits("recency"))
    return np.percentile(differences, [2.5, 97.5]).round(1).tolist()


def proportional_list(test, rank, k):
    """Largest remainders give exactly k places across modules."""
    groups = test.code_module.to_numpy()
    names, totals = np.unique(groups, return_counts=True)
    counts, remainders = np.divmod(totals * k, len(test))
    counts[np.argsort(-remainders, kind="stable")[:k - counts.sum()]] += 1
    chosen = np.zeros(len(test), dtype=bool)
    for module, quota in zip(names, counts):
        chosen[rank[groups[rank] == module][:quota]] = True
    return chosen


def compare(frame):
    term = frame.code_presentation
    train = frame[term.isin(["2013B", "2013J"])]
    valid = frame[term == "2014B"]
    test = frame[term == "2014J"].reset_index(drop=True)
    if len(train) + len(valid) + len(test) != len(frame) or not frame.id_student.is_unique:
        raise ValueError("Unexpected cohort or overlapping students")
    models = {
        "logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
        "boosting": HistGradientBoostingClassifier(
            max_iter=80, max_leaf_nodes=9, learning_rate=0.06,
            min_samples_leaf=50, early_stopping=False, random_state=SEED
        ),
    }
    with threadpool_limits(limits=1):
        for model in models.values():
            model.fit(features(train), train.event)
        validation, _ = evaluate(valid, models)
        chosen = max(models, key=lambda name: validation["metrics"][name]["hits"])
        result, ranks = evaluate(test, models)
        result["selected"] = chosen
        interval = sensitivity(test, models, chosen)
    k = size(len(test), BUDGET)
    # Exploratory only. Reallocate the same budget without using outcomes.
    for row in result["rows"]:
        mask = proportional_list(test, ranks[row["method"]], row["k"])
        row["proportional_hits"] = int(test.event[mask].sum())
    labels = np.zeros(len(test), dtype=int)
    labels[ranks["recency"][:k]] += 1
    labels[ranks[chosen][:k]] += 2
    overlap = {}
    for i, group in enumerate(["neither", "recency_only", "model_only", "both"]):
        overlap[group] = dict(n=int((labels == i).sum()), events=int(test.event[labels == i].sum()))
    proportional = proportional_list(test, ranks[chosen], k)
    by_module = []
    for module, group in test.groupby("code_module"):
        picked = labels[group.index] >= 2
        by_module.append(dict(module=module, n=len(group), picked=int(picked.sum()),
                              median_days=float(group.active_days.median()),
                              proportional=int(proportional[group.index].sum())))
    summary = dict(train=dict(n=len(train), events=int(train.event.sum())),
                   validation={k: v for k, v in validation.items() if k != "rows"},
                   test={k: v for k, v in result.items() if k != "rows"},
                   extra_hits_interval=interval, overlap=overlap, modules=by_module,
                   proportional_hits=int(test.event[proportional].sum()))
    return result, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ROOT / ".cache" / "oulad.zip")
    args = parser.parse_args()
    frame, flow = cohort(source(args.archive))
    data, summary = compare(frame)
    summary["flow"] = flow
    output = ROOT / "results"
    output.mkdir(exist_ok=True)
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    pd.DataFrame(data["rows"]).to_csv(output / "capacity.csv", index=False)
    template = (ROOT / "demo.template.html").read_text(encoding="utf-8")
    if template.count("__DATA__") != 1:
        raise ValueError("Expected one data slot")
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "index.html").write_text(
        template.replace("__DATA__", json.dumps(data, separators=(",", ":"))), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
