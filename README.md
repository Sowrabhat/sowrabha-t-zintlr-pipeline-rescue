# Daily revenue report

The corrected sample has **10,442 counted lines** and **₹107,415,790.70** in revenue. The original counted 12,513 lines and reported ₹131,230,380.00. Repeated transmissions and catalogue versions explain most of the 18.15% reduction.

## Install, run and test

Use Python 3.9+ from the repository root. The job uses pandas and the standard library. The tests also use pytest.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run_report.py sample/ --out output/
python -m pytest -q
```

On Windows, activate the environment with `.venv\Scripts\activate`. The command writes `daily_revenue.csv`, `top_products.csv` and `summary.json`. Twenty tests run by default. The additional scale test requires a generated export.

```bash
python make_data.py big/ --lines 1000000
python run_report.py big/ --out output/
REPORT_SCALE_DATA=big python -m pytest -q
```

In PowerShell, set `$env:REPORT_SCALE_DATA = "big"` before running pytest.

## Findings and proof

Each percentage is the change in the sample's total revenue against the preceding step, in commit order. The effects interact. For example, the India-day correction shifts revenue between days, and later determines which exchange rate applies. Tests are in `tests/test_regressions.py` and `tests/test_scale.py`.

| Issue | Cause and fix | Regression test | Change |
| --- | --- | --- | ---: |
| REV-1 | `clean.py` counted earlier transmissions. Keep the last row by line ID before filtering. `build.py` now subtracts counted lines from distinct lines for exclusions. | `test_last_row_per_line` | −9.4154% |
| REV-2 | `clean.py` excluded a few strings including `refund`, missing `refunded` and pending payments. Allow only the three settled statuses. | `test_only_settled_statuses` | −3.9646% |
| REV-3 | `timeutil.py` relabelled a UTC clock as IST. Convert the instant to UTC+05:30 before taking its date. | `test_india_midnight` | 0% |
| REV-4 | `catalogue.py` used an inner join that discarded absent SKUs. Keep unmatched lines under UNKNOWN. | `test_unlisted_sku` | +0.0144% |
| REV-4 | A SKU-only join attached every version, including future ones. A backward as-of join picks one version including exact starts. Pre-orders stay UNKNOWN. | `test_category_at_order_time` | −5.3254% |
| REV-5 | `fx.py` always took the newest rate in the file. Search within the currency at or before the India date. | `test_rate_on_or_before_india_day` | −0.6350% |
| REV-6 | `money.py` truncated each line to whole rupees. Keep fractions through aggregation. The reported example now gives ₹600.47. | `test_keep_fractional_rupees` | +0.0041% |
| Ranking | `build.py` rounded before ranking. Sort by exact total and then SKU. Decimal arithmetic also protects true ties. | `test_rank_before_rounding`, `test_exact_decimal_tie` | 0% |
| CSV | `build.py` joined fields with commas and lost column boundaries. Use the CSV writer. | `test_csv_escaping` | 0% |
| REV-7 | `fx.py` repeatedly filtered and sorted. `build.py` created a Series per line and rescanned all records for every SKU. Index rates, reuse times and accumulate totals together. | `test_million_rows_within_a_minute` | 0% |

## Timings

Elapsed seconds for fresh Python processes, timed with `time.perf_counter()` around `subprocess.run(..., check=True)`. Each measurement includes startup, reads and writes. Input generation and profiling are separate. The baseline is the unchanged first commit. Both versions read the same exports. Linux, AMD EPYC 9V74, Python 3.12.16, pandas 2.2.3. These are individual runs and can vary with host load.

| Input | Original | Fixed |
| --- | ---: | ---: |
| Sample, 12,123 rows | 2.80 s | 0.68 s |
| Default seed 7, 1,007,936 rows | 218.51 s | 6.43 s |

The large export has 926,923 distinct lines, of which 869,441 count. The original failed the separate 60-second test. The full baseline timing above ran to completion.

To inspect the hotspots, run the following in each checkout.

```bash
python -m cProfile -o report.prof run_report.py sample/ --out output/
python -c "import pstats; pstats.Stats('report.prof').sort_stats('cumulative').print_stats('report/', 18)"
```

On the original sample, `run` took 5.725 profiled seconds. Of those, `enrich` took 5.494 and FX lookup alone took 3.418. Profiler overhead makes these figures larger than the elapsed times above. The following measurements compare successive performance changes after correcting the business rules.

| Change | Sample profile, cumulative seconds |
| --- | --- |
| Sort rates once per currency and use binary search | FX lookup fell from 3.962 to 0.008 |
| Accumulate by SKU in a dictionary | `top_products` fell from 0.139 to 0.007 |
| Reuse UTC timestamps and process tuples once for all totals | `enrich` alone took 1.519 before. The combined `aggregate` took 0.052 after. |

## Verification and assumptions

- All seven supplied tests are unchanged. Regression cases were run against the original, including the failed scale check. The full suite passed with the generated file. The sample CSVs and summary matched byte for byte before and after the speed work. An independent check using Python dictionaries and direct eligible-date comparisons matched every output row and summary field for the sample and three other seeds.
- The export is in send order. Status and ID comparisons are exact. An empty result gives header-only CSVs, zero totals and null day bounds. A missing prior foreign rate raises an error. Using a future rate would silently misprice a sale.
- Assume a single catalogue version per SKU and start time, and one rate per currency and day. Equal keys, if supplied, use the last source row after a stable sort. Exact decimal totals are ranked before rounding. Output uses round-half-even. JSON revenue is numeric, so a trailing zero may be omitted.

## Production checks and scale

Reconcile distinct lines with counted plus excluded lines. Compare settlement totals independently by day and currency. Track duplicate share, unknown SKUs, FX age, join row counts and elapsed time. Validate lookup key uniqueness and time zones on ingestion. Run the small boundary tests on every change and the million-line check on a fixed nightly runner.

At 100 million rows the in-memory DataFrames and distinct-order sets become the constraint. Preserve the input row number while landing partitioned files. Reduce each line ID to its highest row number across partitions before status filtering. Join against effective catalogue intervals and a currency-day rate table, then aggregate by day/category and SKU. Deduplicate order IDs per group before counting across partitions. Publish a versioned snapshot only after reconciliation.
