# Reported issues

These came from finance, the category managers, the India operations team and the on-call engineer.
They describe **what goes wrong** (the symptom), not **why**. Finding the "why" is your job.
Some issues have more than one cause, and one cause can show up in more than one issue.

The numbers below are from production data. On the sample data you will see the same symptoms, with different numbers.

---

## REV-1 – The quarter's revenue is far too high

**Reported by:** Finance

The Q1 report says our revenue was about **25% higher** than the money the payment system actually received.
Refunds explain a small part of it (see REV-2), but not most of it.

**Example:** in the order export, line `O3100457-2` appears **three times**: once when it was paid, once when it
was shipped and once when it was delivered. It was 1 unit. In `daily_revenue.csv` it seems to count as 3 units.

**Expected:** one line is one line, however many times the shop system sent it.

---

## REV-2 – Refunded orders still count

**Reported by:** Finance

A customer paid for a line on 3 Feb and got a full refund on 10 Feb. The report still includes it in 3 Feb's revenue.
We also see orders where the payment **never went through** (`payment_pending`) in the revenue.

**Expected:** a line that ended up refunded or cancelled, or was never paid, is not revenue.

---

## REV-3 – Orders placed after midnight land on the previous day

**Reported by:** India operations

Our day is the **India** day. An order placed at **00:40 on 2 Feb (India time)** shows up under **1 Feb**.
The report even has a day **31 Dec 2025**, but the shop only went live on 1 Jan 2026.
Our daytime orders look fine.

---

## REV-4 – Category numbers don't match the warehouse

**Reported by:** Category managers

- On 14 Feb the "Smart Kettle" moved from **Home** to **Kitchen** in the catalogue. Since then, its sales appear under
  **both** Home and Kitchen, for orders **before and after** the change. Other products that were renamed or moved
  look doubled too.
- New products that took **pre-orders** before they were added to the catalogue are **missing** from the report
  completely, also after they were added. A few SKUs we sell are not in the catalogue at all; they are missing too.

**Expected:** each line counts once, under the category the product had **when the order was placed**.
Lines we can't place in a category still count, under `UNKNOWN`.

---

## REV-5 – Foreign-currency revenue is off, mostly in January

**Reported by:** Finance

We checked the USD, EUR and GBP orders of January against the bank: the report converts them to
**about 3% more rupees** than they were worth at the time. February is less off, March is almost right.

**Example:** a USD order placed on **Saturday 10 Jan** (India time). There is no rate for Saturday (rates come on
working days only), so finance uses **Friday 9 Jan**'s rate. The report uses a rate from the end of March.

---

## REV-6 – Revenue is a little too low, even on a clean day

**Reported by:** Finance

We ran the report on a staging day with only INR orders, no refunds and no re-sent lines:

| line | qty | unit_price |
|---|---|---|
| 1 | 3 | 199.99 |
| 2 | 1 | 0.50 |

**Expected:** `600.47`. **Actual:** `599.00`. On a real day this adds up to thousands of rupees.

---

## REV-7 – The job is too slow, and month-end runs time out

**Reported by:** On-call engineer

A year ago the nightly run took a few seconds. Volume has grown to about **1 million order lines** on a normal night,
and the run now takes **5–6 minutes**. At month end the export has 3–4 million lines and the run hits the
scheduler's **15-minute timeout**, so there is no report at all. The server is not busy with anything else and
memory is fine. Volume keeps growing.

**Expected:** 1 million lines in **under a minute**.
