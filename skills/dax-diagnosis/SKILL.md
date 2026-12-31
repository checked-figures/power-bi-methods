---
name: dax-diagnosis
description: Finds out why a Power BI measure gives a wrong, blank, flat or repeated figure, and proves the cause before proposing a fix. Use when a card, chart, table or total in a Power BI report looks wrong, is empty when it should not be, shows the same figure on every row or month, has a blank row, or has a total that does not match its rows, and when someone asks whether a DAX measure is right. Works with a live connection to the model or by giving the person queries to run in DAX query view. It only reads the model. Any change is handed to the safe-model-changes skill and needs the person's yes.
---

# DAX diagnosis

Find the cause of a wrong figure, prove it with a query, and test a fix without changing the model.

A **measure** is a named DAX formula, worked out afresh for each cell of a visual. The **filters** on a cell are everything that narrows it: its row, its column, the slicers, and the page, report and visual filters. Most wrong figures come from a measure meeting filters its author did not expect.

## Rules

1. **Read only.** Never create, change or delete a measure from this skill. Test inside queries.
2. **No cause without a test.** A cause that fits the symptom is a guess until a query shows it.
3. **No "fixed" from one figure.** Use the five cases in step 8.
4. **Expected figures come from somewhere else.** Never take them from the measure under test, or from a measure that uses it.
5. **Say what you do not know.** If you cannot run a query, do not guess its result.

If there are several problems, take them one at a time, each with its own list of steps.

Slow measures are a different problem, and this skill does not cover them.

## With or without a connection

- **Connected:** run the queries yourself. First confirm you are on the right model, by listing its tables or measures.
- **Not connected:** give the person one query at a time. Ask them to run it in [DAX query view](https://learn.microsoft.com/en-us/power-bi/transform-model/dax-query-view) and paste the result back. The Copy button above the results copies the whole grid. Say what you expect to see and what each outcome would mean. If you also have the model's saved files, read the formulas there.

Put related checks in one result. A query may hold several `EVALUATE` statements, but some tools return only the first.

The queries in `queries/` run as they stand on the Example Bookshop Checks sample: one table, `Sales`, with `Month`, `Category`, `Sales` and `Target`. For another model, change the names and filters. Those that start with 8 also need a lookup table or a calendar, described at the end of `references/relationships.md`.

### If the measure is not saved in the model

You may be given only a formula. Define it in each query with `DEFINE MEASURE`, under a new name, and diagnose that. Say in the report that you tested the formula as given, not a saved measure. Mark "Will also move" as unknown until the saved measure is found, because you cannot see what uses it.

## The steps

Copy this list and tick it off:

```
- [ ] 1. Symptom written down, with the expected figure and its source
- [ ] 2. Visual's filters recreated, and the wrong figure reproduced
- [ ] 3. Rows confirmed to exist
- [ ] 4. Figure split by month and category; first wrong place found
- [ ] 5. Chain of measures walked; first wrong measure found
- [ ] 6. Cause matched and proved with a test
- [ ] 7. Fix tried inside a query, with new names
- [ ] 8. Five cases pass
- [ ] 9. Handed over
```

### 1. Pin down the symptom

Write down:

- which page and which visual, and the row, month or total that looks wrong
- every filter in force, and if you cannot find out, say which you assumed: slicers, and the page, report and visual filters
- the figure shown: wrong, blank, zero, flat or repeated. Blank and zero are different faults
- the figure expected, **and where it comes from**: an invoice list, the accounts, a spreadsheet, or a sum of the raw rows

If nobody can say where the expected figure comes from, settle that first. The measure may be right.

### 2. Recreate the visual's filters in a query

The surest way is to use the visual's own query. In Power BI Desktop, open **Optimize**, then **Performance Analyzer**, choose **Start recording** and **Refresh visuals**, expand the visual, and [copy its query or run it in DAX query view](https://learn.microsoft.com/en-us/power-bi/create-reports/performance-analyzer#dax-queries-in-visuals).

Otherwise write one from `queries/1-recreate-the-visual.dax`, with a line for each filter.

- **The query gives the same wrong figure:** carry on.
- **The query gives the right figure:** a filter is missing from your query, or the fault is in the visual. Check its filters, its field settings, and whether it uses this measure at all. Do not change the DAX.

### 3. Check the rows exist

Before blaming the measure, count the rows without using any measure: `queries/2-rows-exist.dax`. It also gives the first and last month loaded.

Count them for the period **the measure needs**, not only the period on the visual. A last-year figure for January 2025 needs rows from January 2024. In the sample the first has rows and the second has none. If no other period is involved, one count is enough.

- **No rows:** a blank is the honest answer. Go to "If the measure is right". Whether the data is late, or was filtered out while loading, is a separate question.
- **Only some of the rows:** a period near the start of the data may be part-filled. In the first month loaded, a three-month total holds one month. The sum is correct but the label misleads. Ask how it should show: as it is, blank, or with a note.

### 4. Split the figure

Run `queries/3-split.dax`, which shows the figure by month and by category, with totals, beside a plain sum of the rows. For a measure that is not a plain sum, write your own working of the right figure. The query has a worked example for a last-year figure.

Find the **first** place the two part. The pattern is a strong clue:

| What you see | Look first at |
|---|---|
| Blank everywhere, but rows exist | Cause 1 |
| Right for one month, blank for several or in total | Cause 2 |
| Same figure on every category, equal to one category or the total | Cause 3 |
| Right in total, far too small for one month | Cause 4 |
| Same figure in every month | Cause 5 |
| Right in the latest month, too high in earlier months | Cause 5, second form |
| "Last year" equals this year, or a change is always zero | Cause 6 |
| A highest, lowest or average equals the grand total | Cause 7 |
| An average or a best figure is far too high or low, but not the grand total | Cause 7, last note: it may go through the wrong column |
| Every row right, total wrong | Cause 8 |
| Total jumped after a blank was changed to zero | Cause 9 |
| Right by the table's own columns, wrong by a column from another table | The link: `references/relationships.md` |
| A blank row, or rows that add up to more or less than the total | The link, or cause 8 |
| Last-year figure blank in every calendar month, but right by the month column in the sales table | `references/relationships.md`, R6 |
| Total right, every month wrong or shifted | The date link: `references/relationships.md`, R4 |

**Always split by the column the visual uses**, and by the same detail in the measure's own table if it has one. If a plain sum of the rows is wrong in the first and right in the second, the link between the tables is at fault, not the measure. Read `references/relationships.md` before going further.

### 5. Walk down the chain

Measures often use other measures. The one on the page may be fine and one below it wrong. Skip this step if the measure uses no others, or if step 4 showed the link is at fault.

1. List what uses what: `queries/4-list-the-chain.dax`. This needs [write permission on the model, and does not work over a live connection from Power BI Desktop](https://learn.microsoft.com/en-us/dax/info-calcdependency-function-dax). If it is refused, follow the names in square brackets in each formula.
2. Show the whole chain side by side, lowest first: `queries/5-walk-the-chain.dax`.
   To read a saved measure's formula, use `queries/4b-read-a-formula.dax`.
3. The lowest measure that is wrong is the one to diagnose. If its inputs are right, the fault is in its own formula.

### 6. Match and prove the cause

Read the matching section of `references/causes.md`. Each of the nine causes has the sign, the reason, a test that proves it and the usual fix. The runnable examples are in `queries/causes/`. Six faults that involve links between tables are in `references/relationships.md`.

Run the test on the real measure. If it does not show the cause, drop that cause and try the next. The list is not complete. If you can prove a cause that is not on it, report that cause with its proof. If you cannot, say so and report what steps 2 to 5 showed. Do not force a match.

### 7. Try the fix inside a query

For a fault in a link or a lookup, use the table under "Fixing a link" in `references/relationships.md` instead.

Use `DEFINE MEASURE`. It lasts only for that query and does not change the model.

**The trap: saved measures ignore a same-name override.** If you redefine a measure under its own name, your query uses the new version, but other measures saved in the model still use the old one. In `queries/7-same-name-trap.dax` the saved measure still shows £558, when the changed chain gives £145,128. The test looks safe, and it is not.

So give the changed measure a **new name**, such as `T New`. Then define a new-name copy of every measure between it and the one you are checking, each pointing at the new copies.

### 8. Prove the fix

Show old, new and expected side by side, as in `queries/6-prove-the-fix.dax`. As a minimum:

| Case | Why |
|---|---|
| The total | Totals can be wrong when every row is right |
| One month | Some faults do not show in the total |
| One category | The same |
| A case that should be blank | A fix can turn a blank into a zero |
| A case that was already right | The fix must not move it |

- Include the case that was reported, if it is not one of these.
- Work out the expected figures from the raw rows or the outside source, before looking at the new result.
- Compare with `==`, not `=`. In DAX, `=` treats a blank and a zero as equal.
- Compare before rounding. If the right figure is not a whole number, write it as a sum, such as `289698 / 24`, or allow a tiny difference and say so.
- The old version must **fail** at least one case. If it passes them all, the test cannot see the fault.

In the sample query, the old version passes four of the five cases, including the total. Only the category shows the fault.

### 9. Hand over

Do not apply the fix. Report:

```
Symptom:        visual, filters, figure shown, figure expected and its source
Cause:          in one sentence, naming the measure, link or lookup where it starts
Proof:          the test and its result
Proposed fix:   the old formula and the new one, or the link or key as it is and as it should be
Five cases:     old, new and expected
Will also move: every measure that uses this one, directly or through another. For a link, every measure split or filtered by that table
Not checked:    anything you could not test
```

Then pass it to the **safe-model-changes** skill, which records the figures before and after and asks for the person's yes. If that skill is not installed, stop here and let the person decide. Agreeing that the diagnosis is right is not permission to change the model.

For a reader who does not write DAX, start with the cause, the right figure and what happens next, in plain words. Put the DAX below.

If other measures depend on the faulty one, consider a new measure instead of an edit. Someone may be relying on the old behaviour.

If you find other faults on the way, list them with their evidence. Do not fix or chase them unless asked.

### If the measure is right

An honest blank, or a figure that surprised someone but is correct, is a valid result. Report:

- the figure, and why it is right, in one sentence
- where the person's own working differs, if they gave it, with the sum done their way and the right way
- the proof: the row counts, or the match with the expected figure for the total, one month and one category
- what would change it, such as loading the missing months

Propose no fix and hand nothing over. If the person would like the visual to show something else, such as a zero or "no figures", that is a new request, not a fault.

## What this cannot tell you

- Whether the source data is right. It checks the measure against the rows that were loaded.
- Whether a fault will appear with future data.
- Whether a link would hold in a model that reads its source directly (DirectQuery), filters both ways, or chains several tables. Those were not tested.
