# AI Usage

## Tools used

I used ChatGPT and OpenAI Codex to assist with:

- Understanding the existing pipeline and identifying root causes.
- Writing regression tests and implementing bug fixes.
- Profiling execution time and identifying performance bottlenecks.
- Optimizing exchange-rate lookups, product aggregation and row processing.
- Reviewing implementation decisions and preparing documentation.

## One issue identified and corrected

The initial AI-assisted solution used floating-point arithmetic
for revenue calculations, even after removing premature rounding.

A regression test exposed an incorrect product ranking when two
products had mathematically equal revenue.

For example:

- SKU-1001 had revenue of 1 × 0.30.
- SKU-1002 had revenue of 3 × 0.10.

Both should have revenue of 0.30. However, floating-point precision
caused SKU-1002 to rank above SKU-1001.

The calculation was corrected using Python's Decimal type for
prices and exchange rates. Products with equal revenue are now
ranked by SKU in ascending order.

The regression test `test_exact_decimal_tie` verifies this behavior.

## Validation

The changes were validated using the existing tests, additional
regression tests, sample output comparisons and a performance
test on a generated dataset containing over one million rows.