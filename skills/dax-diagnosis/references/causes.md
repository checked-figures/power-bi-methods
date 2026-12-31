# Nine common causes

Each cause has the sign, the reason, a test that proves it and the usual fix. Each was run on the Example Bookshop Checks sample, and the queries are in `queries/causes/`. The data is made up.

These are faults in a measure's formula. For faults in the links between tables, see `relationships.md`.

This is a short list, not a complete one. If no test proves a cause, do not force a match.

| Cause | Wrong | Right | Query |
|---|---|---|---|
| 1. The text is not in the data | Blank | £63,900 | `1-text-not-in-data.dax` |
| 2. The measure needs exactly one value | Blank | £144,570 | `2-needs-one-value.dax` |
| 3. The measure's filter replaces the visual's | £103,262 for Children | Blank | `3-filter-replaced.dax` |
| 4. Too many filters are cleared | 2.5% | 35.7% | `4-cleared-too-widely.dax` |
| 5. The dates ignore the selection | £145,128 every month | £8,764 for January 2026 | `5-dates-ignore-selection.dax` |
| 5, second form. The dates have no end | £180,123 for January 2026 | £43,759 | `5b-no-end-date.dax` |
| 6. A variable was already worked out | £20,676 | £20,600 | `6-variable-already-fixed.dax` |
| 7. The iterator's row is not applied | £289,698 | £20,676 | `7-row-not-applied.dax` |
| 8. The total is not the sum of the rows | £2,402 | £3,080 | `8-total-not-the-rows.dax` |
| 9. A blank became a zero | £145,128 | £558 | `9-blank-became-zero.dax` |

---

## 1. The text in the filter is not in the data

**Sign.** Blank everywhere, or one category adds nothing to a total. No error.

```dax
Non-fiction Sales = CALCULATE( [Sales Amount], Sales[Category] = "Non fiction" )
```

**Reason.** The data says `Non-fiction`, with a hyphen. A filter for text that is not there finds no rows, and that is not an error.

**Test.** Count the rows that match the text, and list the values that are in the column. Here 0 rows match. Put brackets round each value, so stray spaces show.

**Usual fix.** Use the text exactly as it is in the data. If the data itself varies, correct it where it is loaded.

**Note.** Capitals were not the problem here: `"NON-FICTION"` also gave £63,900. Check spelling, hyphens and spaces first.

## 2. The measure needs exactly one value

**Sign.** Right when one month is selected. Blank for two months, or in the total.

```dax
Last Year =
VAR _Month = SELECTEDVALUE( Sales[Month] )
RETURN IF( NOT ISBLANK( _Month ), CALCULATE( [Sales Amount], Sales[Month] = EDATE( _Month, -12 ) ) )
```

**Reason.** [`SELECTEDVALUE`](https://learn.microsoft.com/en-us/dax/selectedvalue-function) returns a value only when the filters leave exactly one. Otherwise it returns a blank, unless you give it something else to return. `HASONEVALUE` tests for the same thing.

**Test.** Show the number of values selected beside the measure, for one, two and all.

| Case | Months | Wrong | Right |
|---|---|---|---|
| December 2026 | 1 | £20,600 | £20,600 |
| November and December 2026 | 2 | Blank | £34,995 |
| Total | 24 | Blank | £144,570 |

**Usual fix.** Work the figure out for each month and add up, with `SUMX( VALUES( Sales[Month] ), ... )`. If several months make no sense for this measure, the blank may be right. Ask.

## 3. The measure's filter replaces the visual's filter

**Sign.** The same figure on every row of a table split by category.

```dax
Fiction Sales = CALCULATE( [Sales Amount], Sales[Category] = "Fiction" )
```

**Reason.** A filter inside `CALCULATE` [replaces any filter already on the same column](https://learn.microsoft.com/en-us/dax/calculate-function-dax). On the Children row, "Children" is thrown away and "Fiction" is used.

**Test.** Split by the column that the measure filters. Beside it, count the rows that meet both conditions. Children, Non-fiction and Cards and gifts have 0 such rows, yet each shows £103,262.

**Usual fix.** Wrap the filter in [`KEEPFILTERS`](https://learn.microsoft.com/en-us/dax/keepfilters-function-dax), so both filters apply:

```dax
Fiction Sales = CALCULATE( [Sales Amount], KEEPFILTERS( Sales[Category] = "Fiction" ) )
```

The other rows go blank. Fiction and the total stay at £103,262.

**Ask first.** Some measures ignore the row on purpose, such as "compare every category with Fiction". That is a choice, not a fault.

## 4. Too many filters are cleared

**Sign.** A share is right in total and far too small for one month. The shares no longer add up to 100%.

```dax
Share of Sales = DIVIDE( [Sales Amount], CALCULATE( [Sales Amount], REMOVEFILTERS( Sales ) ) )
```

**Reason.** [`REMOVEFILTERS`](https://learn.microsoft.com/en-us/dax/removefilters-function-dax) on a whole table clears every filter on it, including the month. One month's sales are divided by two years' sales. `ALL( Sales )` used the same way carries the same risk.

**Test.** Show the figure being divided by, beside the one you want. For December 2026 it is £289,698, and it should be £20,676. Then add up the shares: 7.1%, not 100%.

**Usual fix.** Clear only the column the share is across: `REMOVEFILTERS( Sales[Category] )`. Fiction's share goes from 2.5% to 35.7%.

## 5. The dates ignore the selection

**Sign.** The same figure in every month. A year-to-date line is flat.

```dax
Sales Year to Date =
VAR _End = CALCULATE( MAX( Sales[Month] ), REMOVEFILTERS( Sales ) )
RETURN CALCULATE( [Sales Amount], Sales[Month] >= DATE( YEAR( _End ), 1, 1 ), Sales[Month] <= _End )
```

**Reason.** The end date is the last month in all the data, not the month on the row. The filters on `Sales[Month]` then replace the row's own month.

**Test.** Show the end date the measure uses beside the one you want. It is December 2026 in all 24 months. The measure gives £145,128 every time, even for January 2025.

**Usual fix.** Take the end date from the current selection: `VAR _End = MAX( Sales[Month] )`. January 2026 becomes £8,764. December 2025 becomes £144,570.

**Watch for.** The faulty version is right in the latest month. Checking only that month misses it.

### Second form: a start date but no end date

**Sign.** Right in the latest month, too high in earlier months. The earlier the month, the bigger the error.

```dax
Last Three Months = CALCULATE( [Sales Amount], Sales[Month] > EDATE( MAX( Sales[Month] ), -3 ) )
```

**Reason.** The filter replaces the row's own month, so nothing stops it at that month. It counts every later month too.

**Test.** Count the months the measure adds up, beside the number you want.

| Month | Months counted | Wrong | Right |
|---|---|---|---|
| January 2025 | 24 | £289,698 | £9,100 |
| January 2026 | 14 | £180,123 | £43,759 |
| December 2026 | 3 | £46,899 | £46,899 |

**Usual fix.** Give the dates an end as well:

```dax
Last Three Months =
VAR _End = MAX( Sales[Month] )
RETURN CALCULATE( [Sales Amount], Sales[Month] > EDATE( _End, -3 ), Sales[Month] <= _End )
```

**Ask first.** The data starts in January 2025, so the corrected figure for that month holds one month, not three, and February holds two. Ask how those should show.

## 6. A variable was already worked out

**Sign.** "Last year" equals this year. The change is zero in every month.

```dax
Last Year =
VAR _Sales = [Sales Amount]
VAR _YearBefore = EDATE( MAX( Sales[Month] ), -12 )
RETURN CALCULATE( _Sales, Sales[Month] = _YearBefore )
```

**Reason.** Once a variable has been worked out, [its value does not change](https://learn.microsoft.com/en-us/dax/var-dax). `CALCULATE` changes the filters, but `_Sales` is already a fixed number.

**Test.** Put the measure beside plain sales. They match in all 24 months. For December 2026 both are £20,676, when last year was £20,600.

**Usual fix.** Put the measure itself inside `CALCULATE`: `CALCULATE( [Sales Amount], Sales[Month] = _YearBefore )`. Keeping the date in a variable is fine, because you want that to stay fixed.

**Note.** This example handles one month at a time. For a total over several months, use the pattern in cause 2.

## 7. The iterator's row is not applied

**Sign.** A "best month", or an average per month, equals the grand total.

```dax
Best Month = MAXX( VALUES( Sales[Month] ), SUM( Sales[Sales] ) )
```

**Reason.** An iterator, such as `MAXX`, `SUMX` or `AVERAGEX`, goes through a table row by row. A plain `SUM` inside it does not see the current row, so it gives the full total each time. `CALCULATE` [turns the current row into a filter](https://learn.microsoft.com/en-us/dax/calculate-function-dax). A saved measure does this by itself.

**Test.** Count the different values the inner part gives across the months. Without `CALCULATE` there is 1. With it there are 24.

**Usual fix.** Use a measure inside the iterator, or wrap the sum: `CALCULATE( SUM( Sales[Sales] ) )`. The best month goes from £289,698 to £20,676.

**Note: the wrong column.** The iterator may work properly but go through the wrong list. This is meant to be the average month:

```dax
Average Month = AVERAGEX( VALUES( Sales[Category] ), [Sales Amount] )
```

It gives £72,424.50, because it divides £289,698 by 4 categories. With `VALUES( Sales[Month] )` it divides by 24 months and gives £12,070.75. To test it, count the rows the iterator goes through.

## 8. The total is not the sum of the rows

**Sign.** Every row is right. The total is not what the rows add up to.

```dax
Shortfall = MAX( [Sales Target] - [Sales Amount], 0 )
```

**Reason.** The total row does not add up the rows above it. It [works the measure out again over everything selected](https://learn.microsoft.com/en-us/power-bi/visuals/power-bi-visualization-tables#custom-totals). Here, months that beat the target cancel out months that missed it.

**Test.** Compare the total with a sum over the rows. The total says £2,402. The 14 months that missed add up to £3,080.

**Usual fix.** Add up month by month:

```dax
Shortfall = SUMX( VALUES( Sales[Month] ), MAX( [Sales Target] - [Sales Amount], 0 ) )
```

**Ask first.** Both totals can be right answers to different questions: "how far short are we overall?" and "how much did we miss by in the months that missed?" For shares, averages and counts of different customers, the rows should not normally add up to the total. Agree what the total means before changing it.

## 9. A blank became a zero

**Sign.** A total jumps, or a count is too high, after someone tidied a blank card. The formula of the wrong measure has not changed.

```dax
Sales Last Year = COALESCE( <the original formula>, 0 )
```

**Reason.** A measure further up tests for a blank, to leave out months with no last year. Zero is not blank, so those months now count as growth from nothing.

**Test.** Count the months where the lower measure is zero, using `== 0`, which a blank does not match. Compare with the months that have no rows a year earlier. Both are 12.

**Usual fix.** Put the lower measure back to a blank, and make a separate measure for the card that should show zero. *Change on Last Year* goes from £145,128 back to £558. Microsoft also advises measures to [return a blank when there is no meaningful value](https://learn.microsoft.com/en-us/dax/best-practices/dax-avoid-converting-blank).

---

## How these were checked

Tested on 31 December 2026 on the sample model, open in Power BI Desktop, using queries only. The model was not changed. The wrong and right figures were also worked out separately from the raw rows, and they matched. The queries ran through a script connected to the open model, not by hand in DAX query view.
