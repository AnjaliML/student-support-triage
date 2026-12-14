# A four-week forecast

Day 0 is the start of a module presentation. At the end of day 27, ask which learners still registered will unregister from their selected module on days 28 through 55, inclusive. A recorded exit from one module says nothing definite about leaving university or the reason for leaving.

## From registrations to people

[The UCI archive](https://doi.org/10.24432/C5KK69) includes the data dictionary in `OULAD.names`. The analysis reads only `studentRegistration.csv` and `studentVle.csv`. Both original table hashes are pinned in [study.py](study.py).

| Step | Records excluded | Remaining |
|---|---:|---:|
| All registrations | — | 32,593 |
| Registration date unknown | 45 | 32,548 |
| Registered after day 27 | 18 | 32,530 |
| Already unregistered by day 27 | 5,002 | 27,528 |
| Additional eligible registrations | 2,693 | 24,835 |

Use the first eligible presentation for each learner. For two eligible modules starting in the same presentation, choose the alphabetically first module code. This arbitrary but reproducible tie-break keeps a person in one split and gives them one place at most. It changes the population over time and excludes returners already counted. The selected module can differ from the one where help would have mattered most.

A missing unregistration day counts as no recorded exit during the horizon. The earliest module end in these data is well beyond day 55. The target uses dated unregistrations only. Final grades and classifications play no part.

## What is known on day 27?

Join on learner, module and presentation together. Sum positive click counts by day, keeping days 0 through 27. An active day has at least one recorded click. Multiple resources accessed on the same day still count as one active day. Keep learners with no clicks by joining activity back to the eligible population.

* **Recency** is 27 minus the last active day, with 28 assigned to someone with no activity in the window.
* **Frequency** is four separate counts of active days in successive seven-day periods.
* **Volume** is the natural logarithm of one plus the number of clicks, calculated once for the full window and once for its final week.

For example, a learner with two clicks on day 0 and ten on day 27 has gap zero, weekly counts (1, 0, 0, 1), twelve clicks overall and ten in the last week. A click on day 28 changes none of these values. [The tests](tests/test_study.py) include this artificial case.

A zero may reflect offline study or how a module was taught. Platform activity is a proxy. Event dates also give no guarantee about reporting delays. A live system would need timestamped snapshots and checks on data availability.

## Chronological check

| Presentations | Purpose | Learners | Recorded exits in window |
|---|---|---:|---:|
| 2013B and 2013J | Fit | 11,685 | 380 |
| 2014B | Select a model | 5,546 | 218 |
| 2014J | Evaluate | 7,604 | 252 |

B and J refer to February and October starts. Only 2013 data are used to estimate means, scales and model parameters. The gap rule ranks longest gaps first. The fitted alternatives are standardised logistic regression with L2 regularisation and a histogram gradient boosting classifier with 80 iterations and at most nine leaves per tree. Neither uses identifiers, personal characteristics or module codes as predictors. Module codes are used for linkage, allocation and diagnostics.

Capacity is an illustrative constraint. Round 10% of the cohort down to whole places. Rank scores from highest to lowest, breaking ties with a shared seeded permutation. Among the two fitted models, retain the one covering most recorded exits on the pooled validation list, preferring logistic regression in a tie. Regression and the recency rule each included 26 of 218 exits in 554 places. Boosted trees included 23. Freeze both fits before scoring 2014J. Average precision in the summary describes the full ranking, independent of the chosen capacity.

For the paired bootstrap, resample learners from the test cohort with replacement, keep their paired scores, rerank to the same capacity and use a fresh shared tie-break per draw. The interval uses the 2.5th and 97.5th percentiles. It measures variation within that intake under independent learner sampling. It omits shared module effects and uncertainty from fitting and model choice.

## Allocation sensitivity

For each module, multiply the total budget by its fraction of eligible learners. Allocate the integer parts first, then one place apiece to the largest remaining fractions, breaking ties alphabetically. Use the original ranking within each module. The slider shows separate calculations for whole percentages from 1 to 30. Rounding can cause a module to lose a place as the overall budget grows.

These alternative budgets and allocations are descriptive. The allocation comparison was devised after examining test results. No new validation sample remains. An equal selection rate does not establish equitable access or equal benefit. Before a trial, check coverage with teaching teams and students, document consent and safeguards, and test the fixed rules prospectively. Any impact study should measure outcomes for everyone offered support, including those who decline.

Source for the derived aggregates is the Open University Learning Analytics dataset by Kuzilek, Hlosta and Zdrahal (2015), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
