# Hover boxes on an HTML card in Power BI, and why the card can vanish from a PDF

You can build a Power BI card from a single DAX measure that returns HTML, and give it a hover box with no script and no extra fields. If people will export the report to PDF, the edition of the visual you choose matters, and testing in Power BI Desktop alone will not show you the problem.

This page gives a working measure and the results of our tests. The data is made up, for an invented bookshop.

## What you need

- Power BI Desktop.
- The **HTML Content** visual by Daniel Marsh-Patrick, from AppSource. It has two editions: the regular one, and **HTML Content Secure**, which is certified by Microsoft and was called HTML Content (lite) before version 2.0.

## The hover box

The visual has this feature built in. Its guide calls it [Manual (Independent) Tooltip Binding](https://html-content.com/docs/interactivity#manual-independent-tooltip-binding). You need two things on an HTML element:

1. The class `tooltipEnabled`.
2. A pair of attributes for each line in the box: `data-tooltip-title-00` for the label and `data-tooltip-value-00` for the figure. Use `01`, `02` and so on for more lines. The endings must match within a pair.

Here is a complete card. It shows sales for the latest month. The hover box adds the target, the same month last year and the year to date.

```dax
Sales Card HTML =
VAR _Month = MAX( Sales[Month] )
VAR _Sales = CALCULATE( [Sales Amount], Sales[Month] = _Month )
VAR _Target = CALCULATE( [Sales Target], Sales[Month] = _Month )
VAR _LastYear = CALCULATE( [Sales Amount], Sales[Month] = EDATE( _Month, -12 ) )
VAR _YearToDate = CALCULATE( [Sales Amount], Sales[Month] >= DATE( YEAR( _Month ), 1, 1 ), Sales[Month] <= _Month )
VAR _Gap = _Sales - _Target
VAR _Money = "£#,##0"
VAR _Hover =
    "class='tooltipEnabled'"
        & " data-tooltip-title-00='Target' data-tooltip-value-00='" & FORMAT( _Target, _Money ) & "'"
        & " data-tooltip-title-01='Same month last year' data-tooltip-value-01='" & IF( ISBLANK( _LastYear ), "no figures", FORMAT( _LastYear, _Money ) ) & "'"
        & " data-tooltip-title-02='Year to date' data-tooltip-value-02='" & FORMAT( _YearToDate, _Money ) & "'"
RETURN
    "<div " & _Hover & " style='font-family:Segoe UI,sans-serif;padding:16px;color:#1F2933;'>"
        & "<div style='font-size:14px;color:#52606D;'>Sales, " & FORMAT( _Month, "mmmm yyyy" ) & "</div>"
        & "<div style='font-size:36px;font-weight:700;'>" & FORMAT( _Sales, _Money ) & "</div>"
        & "<div style='font-size:14px;'>" & IF( _Gap >= 0, "▲ ", "▼ " ) & FORMAT( ABS( _Gap ), _Money )
        & IF( _Gap >= 0, " above target", " below target" ) & "</div>"
        & "</div>"
```

It reads one table, `Sales`, with a `Month` column holding the first day of each month, plus `Sales` and `Target`. `[Sales Amount]` and `[Sales Target]` are plain sums of the last two. The year to date runs from January.

Put the measure in the visual's **Values** field. For December 2026 in the sample, the card shows £20,676 and "▼ £254 below target". The hover box shows:

| Line | Figure |
|---|---|
| Target | £20,930 |
| Same month last year | £20,600 |
| Year to date | £145,482 |

Three things to watch:

- **Handle blanks.** In the first year there is no last year. Without the `ISBLANK` check, the measure returned a label with no figure beside it.
- **Watch for apostrophes.** The attributes here sit inside single quotes, so a text value such as `Children's books` would end the attribute early. If you show text, replace `'` with `&#39;` first.
- **Keep the essentials on the card.** A hover box never appears in a PDF or on paper.

## Exporting to PDF

We put the same measure in three cards on one page and exported the page twice.

| Card | PDF from Power BI Desktop | PDF from the Power BI website |
|---|---|---|
| HTML Content (regular) | Card shown | Message that the visual does not support exporting |
| HTML Content (regular), legacy rendering on | Card shown | Message that the visual does not support exporting |
| HTML Content Secure | Card shown | Card shown |

The hover box worked on all three cards, both in Desktop and in the browser.

The website result matches the documentation. Microsoft says [custom visuals are not supported for PDF export unless they are certified](https://learn.microsoft.com/en-us/power-bi/collaborate-share/end-user-pdf#visuals-that-arent-supported), and the visual's author recommends [the Secure edition if you need to export](https://html-content.com/docs/visual-editions#when-to-choose-which-edition).

Desktop is the surprise. The regular edition's cards appeared in the PDF there. Microsoft's page does say a PDF from the website may not match one from Desktop, but its list of unsupported visuals does not mention this difference. So an author can test a PDF in Desktop, see every card, publish the report, and leave readers with a PDF full of messages. Test the export in both places.

## Which edition to choose

- **Readers may export from the website:** use HTML Content Secure.
- **You need remote images, web fonts or scripts:** Secure removes them, so use the regular edition and tell readers it will not export from the website.
- **Not sure:** start with Secure. The author gives the same advice.

If you switch an existing report, check the [list of what Secure removes](https://html-content.com/docs/sanitization) and look at every card afterwards.

## What we tested, and what we did not

Tested on 31 December 2026 with Power BI Desktop 2.161.851.0, and the Power BI website, on one page with three cards.

Not tested:

- hover boxes in the mobile app
- PowerPoint export and emailed subscriptions
- Power BI Report Server
- other uncertified visuals, which may behave differently

Power BI and the visual both change, so test your own report in the place your readers will use it.

## Related

The [HTML cards skill](../skills/html-cards) helps an AI assistant build and check a card like this one.

## Try it

Open `Example_Bookshop.pbip` from the [sample folder](../samples/example-bookshop), refresh if the cards are blank, and hold the mouse over each figure. Export to PDF from Desktop, then publish to a workspace of your own and export again from the browser.
