# What differs by kind of object

The steps are the same for all of them. These are the points that change.

## Contents

- [Measure](#measure)
- [Calculated column](#calculated-column)
- [Calculated table](#calculated-table)
- [Relationship](#relationship)
- [Query](#query-power-query)
- [Renaming or deleting](#renaming-or-deleting)
- [What was tested](#what-was-tested)
- [Using the snapshot tool when the change is not a measure](#using-the-snapshot-tool-when-the-change-is-not-a-measure)

## Measure

- Measures are [worked out when needed and not stored](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-calculations-options#measures). No refresh is needed, so do not do one between the two snapshots.
- In DAX query view, a person can put the new text in a `DEFINE MEASURE` block and choose [**Update model: Overwrite measure**](https://learn.microsoft.com/en-us/power-bi/transform-model/dax-query-view#update-model-measures-using-codelens). That is a write to the model, so it needs the yes. **Update model with changes** writes every changed measure in the block. Keep only the agreed one in the query.
- After the change, check the format, folder and description as well as the formula.

## Calculated column

- The values are [stored in the model and worked out at refresh](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-calculations-options#calculated-columns-dax). If you change the text through TMDL view, you [must refresh by hand](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-tmdl-view#apply-changes-to-the-semantic-model) before it takes effect. Until then its values are not ready. In our test, a measure that read the changed column came back blank until the refresh, although the new text read back correctly.
- Unlike a measure, a column can be a slicer, an axis or a filter. Its **list of values** matters as well as the totals. Record the number of rows for each value, before and after. `queries/try_column.dax` shows how, and lets you try the new formula first.
- **Splitting by the changed column moves every measure, not only those that name it.** In our test, 11 figures moved in the one measure that used the column, and 12 more in the other six when split by it. Put both groups in the expected list.
- Follow the chain into relationships, sort-by columns and other calculated columns, not only measures.

## Calculated table

- It is [recalculated when a table it reads from is refreshed](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-calculated-tables).
- Record the row count, the column names and the data types, before and after. A changed column name can break anything that uses it.
- Check its relationships still exist afterwards.
- Break the figures down by the table's own columns as well as by the main table's. In our test, moving one category to another group left total sales unchanged and moved the split by group.

## Relationship

- No formula changes, so nothing looks different in the code. Microsoft warns that new relationships, or a change of active relationship, can make results [change in ways you might not expect](https://learn.microsoft.com/en-us/dax/dax-overview#working-with-tables-and-columns).
- Do not rely on a list of dependants here. Compare **every** measure, broken down by columns from both tables.
- **A total can look perfect when a relationship is broken.** In our test, switching one off left total sales at £289,698. Split by group, every group then showed £289,698 too. Only a split by a column from the other table shows this.
- Write down all the settings first: both columns, the number of matches allowed on each side, the filter direction, and whether it is active. `queries/read_relationships.dax` returns them.
- Count the key values that have no match on the other side, before and after. The two sides [do not have to match](https://learn.microsoft.com/en-us/dax/dax-overview#working-with-tables-and-columns) for a relationship to exist, and unmatched values can affect results.

## Query (Power Query)

- **The change needs a refresh, and a refresh can bring in new data.** Then you cannot tell which one moved a figure. To keep them apart:
  1. Refresh with the old query.
  2. Record the figures, and a fingerprint (hash) of each source file if the source is files.
  3. Ask for the yes. If the source changes while you wait, start again from 1.
  4. Make the change, apply it and refresh straight away.
  5. Record again.
  6. Compare the row count and latest date with `queries/model_check.dax`, and take the fingerprint again.

  The snapshot tool always says that a comparison is not fair if the data was refreshed in between. For a query change you cannot avoid that. A matching fingerprint shows that the source stood still, and then the comparison is fair.

  If the source changed in between, the comparison is not clean. Repeat it with a source that is standing still, such as a copy of the files.
- **Work out the expected figures from the source, and test the method first.** Apply the old rule to the source yourself, and check that it gives the figures in the model now. Then apply the new rule.
- **You cannot try a query change with DAX.** Use the editor's preview instead. Before the person applies it, give them two values to look for: one that should change and one that should not.
- **Steps for a person:** choose **Transform data**, select the query, open **Advanced Editor**, replace the text, choose **Done**, check the two values, then choose **Close & Apply**. To back out before applying, close the editor and discard the changes.
- **Reading it back:** line endings and spacing at the ends of lines may be stored differently from the text that was pasted. That is not a change. Any other difference is.
- **An old figure corrected in the source is harder to spot than a new month.** The row count and latest date stay the same. In our test, one corrected figure still gave `STOP`, because the expected file held the exact values.
- **An edit in Power Query Editor reaches the model only after [Close & Apply](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-query-overview#saving-your-work).** Until then `queries/read_table.dax` returns the old query and no figure moves. If a change seems to have done nothing, check this before editing again.
- **Refresh every query that uses the changed one.** In our test, Close & Apply did this by itself. Refreshing only the changed table through a connection did not: a second table built from the same query kept its old figures.
- **A failed refresh can look healthy.** In our test, a query that no longer returned a column the model needs made the refresh fail. The new query text was in the model, every measure was still valid, and the figures were the old ones. Check with `queries/refreshed_times.dax` that the time has moved on for every table built from the query. If it has not, the figures say nothing about your change.
- `queries/all_links.dax` showed the link between two loaded queries, as type `PARTITION`. The snapshot tool does not follow these links, and lists such a measure as "not linked", so use `--all`. We did not test parameters, or queries that are not loaded. Read the queries themselves for those.
- Compare column names and types as well as figures.
- A query can contain server names and file paths. Check before pasting one anywhere.

## Renaming or deleting

- Expect breakage outside the formulas. Microsoft notes that renaming a field in TMDL view [may break visuals that use it](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-tmdl-view#apply-changes-to-the-semantic-model).
- "No dependants in the model" does not mean unused. Visuals, filters and other reports do not appear in the list. If the report is saved as a project, search its files for the name. Otherwise ask the person to look.
- Keep the full definition of anything you delete, not only its name.
- To compare after a delete, leave the deleted measure out of both queries and expect no moves in the rest.

## What was tested

Tested on 31 December 2026 on a copy of the bookshop model, with a calculated column (season), a small calculated table (category groups) and one relationship added. Seven measures were compared by total, month, category, group and season: 231 figures. The changes were made through a connection to Power BI Desktop, not in TMDL view.

| Change | Figures that moved | After undoing it |
|---|---|---|
| Calculated column: one more month counted as summer | 23 | None differ |
| Calculated table: one category moved to another group | 38 | None differ |
| Relationship switched off | 42 | None differ |

A Power Query change was tested on another copy, which loads its sales from a CSV file and has a second query built from the first. The change took returns off sales. Six measures were compared: 318 figures.

| Power Query test | Result |
|---|---|
| Changed in Power Query Editor, not yet applied | Nothing moved, and the model still held the old query |
| Close & Apply | `PASS`: 189 figures moved, all as worked out from the file |
| Same change through a connection, only that table refreshed | `STOP`: 53 expected moves missing |
| Same, everything refreshed | `PASS`: the same 189 |
| Undone and refreshed | `PASS`: none differ |
| A new month arrived in the file with the change | `COULD NOT RUN`: the list of months had changed |
| One old figure corrected in the file with the change | `STOP` |
| Query changed so that a needed column was missing | The refresh failed and the old figures stayed |

An assistant that had not seen this skill before then used it for a second change: returns taken off from January 2026 only. It predicted 151 moves and warned that the two years would no longer be comparable. The new query was then put in without a refresh. It noticed that the refresh time had not moved, and asked for the refresh. After that, all 151 moves matched. Some of the wording above was added because of what it found.

Not tested: databases and online sources, incremental refresh, parameters, and queries that are not loaded.

## Using the snapshot tool when the change is not a measure

1. Use `queries/all_links.dax` to find the measures that read the column or table, directly or through something else.
2. Name those measures with `--changed`, once each.
3. Add `--all`, so that measures you missed are still compared.
4. For a relationship, choose `--by` columns from both tables.
