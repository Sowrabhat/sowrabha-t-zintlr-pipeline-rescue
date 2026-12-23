# Pipeline Rescue | Daily revenue report

The sample report now counts **10,442 order lines** and **₹107,415,790.70** in revenue. The original reported ₹131,230,380.00. Repeated transmissions and matches to multiple catalogue versions explain most of the 18.15% reduction.

## Install and run

Use Python 3.9+ from the repository root. The report uses pandas and the standard library. The tests use pytest.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run_report.py sample/ --out output/
```

The input folder must contain `orders.csv`, `products.csv` and `fx_rates.csv`. The command writes three files.

| Output | Contents |
| --- | --- |
| `daily_revenue.csv` | Distinct orders, units and INR revenue by India date and category |
| `top_products.csv` | Top 20 SKUs by unrounded revenue, with smaller SKUs first on ties |
| `summary.json` | Line counts, orders, units, revenue and the first and last reporting days |

## Test

```bash
python -m pytest -q
python make_data.py big/ --lines 1000000
REPORT_SCALE_DATA=big/ python -m pytest -q tests/test_scale.py --durations=1
python run_report.py big/ --out output/big/
```

The default run passes 18 tests and skips the scale test. Set `REPORT_SCALE_DATA` to enable it. The separate scale test runs the CLI with a 60-second timeout, checks the input size and reconciles the line counts.

## What changed the numbers

Each percentage compares the sample's `revenue_inr` with the preceding version, in commit order. Each step has a different starting total. A 0% change can still mean a different day, rank or category.

| Issue | Root cause and correction | Test in `tests/test_regressions.py` | Revenue change |
| --- | --- | --- | ---: |
| REV-1 | `report/clean.py` counted earlier transmissions. Keep the last row per line ID before checking status. `report/build.py` now computes exclusions from distinct lines. | `test_last_row_per_line` | −9.4154% |
| REV-2 | `report/clean.py` excluded `refund` but let `refunded` and pending payments through. Count only paid, shipped and delivered lines. | `test_only_settled_statuses` | −3.9646% |
| REV-3 | `report/timeutil.py` treated a UTC clock reading as local time. Convert the instant to UTC+05:30 before taking the date. | `test_india_midnight` | 0% |
| REV-4 | The inner join in `report/catalogue.py` dropped absent SKUs. Retain unmatched lines under `UNKNOWN`. | `test_unlisted_sku` | +0.0144% |
| REV-4 | In `report/catalogue.py`, joining on SKU alone matched every catalogue version. A backward as-of join picks the latest version effective at the order instant. Earlier pre-orders stay `UNKNOWN`. | `test_category_at_order_time` | −5.3254% |
| REV-5 | `report/fx.py` took the latest rate in the file. Use the latest rate for that currency on or before the India day. A Saturday sale can use Friday's rate. | `test_rate_on_or_before_india_day` | −0.6350% |
| REV-6 | `report/money.py` truncated each line to whole rupees. Keep fractions through aggregation. The two-line example now returns ₹600.47. | `test_keep_fractional_rupees` | +0.0041% |
| Ranking | `report/build.py` rounded totals before sorting. Rank first and format the output afterwards. | `test_rank_before_rounding` | 0% |
| CSV | `report/build.py` joined fields with commas. Use `csv.writer` to quote commas and embedded quotes correctly. | `test_csv_escaping` | 0% |
| Precision | Binary floats broke exact ties such as 3 × 0.10 and 0.30. `report/load.py` and `report/build.py` read rates and prices directly as `Decimal`. | `test_exact_decimal_tie` | 0% |

## Timings

Each cell records one run in a Linux x86-64 sandbox with Python 3.12.16 and pandas 2.2.3. Each version ran in a fresh Python process on the same files. A timer using `time.perf_counter()` around `subprocess.run()` included startup, reads, processing and writes. Data generation and profiling ran separately.

| Input | Original `95d5b9f` | Optimized `536f116` |
| --- | ---: | ---: |
| Sample, 12,123 rows | 5.78 s | 1.42 s |
| Generated with default seed 7, 1,007,936 rows | Stopped at 60 s | 28.86 s |

The large run counted 869,441 lines and excluded 57,482. Together they account for all 926,923 distinct lines. The 60-second limit stopped the original run before it finished.

### REV-7 performance investigation

On the original sample, `enrich` took 12.91 of the 13.32 seconds spent inside `run` under the profiler. Exchange-rate lookup alone took 7.91 seconds. Profiling adds overhead and nested times overlap. The table compares each function immediately before and after its optimization, starting with the corrected version at `c879c3e`.

| Cause | Change | Sample profile | Revenue change |
| --- | --- | ---: | ---: |
| `report/fx.py` filtered and sorted rates for each foreign sale. | Sort once, group by currency and use binary search to find the last eligible rate. | `rate_to_inr` 10.335 → 0.017 s | 0% |
| `report/build.py` scanned every line for each SKU. | Accumulate units, revenue and distinct order IDs for every SKU in one pass. | `top_products` 0.156 → 0.011 s | 0% |
| `report/build.py` created a pandas Series per line. | Iterate over named tuples with `itertuples(index=False)`. | `enrich` 3.015 → 0.554 s | 0% |

To profile a version, run these commands from its root.

```bash
python -m cProfile -o report.prof run_report.py sample/ --out output/profile/
python -c 'import pstats; pstats.Stats("report.prof").strip_dirs().sort_stats("cumulative").print_stats("enrich|rate_to_inr|top_products|iterrows")'
```

## Verification and assumptions

- The seven supplied tests are unchanged. All 11 added regular tests failed on the original code and passed on the final version. `test_top_products_in_one_pass` uses a one-pass iterator to catch repeated scans. `test_million_lines_under_60_seconds` checks the end-to-end time limit.
- All three sample outputs matched byte for byte across the three speed changes. The sample has 11,116 distinct lines, with 10,442 counted and 674 excluded. The 40 counted lines in `UNKNOWN` still contribute revenue.
- File order determines the last transmission. A catalogue version applies from its exact UTC start time. Assume one version per SKU and start time and one rate per currency and date. INR uses a rate of 1. A missing prior foreign rate raises an error to prevent a sale being priced using a future rate.

## Production checks and larger exports

Run the boundary tests on every change and the scale test nightly on a fixed machine. Reconcile revenue against settled payments by date and currency. Alert on mismatched line counts, duplicate catalogue keys, rising unknown-category rates, stale FX rates and runtime regressions.

At 100 million rows, the in-memory DataFrames, line dictionaries and order-ID sets would be the main constraint. Preserve the source row number, partition by line ID and keep the last transmission globally for each line before filtering by status. Join to catalogue validity intervals and a currency-day lookup table. Compute exact distinct orders by deduplicating each group and order-ID pair across partitions. Publish the report only after reconciliation.
