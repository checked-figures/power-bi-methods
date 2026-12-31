# Comparing figures without the snapshot tool

For anyone without Python, or whose model is not saved as a project. You need Power BI Desktop and a spreadsheet.

## Before the change

1. Open `queries/snapshot_by_hand.dax`. Swap the bookshop names for yours:
   - the changed measure
   - everything that depends on it, from step 3
   - at least one or two measures that should not move
   - one date column and one category column

   Use the same measures, in the same order, in all three blocks.
2. Run it in DAX query view. Count the rows: one for the total, plus one for each month and each category. The bookshop gives 29 (1 + 24 + 4).
3. Use the **Copy** button on the results and paste into a sheet named `Before`, starting at cell A1. Microsoft says it [copies the whole grid, with headers](https://learn.microsoft.com/en-us/power-bi/transform-model/dax-query-view#results-grid). It also says that long results may be cut short, which is why you count the rows.
4. Find a figure you know is blank and check that its cell is empty, not 0. If your copy shows blanks some other way, that is fine, as long as blank and zero look different.
5. Save the query text. You need exactly the same text afterwards.

## After the change

1. Run the same text. Paste it into a sheet named `After`, starting at A1.
2. In a third sheet named `Compare`, put this in A1 and fill it across and down over the same area:

   ```
   =IF( EXACT( Before!A1, After!A1 ), "", "MOVED" )
   ```

   Use `EXACT`, not `=`. Excel treats an empty cell as equal to 0, so `=` hides a blank that became a zero.
3. Count the moves: `=COUNTIF( Compare!A1:F30, "MOVED" )`, using your own sheet name and area. The bookshop needs 30 rows: 29 and the headers.
4. If the first two columns show MOVED, the rows do not line up. A row has appeared or gone. Find out why before reading the figures.
5. Go through each MOVED cell against the expected list. Then go through the expected list and check that each move happened.

## Prove the check can fail

Before trusting "no moves", type over one figure in `After` and see MOVED appear. Put the figure back.

## What to expect in the bookshop

The faulty change (wrapping *Sales Last Year* in `COALESCE`) moves these figures in this query:

| Measure | Months | Categories | Total |
|---|---|---|---|
| Sales Amount | 0 | 0 | 0 |
| Sales Last Year | 12 | 0 | 0 |
| Change on Last Year | 12 | 4 | 1 |
| Months Up on Last Year | 12 | 4 | 1 |

Only the 12 in *Sales Last Year* were asked for. The other 34 are the reason to stop.

## If an assistant does the comparing

Give it both results in full. Ask it to compare them cell by cell with a script or formula, not by reading. Ask for the number of cells compared as well as the number that moved.
