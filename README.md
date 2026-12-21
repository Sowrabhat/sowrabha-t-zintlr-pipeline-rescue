# Pipeline Rescue

## Background
An online shop sells in India and abroad. Every night a Python job, `run_report.py`, reads the day's export from
the shop system and writes the **daily revenue report** that finance, the category managers and the management
dashboard use.

The job runs, and its tests pass. But the people who use the report have stopped trusting it: the numbers are wrong
in several ways (see [ISSUES.md](ISSUES.md)), and since the volume grew it is so slow that month-end runs time out.

You've just joined the data team and the report is yours now. Your job: **find the root causes, fix them, and
make the job fast**, without breaking what already works.

## What you get

| file | what it is |
|---|---|
| [`run_report.py`](run_report.py) | the job: `python run_report.py <data folder> --out <folder>` |
| [`report/`](report/) | the code of the job (loading, cleaning, time, products, fx, money, building the files) |
| [`tests/test_existing.py`](tests/test_existing.py) | the existing tests. They pass, but they don't catch the reported problems |
| [`ISSUES.md`](ISSUES.md) | what the users reported |
| [`sample/`](sample/) | a small export (~12,000 order lines) with all three input files |
| [`make_data.py`](make_data.py) | makes a data folder of any size, e.g. `python make_data.py big/ --lines 1000000` |
| `requirements.txt` | pandas, pytest |

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q                                   # the existing tests pass
python run_report.py sample/ --out output/            # a few seconds
python make_data.py big/ --lines 1000000              # then try the job on big/ ... and wait
```
Python 3.9+.

## The data
A data folder has three CSV files.

**`orders.csv`**: one row per order line, as sent by the shop system.

| column | meaning |
|---|---|
| `order_line_id` | id of the line, e.g. `O3100457-2` |
| `order_id` | id of the order the line belongs to. All lines of an order have the same `ordered_at` and `currency` |
| `ordered_at` | when the order was placed, **UTC**, always written like `2026-02-01T19:10:00Z` |
| `sku` | the product |
| `qty` | number of units (a whole number, at least 1) |
| `unit_price` | price of one unit in `currency`, e.g. `199.99` |
| `currency` | `INR`, `USD`, `EUR`, `GBP` or `AED` |
| `status` | `paid`, `shipped`, `delivered`, `refunded`, `cancelled` or `payment_pending` |

**`products.csv`**: the product catalogue, with its **history**. A product can have several rows (versions),
because names and categories change over time. Rows are in no particular order.

| column | meaning |
|---|---|
| `sku` | the product |
| `valid_from` | from when this version applies, **UTC**, same format as `ordered_at` |
| `product_name`, `category` | the product's name and category in this version |

**`fx_rates.csv`**: exchange rates.

| column | meaning |
|---|---|
| `date` | the day the rate is for, `YYYY-MM-DD` |
| `currency` | `USD`, `EUR`, `GBP` or `AED` |
| `rate_to_inr` | how many rupees one unit of the currency is worth on that day |

Rates are published on **working days only**: weekends, holidays and some other days have no row. The file can
contain rates for days after the last order.

## The business rules (this is the spec)
These are the rules agreed with finance. Where the current code does something else, the rules win.

1. **Re-sent lines.** The shop system sends a row each time a line changes (status update, quantity correction), and
   sometimes sends the same row again by mistake. `orders.csv` is in the order the rows were sent.
   **For each `order_line_id`, only its last row in the file counts**; the earlier rows are replaced by it.
   Two different `order_line_id`s are two different lines, even if everything else is the same (a customer can
   buy the same product twice in one order).
2. **Status.** A line counts only if the status of that last row is `paid`, `shipped` or `delivered`.
   Anything else (`refunded`, `cancelled`, `payment_pending`, or any other value) is not revenue.
3. **Day.** A line belongs to the **India-time** date of its `ordered_at` (Asia/Kolkata, UTC+05:30, no daylight saving).
   Example: `2026-02-01T18:29:59Z` is 1 Feb, `2026-02-01T18:30:00Z` is 2 Feb.
4. **Category.** The product version that applies to a line is the one of the same `sku` with the **latest
   `valid_from` that is at or before `ordered_at`** (a version applies from its `valid_from` second on). Versions that
   start later don't apply to that line. If no version applies (the SKU is not in `products.csv`, or the order is
   older than the SKU's first version), the category is **`UNKNOWN`**, and the line still counts.
5. **Exchange rate.** `INR` lines use rate 1. Other lines use the rate of their currency on the line's **India
   day** (rule 3). If that day has no rate, use the rate of the **latest earlier date** that has one for that
   currency. Never use a rate from a later date. (In the data you get, an earlier rate always exists.)
6. **Money.** A line's revenue is `qty × unit_price × rate`, in rupees. **Don't round line amounts.** Round only the
   numbers you write out, to 2 decimals. We compare money with a tolerance of ₹0.02 per number, so normal float
   noise is fine (`Decimal` is fine too).

## Output (unchanged from today)
The job writes three files into the `--out` folder (it creates the folder if needed).

**`daily_revenue.csv`**, columns `day,category,orders,units,revenue_inr`: one row per India day and category that has
at least one counted line. `orders` = number of different `order_id`s among those lines (an order with lines in two
categories counts in both), `units` = sum of `qty`, `revenue_inr` = sum of line revenue, 2 decimals.
Sorted by `day`, then `category` (plain string order).

**`top_products.csv`**, columns `rank,sku,orders,units,revenue_inr`: the **20** SKUs with the highest `revenue_inr`
over all counted lines (ties: smaller `sku` first), `rank` 1 to 20. Same meaning of the columns as above.

**`summary.json`**, these keys:

| key | meaning |
|---|---|
| `rows_read` | data rows in `orders.csv` |
| `duplicate_rows` | rows replaced by a later row of the same `order_line_id` (rule 1) |
| `lines` | different `order_line_id`s |
| `lines_counted` | lines that count (rule 2) |
| `lines_not_counted` | `lines` − `lines_counted` |
| `unknown_category_lines` | counted lines with category `UNKNOWN` |
| `orders`, `units`, `revenue_inr` | over all counted lines (`revenue_inr` rounded to 2 decimals) |
| `first_day`, `last_day` | first and last day in `daily_revenue.csv` |

---

## What to do
1. **Make the original code your first commit**, unchanged.
2. For **each** problem in ISSUES.md, find the **root cause(s)**. For each root cause: first write a test that
   **fails on the original code**, then fix it, in its own commit (e.g. `fix: count only the last row per line`).
3. Make the job **fast**. Measure first (a profiler, not guesses), then change what the measurements show.
   Keep the speed work in separate commits from the bug fixes.
4. Everything that was already right must stay right: same files, columns, number formats, sorting.

### Required interface (must match exactly)
We check every submission **automatically** on other data (same rules, same columns):
- `run_report.py` sits at the **root** of your repo and runs as `python run_report.py <data folder> --out <folder>`.
- It writes `daily_revenue.csv`, `top_products.csv` and `summary.json` with exactly the columns and keys above.
- `tests/test_existing.py` is **unchanged** and still passes. Your own tests go in new files under `tests/`.
- Your `README.md` has a section with the heading **`## Timings`**: how long the original code and your code take
  on the same files (at least the sample and a 1,000,000-line file from `make_data.py`; if the original takes
  too long on the big file, say after how long you stopped it), and how you measured.
- Python standard library and pandas only (we run it on a machine with only those installed).

### Requirements
1. **Correct:** for any data folder, the output follows the business rules above.
2. **Fast:** a 1,000,000-line folder made with `make_data.py` finishes in **under 60 seconds** on a normal laptop
   (reading and writing included).
3. **Tests:** one test per root cause that failed before your fix, plus the existing tests, all passing.
4. **Measured:** profiler output or timings that show where the time went, before and after.

---

## In your README, answer briefly
1. For each issue in ISSUES.md: the root cause(s) (which file, what was wrong) and how you proved it.
2. Roughly how much did each root cause change the sample's total `revenue_inr`? (One line per cause, in %.)
3. How did you make sure your changes did not break anything that was already right?
4. Where did the time go in the original code, how did you find out, and what did each change buy?
5. What would you add so these kinds of bugs can't come back unnoticed (tests, data checks, contracts, alerts)?
6. If the export were 100 times bigger (100 million lines a night), what would you change?

## How to submit

### 1. Follow the required interface exactly
Every submission is first checked **automatically**, then reviewed by a person.
Follow the **"Required interface"** section above exactly. If a file name, command or
output format is different, the automatic check fails even if your logic is correct.
`run_report.py` must be at the **root** of your repo.

Test your own work properly before submitting. Writing your own tests is part of the job.

### 2. Git and GitHub (mandatory)
- Create a **public** GitHub repo for this task, named **`<your-full-name>-zintlr-pipeline-rescue`**
  (lowercase, words joined with `-`), e.g. `riya-sharma-zintlr-pipeline-rescue`.
- Commit as you go. We **read your commit history**: small commits with clear messages are better than one big "final" commit.
- Do the work on a **feature branch** and open a **Pull Request** into `main`. Write a proper PR description:
  what you did, how to run it and what you would improve with more time. **Do not merge it yourself.**
- **To submit:** email your recruiter the **link to your GitHub repo** and the **link to your Pull Request**.
  Don't send a zip; we'll review the code directly on GitHub.
- **Don't push anything after the deadline.** We review the last commit made before the deadline.

### 3. AI coding tools are allowed (and encouraged)
Use Claude, Cursor, Copilot, ChatGPT or anything else you like.
But **you must understand every line you submit.** In the follow-up call we'll ask you to explain and change your code live.

Add a short `AI_USAGE.md` to your repo:
- Which tools you used and for what
- One thing the AI got **wrong** or you had to correct, and how you noticed

### 4. README
Your repo needs a `README.md` with:
- How to install and run it (exact commands)
- How to run your tests
- Any assumptions or decisions you made, and why

### 5. Ask questions
If something is unclear, email your recruiter. Asking a good question is a plus, not a minus.
If you can't get an answer in time, **write down your assumption** in your README and move on.

### 6. Follow-up call (~20 min)
If shortlisted, you'll walk us through your solution, and we'll ask you to make a small change live.

## What we look for (in order)
1. **It works** and handles the bad cases, not just the happy path
2. **You understand it**: you can explain why, not just what
3. **Clean, readable code** with sensible structure and names
4. **Tests** for the important parts
5. **Clear communication**: README, PR description, commit messages

You do **not** need to finish everything to be shortlisted. A smaller, solid and well-explained
solution beats a big, half-working one. If you run out of time, list what's left in the PR description.

## Extra rules for this task
- Commit the original code first, unchanged, and then your changes on top, so the history shows what you changed.
- **Don't commit generated files** (big data folders, output folders). Keep `sample/` and `make_data.py` as you
  received them.
- Your README replaces this one: keep the task description out of it (we have it).

**Suggested time:** 1.5 days.
