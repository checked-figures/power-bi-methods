# Faults in the links between tables

A **relationship** is the link that lets one table filter another. A **lookup table** lists each item once with its details, such as each category and its group. The **key** is the column both tables share.

When a link is at fault, the measure's formula is usually right, and so is the grand total. (R5 and R6 are the exceptions: there the links are sound, and the formula does not allow for them.) The figures go wrong only when they are split by a column from the other table. So test the split, not only the total.

## Contents

- [Run the checks](#run-the-checks)
- [Read the pattern](#read-the-pattern)
- [R1. A key is missing from the lookup](#r1-a-key-is-missing-from-the-lookup)
- [R2. A key is in the lookup twice](#r2-a-key-is-in-the-lookup-twice)
- [R3. The link is missing or inactive](#r3-the-link-is-missing-or-inactive)
- [R4. The wrong date link is active](#r4-the-wrong-date-link-is-active)
- [R5. The filter does not run that way](#r5-the-filter-does-not-run-that-way)
- [R6. The measure and the calendar ask for different months](#r6-the-measure-and-the-calendar-ask-for-different-months)
- [Fixing a link](#fixing-a-link)
- [How these were checked](#how-these-were-checked)

## Run the checks

1. List the links: `queries/8b-list-the-links.dax`. Look for a link that is absent, inactive, many-to-many, or not `Ready`.
2. Run `queries/8-check-a-relationship.dax`, with the names changed to the two tables in question.
3. If the pattern points to the link itself, run `queries/8c-split-without-the-link.dax`.
4. If the split is by date and the table has two date columns, run `queries/8d-compare-date-links.dax`. For a last-year measure, run `queries/8g-measure-meets-calendar.dax`.

Use a figure that adds up, such as sales. Rows of an average, or a count of different customers, do not have to add up to the total.

## Read the pattern

The bookshop total is £289,698, made of Books £242,522 and Gifts £47,176.

| Fault | What the visual shows | Sum of its rows | Keys not in lookup | Lookup rows and different keys |
|---|---|---|---|---|
| None | Books £242,522, Gifts £47,176 | £289,698 | 0 | 4 and 4 |
| R1. Key missing, one-to-many link | Books £167,162, Gifts £47,176, **a blank row of £75,360** | £289,698 | 1 | 3 and 3 |
| R1. Key missing, many-to-many link | Books £167,162, Gifts £47,176, **no blank row** | £214,338 | 1 | 3 and 3 |
| R2. Key listed twice, many-to-many link | Books £242,522, Gifts £122,536 | £365,058 | 0 | 5 and 4 |
| R3. Link missing or inactive | £289,698 on **both** rows | £579,396 | 0 | 4 and 4 |

The total with no split was £289,698 in every case. A check on the total alone passes all of them.

There can be more than one fault. After explaining one, check that it accounts for the whole difference.

## R1. A key is missing from the lookup

**Sign.** A blank row on the visual, or rows that add up to less than the total. A measure that filters by the lookup is too low: *Book Sales* gave £167,162, not £242,522.

**Reason.** Sales has a category that the lookup does not. On a one-to-many link, Power BI adds a blank row to hold those sales. On a many-to-many link [it does not add one](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-relationships-understand#limited-relationships), so the sales are left out of the rows with no sign on the visual.

**Test.** Checks C and D of query 8 give the number of missing keys and the sales on them. Here 1 key and £75,360, which is the whole gap. Then list the unmatched keys on **both** sides with `queries/8e-unmatched-keys.dax`. The same item spelt two ways shows up as one key on each side.

**Usual fix.** Add the missing item to the lookup where it is loaded. If the item is there but spelt differently, correct the spelling at the source. Do not hide the blank row with a filter: the sales would still be missing from the groups.

## R2. A key is in the lookup twice

**Sign.** Rows add up to more than the total. One group looks too high.

**Reason.** The item belongs to two rows of the lookup, so its sales count under both. Here Children is listed under Books and under Gifts, and its £75,360 is counted twice.

**Test.** Checks E and F of query 8 differ: 5 rows, but 4 different keys. `queries/8e-unmatched-keys.dax` names the key that is listed twice.

**Usual fix.** Keep one row for each key, then set the link to one-to-many so that Power BI refuses a duplicate in future. **Ask first:** if an item truly belongs to two groups, the rows are right and should not add up to the total.

**Note.** With a one-to-many link, the duplicate did not give a wrong figure. The calculated lookup table stopped working and queries on it gave an error. Changing the link to many-to-many to clear such an error brings in this fault.

## R3. The link is missing or inactive

**Sign.** The same figure on every row, equal to the total. A measure that filters by the lookup returns the total too.

**Reason.** Nothing carries the filter from the lookup to Sales. Power BI uses only [one active link between two tables](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-relationships-understand#make-this-relationship-active); others stay inactive until a measure asks for them.

**Test.** Query 8b shows no link, or `Active` false. Query 8c gives £289,698 on both rows with the link, and £242,522 and £47,176 without it.

**Usual fix.** Create the link, or make it active. If it is inactive for a reason, such as a second date, use it in the measure with [`USERELATIONSHIP`](https://learn.microsoft.com/en-us/dax/userelationship-function-dax).

**Do not confuse it with cause 5** in `causes.md`, where a filter inside the measure ignores the selection. There, a plain sum splits correctly. Here, a plain sum is flat too.

## R4. The wrong date link is active

**Sign.** The total is right, and every month is wrong. The figures look shifted, or a month appears that has no sales yet.

**Reason.** The calendar is linked to a different date from the one the reader expects, such as the month paid instead of the month sold.

**Test.** Query 8d shows the calendar's figures beside a sum for each date column. In the sample, payment comes a month after the sale:

| Month | Through the calendar | By month of sale | By month paid |
|---|---|---|---|
| January 2025 | Blank | £9,100 | Blank |
| December 2025 | £14,395 | £20,600 | £14,395 |
| January 2027 | £20,676 | Blank | £20,676 |

**Usual fix.** First ask which date the visual is meant to show, because both are real. Then choose one:

- **Change the active link.** Make the present one inactive first: Power BI refuses a second active link between the same two tables. This moves every measure that is split by the calendar.
- **Leave the links alone and add a measure**, then put the new measure on the visual in place of the old one:

```dax
Sales by Month Sold = CALCULATE( [Sales Amount], USERELATIONSHIP( Sales[Month], 'Calendar'[Calendar Month] ) )
```

This gave the right figure in all the months.

## R5. The filter does not run that way

**Sign.** A count of lookup items is the same on every row when split by a column in Sales.

```dax
Categories Sold = COUNTROWS( 'Category Group' )
```

**Reason.** The filter runs from the lookup to Sales, not back. Choosing Fiction in `Sales[Category]` leaves all 4 rows of the lookup in place.

**Test.** Show the measure for each `Sales[Category]`. It gives 4 every time, where the right answer is 1.

**Usual fix.** Let Sales filter the lookup inside this one measure:

```dax
Categories Sold = CALCULATE( COUNTROWS( 'Category Group' ), CROSSFILTER( Sales[Category], 'Category Group'[Category], BOTH ) )
```

It gives 1 for each category and 4 in total. Setting the link itself to filter both ways affects every measure that uses it. Microsoft advises [keeping two-way links to a minimum](https://learn.microsoft.com/en-us/power-bi/guidance/relationships-bidirectional-filtering).

## R6. The measure and the calendar ask for different months

**Sign.** A last-year measure is blank in every month of the calendar. It works when split by the month column in Sales. Its total is right when nothing filters the calendar, and blank when the calendar is filtered to one year.

**Reason.** The measure asks for sales a year earlier by filtering `Sales[Month]`. The calendar is still asking for this year's month. No row is in both months, so the answer is blank.

**Test.** `queries/8g-measure-meets-calendar.dax`. For December 2026 the measure is blank, where the right figure is £20,600. With no filter, the total is £144,570 either way. With the calendar filtered to 2026, the measure's total is blank too, where the right figure is still £144,570.

**Usual fix.** Clear the calendar's filter inside the measure:

```dax
CALCULATE( [Sales Amount], REMOVEFILTERS( 'Calendar' ), Sales[Month] = _YearBefore )
```

This gave the right figure in all the months, and left 2025 blank as it should. Look for this whenever a calendar is added to a model that did not have one.

## Fixing a link

A change to a link or a lookup can move every figure that is split by it. Do not make it from this skill. Use the hand-over in step 9 of `SKILL.md`, and in place of the old and new formulas give:

- the link as it is now, copied from query 8b
- the change proposed, and the keys concerned
- the expected figure for each row, worked out from the raw rows
- the measures that filter by the lookup, as well as the visuals split by it

You cannot try a changed link inside a query, but you can try the figures it should give:

| Fault | How to prove the fix |
|---|---|
| R1, R2 | `queries/8f-prove-a-lookup-fix.dax`: type in the corrected lookup, and compare old, new and expected |
| R3 | The "Without the link" column of query 8c, or `USERELATIONSHIP` if the link is only inactive |
| R4 | `USERELATIONSHIP`, beside the "By month" columns of query 8d |
| R5, R6 | The new formula under a new name, as in step 7 of `SKILL.md` |

The five cases in step 8 still apply. Use one row of the lookup in place of the category.

## How these were checked

Tested on 31 December 2026 on a throwaway copy of the bookshop model in Power BI Desktop, with imported data. Each fault was put in on purpose, and the expected figures were worked out separately from the raw rows. An assistant that had not seen this skill before was then given a report with two hidden faults, a misspelt key on a many-to-many link and the wrong date link. It found and proved both. A second one was given four complaints: a wrong average, R2, R6 and a percentage that was in fact right. It explained all four correctly and proposed no fix for the last.

To try it, add these to a copy of the Example Bookshop Checks sample. Link `Sales[Category]` to the first and `Sales[Month]` to the second.

```dax
Category Group =
SELECTCOLUMNS( DISTINCT( Sales[Category] ),
    "Category", Sales[Category],
    "Group", IF( Sales[Category] = "Cards and gifts", "Gifts", "Books" ) )
```

```dax
Calendar = SELECTCOLUMNS( GENERATESERIES( 0, 24 ), "Calendar Month", EDATE( DATE( 2025, 1, 1 ), [Value] ) )
```

That lookup is built from Sales, so nothing is missing from it. For R1, put `FILTER( ..., [Category] <> "Children" )` round the formula. For R2, add a second Children row with `UNION` and `ROW`. After each edit, check that the link is still there and has the type you want.

For R4, also add a column to Sales, and an inactive link from it to the calendar:

```dax
Paid Month = EDATE( Sales[Month], 1 )
```

Not tested: DirectQuery and composite models, links that filter both ways, chains of several tables, and row-level security.
