# Checking an AI assistant's changes to a Power BI model

An AI assistant can change a measure in seconds. The formula may be valid and the page may look right, while figures on other pages have moved. This page shows a short check that finds those moves, with an example you can run yourself. It works just as well for changes made by a person.

The data is made up, for an invented bookshop. We made the faulty change on purpose, to test the check.

## The request

The bookshop's report has a card showing sales for the same month last year. Records start in January 2025, so the card is blank for every month of 2025. Someone asks:

> The Sales Last Year card is blank for 2025. Please show £0 instead.

An assistant could reasonably wrap the measure in `COALESCE`, which swaps a blank for a value:

```dax
Sales Last Year =
COALESCE(
    SUMX(
        VALUES( Sales[Month] ),
        VAR _YearBefore = EDATE( Sales[Month], -12 )
        RETURN CALCULATE( [Sales Amount], Sales[Month] = _YearBefore )
    ),
    0
)
```

The card now shows £0. The page for December 2026 is exactly as it was. The change looks finished.

## What actually moved

We recorded five measures for all 24 months, plus the total for all months together, before and after the change. That is 125 figures. The request should change 12 of them: *Sales Last Year*, once for each month of 2025. In fact, 38 changed.

| Measure | Expected to move | Moved |
|---|---|---|
| Sales Amount | 0 | 0 |
| Sales Target | 0 | 0 |
| Sales Last Year | 12 | 12 |
| Change on Last Year | 0 | **13** |
| Months Up on Last Year | 0 | **13** |

Two of those moves are in the totals for all months:

| Total for all months | Before | After |
|---|---|---|
| Sales Last Year | £144,570 | £144,570 |
| Change on Last Year | £558 | **£145,128** |
| Months Up on Last Year | 7 | **19** |

*Change on Last Year* leaves out any month with no figure for last year. It does that by testing for a blank. Once the blank became £0, every month of 2025 counted as growth from nothing.

Two things made this easy to miss. No figure for 2026 moved, so checking the latest month finds nothing. And the total of the measure that was edited did not move either.

## The check

### 1. Find what depends on the measure

Run this in DAX query view in Power BI Desktop. It lists each measure and the measures it uses.

```dax
EVALUATE
SELECTCOLUMNS(
    FILTER(
        INFO.CALCDEPENDENCY(),
        [OBJECT_TYPE] = "MEASURE" && [REFERENCED_OBJECT_TYPE] = "MEASURE"
    ),
    "Measure", [OBJECT],
    "Uses", [REFERENCED_OBJECT]
)
```

Follow the chain, not just the first link. Here *Change on Last Year* uses *Sales Last Year*, and *Months Up on Last Year* uses *Change on Last Year*.

### 2. Write down what should change

Do this before the change, in one or two lines:

- **Expected:** *Sales Last Year* goes from blank to £0 in the 12 months of 2025. Nothing else moves.
- **Stop if:** any other figure moves. Undo the change and find out why before trying again.

If you write this afterwards, it is easy to talk yourself into whatever happened.

### 3. Record the figures before

Run a query that returns every measure on your list, for every month and in total. The sample includes this one as `snapshot.dax`.

```dax
EVALUATE
SUMMARIZECOLUMNS(
    ROLLUPADDISSUBTOTAL( Sales[Month], "All months" ),
    "Sales Amount", [Sales Amount],
    "Sales Target", [Sales Target],
    "Sales Last Year", [Sales Last Year],
    "Change on Last Year", [Change on Last Year],
    "Months Up on Last Year", [Months Up on Last Year]
)
ORDER BY [All months], Sales[Month]
```

Include measures that should not move. They are the point of the check.

### 4. Make the change, run the same query, and compare

Do not refresh the data in between, or you will not know what caused a move.

If you compare in Excel, use `EXACT`, not `=`. Excel treats an empty cell as equal to 0, so `=A1=B1` says a blank and a zero match. That would hide the very fault in this example. `=EXACT(A1,B1)` tells them apart.

### 5. Explain every move

Each figure that moved is either on your expected list or a reason to stop.

## Split by category as well as by month

A month's total can hide a move inside it. To show this, we added a category to a copy of the sample. It sells £500 a month from June 2026, so it has no last year. Then we made the same change.

| June to December 2026 | Figures that moved |
|---|---|
| Split by month | 0 |
| Split by month and category | **21** |

All 21 are in the new category: three measures in each of seven months. This is December 2026:

| December 2026 | Before | After |
|---|---|---|
| Change on Last Year, all categories | £576 | £576 |
| Change on Last Year, new category | Blank | **£500** |

The month's total already included the new category's £500, so it had nothing to show. Split by month alone, the check still catches this change, because the 2025 figures move. It gives no sign that the new category is affected.

So record the figures by category too, and make sure the test data has an item with sales this year and none last year. With the [snapshot tool](../tools/snapshot), add `--by "Sales[Category]"`.

The idea of testing an item with no last year came from a reply on the Microsoft Fabric Community forum.

## The fix

Leave the original measure alone, and add a separate one for the card:

```dax
Sales Last Year (Shown) = COALESCE( [Sales Last Year], 0 )
```

We ran the check again with the original measure restored and this one added. None of the 125 figures moved, and the new measure gave £0 for all 12 months of 2025.

You may decide the card should stay blank, since £0 can be read as "we sold nothing". Microsoft's advice is also that measures should [return a blank when there is no meaningful value](https://learn.microsoft.com/en-us/dax/best-practices/dax-avoid-converting-blank).

## A prompt you can reuse

We have not measured how much this changes an assistant's answers. It asks for the right evidence, but run the comparison yourself.

> Before you change anything, list every measure that depends on this one, directly or through another measure. Tell me which figures should change and which should not. Wait for my yes. After the change, run the same query as before, list every figure that moved, and explain each one. If anything moved that you did not predict, undo the change and tell me.

## What this check cannot tell you

- **Whether the figures were right to begin with.** It shows what moved, not what is correct.
- **Anything you left out.** The main example splits by month only. Splitting by category found moves that the months did not show, and another split, such as by shop or customer, could find more.
- **Whether the page looks right.** Look at the report as well.
- **What future data will do.** A fault that today's data does not trigger will not show.

## Related

- The [snapshot tool](../tools/snapshot) writes the query and does the comparison for you.
- The [safe model changes skill](../skills/safe-model-changes) takes an AI assistant through the whole job, from the plan to the undo.

## Try it

1. Open `Example_Bookshop_Checks.pbip` from the [sample folder](../samples/checking-changes) and refresh.
2. Run `snapshot.dax` in DAX query view and keep the results.
3. Change *Sales Last Year* to the version at the top of this page.
4. Look at the **Latest month** page, which is unchanged, then the **Every month** page, which is not.
5. Run the query again and compare.

## What we tested

Tested on 31 December 2026 on the sample model, open in Power BI Desktop. We worked out the before and after figures separately from the raw data, and all of them matched. We ran the queries through a script connected to the open model, not by hand in DAX query view.

The category test was done on 1 January 2027, on a copy of the sample with the extra category added. The sample you download does not include that category.
