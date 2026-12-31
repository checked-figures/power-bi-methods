# Before-and-after snapshot

A small tool that shows which figures a Power BI model change moved, and whether you expected each move.

It does three jobs:

- **Lists what depends on a measure**, directly or through another measure, calculated column, calculated table or function.
- **Writes one DAX query** that records the figures before and after the change.
- **Compares the two results** and gives a verdict: `PASS`, `STOP` or `REVIEW`.

It never connects to Power BI and never changes a model. You, or your assistant, run the query and save the result. The reasons behind the method are in [Checking an AI assistant's changes to a Power BI model](https://github.com/checked-figures/power-bi-methods/blob/main/write-ups/checking-ai-changes.md).

**You need:** Python 3.10 or later (nothing else to install), and a Power BI project (`.pbip`) with its model saved in TMDL, the text format for models. On a Mac or Linux, type `python3` where this page says `py`.

## Worked example

This uses the Example Bookshop Checks sample. *Sales Last Year* is blank for 2025, and someone asks for £0 instead.

**1. See what depends on the measure.**

```
py snapshot.py depends --model Example_Bookshop_Checks.SemanticModel --measure "Sales Last Year"
```

```
Used by: 2
  Measure: Change on Last Year - directly
  Measure: Months Up on Last Year - through Change on Last Year
```

**2. Write the query.**

```
py snapshot.py plan --model Example_Bookshop_Checks.SemanticModel --out check --changed "Sales Last Year" --by "Sales[Month]" --all
```

`--by` is a column to split the figures by. Repeat it for more columns: each one is a separate list, not every combination. The total is always included. `--all` adds the measures that should not move.

**3. Record the figures before.** Run `check/before.dax`, save the whole result as CSV, TSV or JSON, then:

```
py snapshot.py collect --out check --phase before --results before_result.csv
```

In DAX query view, the **Copy** button [copies the grid as a tab-delimited table with headers](https://learn.microsoft.com/en-us/power-bi/transform-model/dax-query-view). Paste it into a plain text file and save it as `.tsv`. Do not go through Excel, which can change dates and numbers.

**4. Write down what should move**, in `expected.csv`. The [example here](expected.csv) has 12 lines, one for each month of 2025.

**5. Make the change. Do not refresh the data**, unless the change needs it, as a Power Query change does. Then run `check/after.dax`, save the result, collect it and compare:

```
py snapshot.py collect --out check --phase after --results after_result.csv
py snapshot.py compare --out check --expected expected.csv
```

```
STOP: 38 of 125 figures moved. 26 moved that were not expected.
```

`check/report.md` lists every move. The total for *Change on Last Year* went from 558 to 145128.

**6. If you undo the change**, run `check/after.dax` again and collect it as `after` again. It replaces the earlier one. Then compare with an expected file that lists no moves:

```
py snapshot.py collect --out check --phase after --results after_undo_result.csv
py snapshot.py compare --out check --expected nothing.csv
```

```
PASS: none of 125 figures moved, and none was expected to.
```

Once an `after` result has been collected, `before` cannot be collected again, because that would destroy your baseline. To start a new check, run `plan` again.

## The expected file

The first line is always the same. Then one line for each expected move:

| Column | What to write |
|---|---|
| `measure` | The measure's name |
| `slice` | One of your `--by` columns, as `Table[Column]`, or `Total` |
| `member` | One value from that column, or `*` for every one |
| `before`, `after` | A plain number, `BLANK`, or `*` for any value |

How to write `member`:

| Member | Written as | Example line |
|---|---|---|
| Date | `yyyy-mm-dd`, with ` hh:mm:ss` added only if there is a time | `Sales Last Year,Sales[Month],2025-01-01,BLANK,0` |
| Text | Exactly as in the data, capitals included. In double quotes if it holds a comma | `Sales Amount,Sales[Category],Cards and gifts,*,*` |
| Number | Plain, with a dot for decimals | `Sales Amount,Books[Shelf Number],12,*,*` |
| True or false | `True` or `False` | `Sales Amount,Books[In Print],True,*,*` |
| Blank | `(blank)` | `Sales Amount,Sales[Category],(blank),*,*` |
| Empty text | `(empty text)` | `Sales Amount,Sales[Category],(empty text),*,*` |
| The total | `Total` in both `slice` and `member` | `Change on Last Year,Total,Total,558,600` |

- `*` as the member means **every** member must move. If only some should, list them.
- Numbers must be exact, not rounded. For a long decimal or a text measure, write `*`.
- If you edit the file in Excel, check the dates afterwards. Excel may rewrite them.

**When nothing should move**, for a tidy-up or an undo, the file holds only the first line:

```
measure,slice,member,before,after
```

A completely empty file is refused.

## Verdicts

| Verdict | Exit code | Meaning |
|---|---|---|
| `PASS` | 0 | Every move was expected, and every expected move happened |
| `STOP` | 1 | A figure moved that was not expected, moved to a different value, or did not move when it should have |
| `REVIEW` | 2 | Figures moved and no expected file was given |
| `COULD NOT RUN` | 3 | The comparison would not be trustworthy. The message says why. This is never a pass |

With no expected file and no moves, the verdict is `PASS`, with a reminder that nothing changed.

It could not run if, for example, a row or measure is missing, there is an extra row, a measure returns NaN or infinity, the result came from another plan, the same result was collected twice, or the list of months or categories changed between the two runs. If a measure is in error, Power BI refuses the whole query and names the measure.

## How it compares

- **Blank and zero are different.** Beside each figure, the query returns its state: blank, number, text, or true or false. So the two stay apart even in a CSV, where a blank and an empty text look the same.
- **Text must match exactly**, including HTML.
- **Numbers** match if they differ by no more than 0.000000001, or by no more than one part in a million million. This allows for floating-point rounding, and the report states it.
- **Nothing is cut short unnoticed.** The query also returns how many rows there should be.

## How it reads names

- Names inside comments and strings do not count.
- `Table[Name]` is looked up in that table, as a column first and then as a measure.
- `[Name]` alone is taken as the measure if there is one with that name. In a calculated column, it is otherwise a column of the same table. Anything else is **listed as uncertain** for you to check, and `plan` includes measures that may be linked, marked "may use it".

## Limits

- **Data refresh.** If the data was refreshed between the two runs, the comparison is not fair. The tool cannot tell, so the report always says so.
- **It shows what moved, not what is right.** It also finds nothing in slices you left out.
- **It reads the saved model.** Save the project before `depends` and `plan`.
- **Links it cannot follow.** It does not read Power Query. A measure on a table built from the changed query is listed as "not linked". Relationships, calculation groups and role filters can move a measure that never names the one you changed. The tool notes those it finds. Use `--all` to catch more.
- **Report pages.** Slicers, page filters, format strings and measures saved only in the report are not covered.
- **A change must start from a measure.** For a changed column or table, name a measure that uses it and add `--all`.
- **Large models.** `--all` with many members can be slow or run out of memory. DAX query view returns [at most 15 MB or 1,000,000 values](https://learn.microsoft.com/en-us/power-bi/transform-model/dax-query-view), and each figure here takes two values. A result cut short is refused.
- **Text measures in DAX query view.** Text with tabs or line breaks may not survive a copy. Use a tool that saves CSV or JSON.

## What we tested

Tested on 31 December 2026 with Python 3.14 on Windows, and the bookshop samples in Power BI Desktop. The queries went through a script that saved JSON.

- The worked example gave 38 of 125 moves and `STOP`. After the undo, it gave `PASS`.
- **A real change and undo.** On a copy with two more measures and three `--by` columns, we edited the measure in the open model. The tool gave `STOP`, with 46 of 203 figures moved. We put the old formula back, and it gave `PASS`.
- **The files in `tests/data` are a stand-in for a real change.** They come from redefining the changed measure, and every measure that uses it, inside the after query ([`after_fault.dax`](tests/data/after_fault.dax)).
- Two `--by` columns together, an HTML text measure, and number, true or false, blank and empty text members also ran live.

CSV and TSV were tested with files made from the live results. **Not tested:** a copy from DAX query view by hand, the Power BI website, Mac or Linux, and large models. Calculation groups, functions, roles and calculated tables were tested only on small model files written for the tests.

Run the tests from this folder with `py -m unittest discover tests`. They do not need Power BI.

## Credit

The idea of taking a snapshot of results around a change came from [power-bi-agentic-development](https://github.com/data-goblin/power-bi-agentic-development) by Data Goblins. The code here is our own, and none of theirs is used.
