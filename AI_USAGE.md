# AI usage

OpenAI Codex in ChatGPT inspected the supplied code, profiled the original, wrote failing examples and fixes, measured the results and drafted the documentation. The regression cases and comparison runs used the supplied business rules as the reference.

The first ranking fix removed early rounding but still used binary floats. A test put ₹0.30 on SKU A and ₹0.10 plus ₹0.20 on SKU B. B incorrectly ranked first because its float sum was slightly larger. Prices and rates now use Decimal from the input text. The tie falls back to SKU order. See `test_exact_decimal_tie`.
