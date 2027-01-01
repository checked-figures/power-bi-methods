# Blank Deneb visual in Power BI: what to check, in order

A broken Deneb chart does not tell the reader anything. The report page shows an empty box, or axes with no bars, and no message. The explanation is in Deneb's editor, and which tab to open depends on how the chart is blank.

This page gives the order to check things in, and the results of 15 small tests on made-up bookshop data. It also covers a separate problem: working Deneb charts that go missing from a PDF.

## Check in this order

1. **Look at how it is blank.** Axes with no bars: the code ran but did not find the data. Nothing at all: the code probably failed.
2. **Open the editor.** Select the visual's three dots, then **Edit**. You need to be editing the report; readers cannot open it.
3. **Open the Logs tab**, near the bottom. A red triangle on the tab means there is an error to read.
4. **No error? Open the Source tab.** It shows the rows and column names Power BI sent to Deneb. Compare each name with the `field` names in your code, letter by letter.
5. **Then open the Data tab.** [Deneb's guide](https://deneb.guide/docs/visual-editor#data-pane) says this shows the data after the chart's own steps, such as a `calculate`. If Source is right and Data is wrong, look at those steps.

## Three broken charts, and what each one says

| What we broke | On the report page | Logs tab |
|---|---|---|
| Field name `Sale` instead of `Sales` | Axes, no bars | No error |
| `Math.abs(datum.Sales)` in a formula | Nothing | `VegaEmbed error: Illegal callee type: MemberExpression` |
| Last closing bracket removed | Nothing | `Specification JSON parse error:` then `Expected ',' or '}' after property value in JSON at position 235 (line 18 column 1) at line 18` |

- **The wrong field name is the hardest to spot**, because nothing reports it. The Source tab listed `Sales` with four correct totals, while the code asked for `Sale`.
- **The `Math.abs()` message never mentions `Math`.** Deneb's formulas have their own functions, so write `abs(datum.Sales)`. That version drew correctly.
- **For the bracket, look at the line in the message and the line above it.** The editor put its red mark on line 17, the last line with code.

## Things that did not blank a chart

Each chart changed one thing from a plain bar chart that worked. All of these drew the right bars:

| What we changed | Result |
|---|---|
| Whole-number measure instead of a decimal one | Drew |
| Field name with spaces | Drew |
| Field name with spaces in a formula: `datum["Sales Amount Decimal"]` | Drew |
| The same formula with single quotes | Drew |
| Bars with text labels on top, SVG render mode | Drew |
| Bars with text labels on top, Canvas render mode | Drew |
| Plain bars, Canvas render mode | Drew |
| `"scale": {"zero": true}` with the Config filled in | Drew |
| Axis label colour set in both the Config and the chart code | Drew, and the chart code's colour was used |
| `abs()` in a formula | Drew |

If your chart is blank, start with the editor before you rewrite any of these.

**Tooltips** work, but the chart has to ask for one. With `"mark": {"type": "bar", "tooltip": true}`, holding the mouse over a bar showed the category and the sales figure. A chart without that setting showed nothing.

## Working charts that go missing from a PDF

A chart can be fine on screen and still be empty in a PDF. We exported the same three-page report from Power BI Desktop four times without changing it. The report has 12 working Deneb charts and one built-in chart.

| Page open when we exported | Working Deneb charts in the PDF | Missing |
|---|---|---|
| Not recorded | 5 of 12 | 7 |
| Page 1 | 6 of 12 | 6 |
| Page 3 | 4 of 12 | 8 |
| Page 2 | 4 of 12 | 8 |

Each time, one page came out complete. In the three exports where we recorded the open page, it was that page. We predicted the last result before running it. The built-in chart appeared every time.

The likely cause is timing: Desktop may capture a page before Deneb has finished drawing it. We have not proved that.

Nothing in the PDF says a chart is missing. So:

- open the page you most need before you export
- check every page of the PDF against the report before you send it

## What we tested, and what we did not

Tested on 1 January 2027 in Power BI Desktop 2.161.851.0, on one PC, with Deneb from AppSource. The editor showed Vega-Lite 6.4.3.

Not tested:

- PDF export from the Power BI website
- chart types other than simple bars
- the Data tab, which none of our three broken charts needed
- large amounts of data
- earlier versions of Deneb, where results may differ

## Try it

Open `Example_Bookshop_Deneb.pbip` from the [sample folder](../samples/blank-deneb) and refresh. Power BI fetches Deneb from AppSource, so you need to be online. Open the editor on the three charts marked "Broken on purpose", then try to repair them.
