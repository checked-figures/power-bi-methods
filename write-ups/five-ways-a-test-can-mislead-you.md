# Five ways a Power BI test can mislead you

A test that passes is only useful if it could have failed. Here are five ways a check on a Power BI model can give the wrong answer with no error message. Four can show a pass when something is wrong. The fifth, rounding, usually gives a false alarm.

Each one was run on a small sample model with made-up data for an invented bookshop. You can run them yourself. It has two years of monthly sales, from January 2025 to December 2026.

| Trap | What you see | What is true |
|---|---|---|
| 1. The second result never arrives | One check, passed | The second check was not returned |
| 2. Blank counts as zero | No differences | 12 differences |
| 3. The test runs on the total only | Shares are right | Shares are wrong in every single month |
| 4. The changed measure is ignored by the others | Total still £558 | Total becomes £145,128 |
| 5. Halves round differently | 8 suspect months | Nothing is wrong |

## 1. The second result never arrives

A DAX query can hold several `EVALUATE` statements, and each returns its own result:

```dax
EVALUATE
ROW( "Rows in Sales", COUNTROWS( Sales ) )

EVALUATE
ROW( "Months with no last year", COUNTROWS( FILTER( VALUES( Sales[Month] ), ISBLANK( [Sales Last Year] ) ) ) )
```

Some tools hand back only the first. We sent this query through an AI assistant's connection to Power BI Desktop. It reported success and returned the first result, 96 rows. The second result, 12 months, was missing, with no warning.

Other tools do return them all. In DAX query view, Microsoft says you [switch between results with a dropdown](https://learn.microsoft.com/en-us/power-bi/transform-model/dax-query-view), so there the risk is not noticing it.

**What to do:** put the checks in one result, so that a missing one is obvious.

```dax
EVALUATE
ROW(
    "Rows in Sales", COUNTROWS( Sales ),
    "Months with no last year", COUNTROWS( FILTER( VALUES( Sales[Month] ), ISBLANK( [Sales Last Year] ) ) )
)
```

Count the answers too. If you asked for five checks, look for five results.

## 2. Blank counts as zero

Suppose a new version of a measure returns £0 where the old one returned a blank. In DAX, `=` treats the two as equal. `==` does not.

```dax
DEFINE
    MEASURE Sales[LY New] = COALESCE( [Sales Last Year], 0 )

EVALUATE
ROW(
    "Differences with =", COUNTROWS( FILTER( VALUES( Sales[Month] ), NOT( [LY New] = [Sales Last Year] ) ) ),
    "Differences with ==", COUNTROWS( FILTER( VALUES( Sales[Month] ), NOT( [LY New] == [Sales Last Year] ) ) ),
    "Sum of the differences", SUMX( VALUES( Sales[Month] ), [LY New] - [Sales Last Year] )
)
```

The first check finds nothing, the second finds 12, and the third gives 0. Subtracting one from the other hides the change just as well as `=` does.

It matters because other measures may test for a blank. [Our page on checking an AI assistant's changes](checking-ai-changes.md) shows one case where this moved a total from £558 to £145,128.

**What to do:** compare with `==` in DAX. In Excel, use `EXACT`, because `=` treats an empty cell as 0 there too.

## 3. The test runs on the total only

This measure is meant to show each category's share of sales:

```dax
Share of Sales = DIVIDE( [Sales Amount], CALCULATE( [Sales Amount], REMOVEFILTERS( Sales ) ) )
```

Tested over all months, it is right. Tested for one month, it is not:

| Category | All months | December 2026 | Correct for December 2026 |
|---|---|---|---|
| Fiction | 35.6% | **2.5%** | 35.7% |
| Children | 26.0% | **1.8%** | 25.8% |
| Non-fiction | 22.1% | **1.6%** | 21.8% |
| Cards and gifts | 16.3% | **1.2%** | 16.8% |

`REMOVEFILTERS( Sales )` clears the month as well as the category, so one month's sales are divided by two years' sales. Over all months there is no month filter to clear, so the fault does not show. The fix is to clear only the category:

```dax
Share of Sales = DIVIDE( [Sales Amount], CALCULATE( [Sales Amount], REMOVEFILTERS( Sales[Category] ) ) )
```

**What to do:** test with the filters the page uses. As a minimum, try the total, one month and one category.

## 4. The changed measure is ignored by the others

You can try out a new version of a measure inside a query, without touching the model. Microsoft says a measure defined this way [overrides the model's measure of the same name](https://learn.microsoft.com/en-us/dax/dax-queries) for that query. That is true when your query asks for it directly. In our test, it was not true for other measures saved in the model.

*Change on Last Year* is saved in the model, and uses *Sales Last Year*. This query redefines only *Sales Last Year*:

```dax
DEFINE
    MEASURE Sales[Sales Last Year] =
        COALESCE(
            SUMX(
                VALUES( Sales[Month] ),
                VAR _YearBefore = EDATE( Sales[Month], -12 )
                RETURN CALCULATE( [Sales Amount], Sales[Month] = _YearBefore )
            ),
            0
        )

EVALUATE
ROW(
    "Sales Last Year, January 2025", CALCULATE( [Sales Last Year], Sales[Month] = DATE( 2025, 1, 1 ) ),
    "Change on Last Year, all months", [Change on Last Year]
)
```

The first figure is £0, so the new version is in use. The second is £558, which is the old answer. Make the same change in the model and it becomes £145,128. The test says the change is safe, and it is not.

**What to do:** in the same query, also define every measure between the one you changed and the one you are checking. Add this after the first `MEASURE` and the second figure becomes £145,128:

```dax
    MEASURE Sales[Change on Last Year] =
        SUMX(
            VALUES( Sales[Month] ),
            IF( NOT ISBLANK( [Sales Last Year] ), [Sales Amount] - [Sales Last Year] )
        )
```

Then check again once the change is in the model.

## 5. Halves round differently

A common check is to work out the figures again in another tool. Average sales per category in February 2025 were £2,242.50. DAX rounds that to 2,243. Python's `round` gives 2,242, because it rounds a half to the nearest even number.

In our data, 8 of the 24 months end in exactly a half. In 6 of them the two tools disagree by £1. In the other 2 they agree, which makes it look like an occasional fault in the measure.

The real risk is the next step. If you allow a difference of £1 to quieten the test, a genuine £1 fault will also pass.

**What to do:** compare the figures before rounding. If you must compare rounded ones, round the same way in both tools:

```python
from decimal import Decimal, ROUND_HALF_UP

int(Decimal("2242.5").quantize(Decimal("1"), rounding=ROUND_HALF_UP))  # 2243
```

## Before you trust a pass

1. Did every check come back?
2. Would the test notice a blank turning into a zero?
3. Did you test one month and one category, as well as the total?
4. Was the changed version really in use, all the way along the chain?
5. Have you seen the test fail? Break something on purpose and run it again.

## Related

The [DAX diagnosis skill](../skills/dax-diagnosis) helps an AI assistant find why a figure is wrong, and the [snapshot tool](../tools/snapshot) keeps blank and zero apart.

## Try it

Use the [Example Bookshop Checks](../samples/checking-changes) sample. Open the `.pbip` file, refresh, and run the queries in DAX query view.

## What we tested

Tested on 31 December 2026 on the sample model, open in Power BI Desktop. We ran the queries through a connection to the open model, not by hand in DAX query view. Trap 1 depends on the tool you use, so try it on yours.
