# Personal Budget Manager (Release 2)

Group 4 final version (Practical Assignment 2 group presentation). Based on Ben Schwirz's submission, with ideas from Christian, Vince and Maria: all problems per invalid row, a denominator column in the ranking, and clearer messages.

A command-line budget manager: add, list and report transactions, import them from a CSV file, and save them to a JSON file. Every transaction is validated when it enters the program.

## Setup

Requires Python 3 and [uv](https://docs.astral.sh/uv/).

```bash
cd budget-manager
uv sync
```

Release 1 uses only Python's standard library (argparse, csv, json, pathlib, sys). Release 2 additionally uses **pandas** (installed automatically by `uv sync`, listed in `pyproject.toml`).

If you get `ModuleNotFoundError: No module named 'budget_manager'` on macOS, run:

```bash
uv sync --reinstall-package budget-manager
chflags nohidden .venv/lib/python3.14/site-packages/*.pth
```

## Run

All commands are run from the `src` folder:

```bash
cd src
uv run python -m budget_manager.cli add T001 2026-11-01 income salary 2500.00
uv run python -m budget_manager.cli list
uv run python -m budget_manager.cli list --category food
uv run python -m budget_manager.cli summary
uv run python -m budget_manager.cli import ../data/sample_transactions.csv
uv run python -m budget_manager.cli backup backup.json
```

Transactions are saved in `src/transactions.json`. `add` also takes `--currency` (default `EUR`).

## Example

Importing the sample data (6 valid rows, 8 invalid rows):

```
$ uv run python -m budget_manager.cli import ../data/sample_transactions.csv
Imported 6 transactions
Row 8: Please enter a positive amount.
Row 9: Please enter a positive amount.
Row 10: Amount must be a number.
Row 11: unknown category: tierraburrito, choose from ['food', 'transport', 'leisure', 'coffee', 'salary', 'allowance', 'rent', 'sports', 'other']
Row 12: Please enter valid date format (YYYY-MM-DD).
Row 13: Month must be between 1 and 12.
Row 14: Please enter a valid Transaction ID in T000 format.
id T002 already exists

$ uv run python -m budget_manager.cli summary
Income: 2800.0
Expenses: 871.16
Balance: 1928.84
...
```

## Test

From the project folder (`budget-manager`):

```bash
uv run python tests/test_budget.py
```

Expected output:

```
Test 1 passed: normal case
Test 2 passed: amount boundary
Test 3 passed: date boundary
Test 4 passed: save and reload
```

- Test 1 (normal): two valid transactions give a balance of 1755.0.
- Test 2 (boundary): amount 0.01 is accepted, amount 0 is rejected.
- Test 3 (boundary): month 12 is accepted, month 13 is rejected.
- Test 4: two transactions saved to a JSON file and loaded back are identical.

## Project structure

```
budget-manager/
├── README.md
├── DESIGN.md
├── AI_DISCLOSURE.md
├── data/
│   ├── sample_transactions.csv       # Release 1 sample
│   ├── sample_transactions_p2.csv    # Release 2: 24 valid transactions
│   └── sample_invalid.csv            # Release 2: invalid cases
├── reports/                          # Release 2: example exports
├── tests/
│   ├── test_budget.py
│   └── test_analysis_practice2.py
└── src/
    └── budget_manager/
        ├── models.py       # Transaction class + allowed values
        ├── validation.py   # checks with clear error messages
        ├── services.py     # add, filter, summarize
        ├── storage.py      # JSON save/load, CSV import
        ├── analysis.py     # Release 2: pandas analysis and export
        └── cli.py          # command-line interface
```

## Known limitations

- Commands must be run from the `src` folder; the data file path is relative to it.
- Amounts are stored as floats, so totals can show small rounding differences.
- Transactions cannot be edited or deleted yet.
- Importing a CSV whose header is not exactly `id,date,kind,category,amount,currency` stops with an error.
- Leap years use a simple year % 4 rule, so 2100 would wrongly count as a leap year.

## Release 2: analysis with pandas

Release 2 reads a transaction CSV into a pandas DataFrame, checks its quality, and calculates summaries. The original CSV file is only read, never changed.

### Data files

- `data/sample_transactions_p2.csv`: 24 valid transactions, October and November 2026, income and expenses, 9 categories, EUR and USD.
- `data/sample_invalid.csv`: invalid cases (duplicate ID, invalid dates, negative / non-numeric / infinite / empty amounts, unknown category, kind and currency).

### Validation rules

Every row goes through the same `validate_row` function as Release 1:

- `id`: `T` followed by digits, e.g. `T101`
- `date`: `YYYY-MM-DD` and a real calendar date (month 1-12, day valid for that month)
- `kind`: `income` or `expense`
- `category`: food, transport, leisure, coffee, salary, allowance, rent, sports, other
- `amount`: a positive, finite number
- `currency`: `EUR` or `USD`

Duplicate IDs: **all** rows that share an ID are reported as invalid, because the program cannot know which one is correct. A missing file, an empty file, a file with only a header and missing columns each stop the program with a clear message.

### Commands

All commands are run from the `src` folder:

```bash
cd src
uv run python -m budget_manager.cli analyse ../data/sample_transactions_p2.csv
uv run python -m budget_manager.cli filter ../data/sample_transactions_p2.csv --month 2026-10 --category food
uv run python -m budget_manager.cli export ../data/sample_transactions_p2.csv --out ../reports
uv run python -m budget_manager.cli analyse ../data/sample_invalid.csv
```

`filter` takes `--month` (format `YYYY-MM`), `--category`, or both. `export` writes to `reports/` by default.

### Example output

```
$ uv run python -m budget_manager.cli analyse ../data/sample_transactions_p2.csv

== Overview per currency ==
  currency  transactions  total_income  total_expenses  balance
0      EUR            21        5600.0         1919.18  3680.82
1      USD             3         200.0          165.30    34.70

== Monthly summary ==
  currency    month  total_income  total_expense  balance
0      EUR  2026-10        2800.0         947.64  1852.36
1      EUR  2026-11        2800.0         971.54  1828.46
2      USD  2026-10           0.0         120.00  -120.00
3      USD  2026-11         200.0          45.30   154.70

== Expense ranking ==
  currency   category  total_spent  share_percentage
4      EUR       rent      1490.00         77.637324
1      EUR       food       226.45         11.799310
...
8      USD    leisure       120.00         72.595281
7      USD       food        45.30         27.404719
```

```
$ uv run python -m budget_manager.cli filter ../data/sample_transactions_p2.csv --month 2026-10 --category food
     id        date     kind category  amount currency
2  T103  2026-10-03  expense     food   62.40      EUR
8  T109  2026-10-18  expense     food   38.75      EUR
```

```
$ uv run python -m budget_manager.cli export ../data/sample_transactions_p2.csv --out ../reports
Monthly summary was saved in ../reports/monthly_summary.csv
Category ranking was saved in ../reports/category_ranking.csv
```

Example exports are committed in `reports/`.

### Currencies and percentages

Currencies are never added together: every total and percentage is calculated separately for each currency.

**Denominator:** `share_percentage = category expenses / total expenses in the same currency × 100`. If there are no expenses, the percentage is shown as N/A instead of dividing by zero.

### Tests

From the project folder (`budget-manager`):

```bash
uv run python tests/test_analysis_practice2.py
```

Expected output:

```
Test 1 passed: normal summary
Test 2 passed: boundary income only
Test 3 passed: filtered views
test 4 passed: invalid data
Test 5 passed: exporting and read back
```

- Test 1 (normal summary): EUR total income is 5600.0 and the EUR balance is 3680.82.
- Test 2 (boundary): a file with only income has no expenses, so the category percentage table is empty (N/A).
- Test 3 (filter): October 2026 + food gives exactly T103 and T109.
- Test 4 (invalid data): `sample_invalid.csv` gives 1 valid and 11 invalid rows; both T202 rows are flagged as "duplicate id".
- Test 5 (export / read-back): the exported monthly summary, read back with `pd.read_csv`, is identical to the calculated one.

### Interpretation

- Rent is the biggest cost: 1490.00 EUR, which is 77.6% of all EUR expenses.
- The EUR balance is stable: +1852.36 in October and +1828.46 in November.
- Limitation: the data is synthetic and covers only two months, so it cannot show trends or seasonal spending. USD and EUR are not converted, so the two currencies cannot be compared directly.

### Known limitations

- No currency conversion: EUR and USD are reported separately.
- Only EUR and USD are accepted.

### Submitted commit

Commit: `8e4e808`
