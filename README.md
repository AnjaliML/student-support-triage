# Which students would a support team reach?

Suppose a team has time for 760 check-ins across seven modules. Should it start with the learners who have been away from the study platform longest, or use a model to draw up the list?

On a later intake of 7,604 learners, logistic regression put **51 of the 252 people who withdrew** on the list. The simple rule found **49**. The two lists shared 673 names. Where the remaining places went proved more interesting than the choice of algorithm.

[Explore the live demo](https://anjaliml.github.io/student-support-triage/) · [Read the worked notebook](walkthrough.ipynb) · [Inspect the SQL](cohort.sql) · [Check the counts](results/summary.json)

Try the 10% budget first. Keep the model fixed and switch from one list to sharing places by module size. For offline use, download [the HTML file](docs/index.html) and open it in a browser. It contains only aggregate results.

![One pooled list assigns 266 places to GGG, compared with 71 when places follow module size. Logistic regression covers 51 and 68 later withdrawals respectively.](docs/allocation.png)

## What changed when the same places were shared differently?

The median learner in module GGG used the platform on four of the first 28 days. In FFF the median was fourteen days. A quiet week may have a different meaning in the two modules. The pooled model gave GGG 266 places out of 760, even though GGG accounted for just 712 of the 7,604 learners.

An alternative is to divide the places in proportion to enrolment, then rank learners within each module. The number of check-ins stays fixed.

| How the list was drawn up | One list | By module size |
|---|---:|---:|
| Longest gap since activity | 49 | 66 |
| Logistic regression | 51 | 68 |
| Gradient boosted trees | 45 | 53 |

Each cell counts learners on the list who withdrew from their selected module over the next 28 days. A random list of this size would contain about 25 on average.

**The second column of results is exploratory.** The allocation question came up while inspecting the test cohort. A future comparison should fix the two allocation rules in advance and try both on a fresh intake. Even 68 leaves 184 withdrawals outside the list. Keep support open to anyone who asks.

## How much did the model add?

For the pooled list, 46 later withdrawals appeared on both lists, five only on the regression list and three only on the recency list. Of the 760 people selected by regression, 709 did not withdraw during the window. They may still have welcomed a check-in.

Across 1,000 paired resamples of the later intake, the middle 95% of differences ran from **four fewer to seven more** withdrawals on the regression list. That gives little reason to prefer a fitted model over recency alone. The resampling holds the fitted models fixed and cannot account for changes between intakes.

No one was contacted in this study. Testing whether outreach helps would require a separate evaluation of an actual offer of support. These historical rankings should never decide access to services.

## Reproduce the study

Use Python 3.12 in the repository root. The first run downloads the [UCI archive](https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset) and needs about 1 GB of free working space. The two input tables are checked by SHA-256. Only the downloaded archive is cached. To use an existing copy, run `python study.py --archive /path/to/oulad.zip` instead.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python study.py
python -m unittest discover -s tests -v
python figure.py
```

The analysis builds [the capacity table](results/capacity.csv), [summary](results/summary.json) and [interactive page](docs/index.html). The optional figure step uses a full TeX Live installation if LaTeX and dvipng are available, otherwise Matplotlib's bundled fonts.

### Run the notebook

The saved notebook is readable on GitHub. To run it locally, keep the same virtual environment active and start JupyterLab from the repository root.

```sh
python -m pip install jupyterlab ipykernel
python -m jupyterlab walkthrough.ipynb
```

Choose the Python 3 kernel from this environment and run all cells in order. The first code cell uses `.cache/oulad.zip` if present. For an offline run, place the UCI archive there first. The notebook recalculates the results in memory. Use `python study.py` to rebuild the files.

[Methods and data notes](METHODS.md) document the cohort, prediction window, tests and limits.

## Source and attribution

Kuzilek, J., Hlosta, M. and Zdrahal, Z. (2015). [Open University Learning Analytics dataset](https://doi.org/10.24432/C5KK69). UCI Machine Learning Repository. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

This independent analysis filters registrations, aggregates activity by day and derives a new four-week outcome. The tables, chart and demo report transformed aggregates. No student-level files, fitted models or lists are distributed. No endorsement by the data providers is implied.
