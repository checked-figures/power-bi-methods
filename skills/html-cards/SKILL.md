---
name: html-cards
description: Builds and checks HTML cards in Power BI, where one DAX measure returns HTML and the HTML Content visual (by Daniel Marsh-Patrick) shows it. Covers when a normal visual is better, which edition to choose so the card survives PDF export from the Power BI website, how to write the measure safely (inline styles, text from data, minus signs, blanks, hover boxes), colour that does not rely on red and green, and the awkward cases to test. Use before building or changing an HTML card, or when one shows wrong, broken or missing content, or vanishes from a PDF. Includes a tested example measure and check queries.
---

# HTML cards in Power BI

An HTML card is one DAX measure that returns HTML, shown by the **HTML Content** visual from AppSource. The measure does everything: the figures, the words, the colours and the layout. That gives you control, and it means Power BI will not catch your mistakes for you.

**Rules throughout**

- Never save a measure to someone's model without their yes. Test it in a query first, with `DEFINE MEASURE`, which saves nothing.
- Say what you tested and what you did not.
- **No connection to the model?** Give the person the query to run in DAX query view in Power BI Desktop, and ask for the result. Do not guess the figures.

## 1. Choose the right visual

Start with a normal visual. Power BI's own [card visual](https://learn.microsoft.com/en-us/power-bi/visuals/power-bi-visualization-card) already shows a main figure with reference labels, details, images and conditional colours.

| Use an HTML card when | Use a normal visual when |
|---|---|
| The wording must change with the figures, such as "£254 below target" or "No figures for last year" | The normal card can already show it |
| You need a layout the normal card cannot make | People need to click it to filter the page |
| One measure should control the words, signs and colours together | People need a table, a slicer or drill-through |

Limits of a card built from a single measure, from the [visual's guide](https://html-content.com/docs/interactivity): it cannot filter other visuals, and it cannot use a report page as its tooltip. Clicking to filter needs a column in the visual's **Context** field.

Some organisations block visuals that Microsoft has not certified. Ask before you build.

## 2. Choose the edition

There are two editions, and they are separate visuals. **HTML Content Secure** is certified by Microsoft. It was called HTML Content (lite) before version 2.0. The **regular** edition is not certified.

We put the same card in both editions and exported it to PDF:

| Edition | PDF from Power BI Desktop | PDF from the Power BI website |
|---|---|---|
| Regular | Card shown | Message that the visual does not support exporting |
| Secure | Card shown | Card shown |

Tested on 31 December 2026 with Power BI Desktop 2.161.851.0 and the Power BI website, on one page. PowerPoint export, emailed subscriptions, the mobile app and Report Server were not tested. The website result agrees with [Microsoft's page on PDF export](https://learn.microsoft.com/en-us/power-bi/collaborate-share/end-user-pdf#visuals-that-arent-supported).

- **People may export from the website, or you are not sure:** use Secure. The [author gives the same advice](https://html-content.com/docs/visual-editions#when-to-choose-which-edition).
- **You need remote images, web fonts or scripts:** Secure removes them. Use the regular edition, and tell people it will not export from the website.
- **A good PDF from Desktop proves nothing about the website.** Test both.

## 3. Write the measure

Work from the example in [references/example-card.md](references/example-card.md). Keep its order: figures, formats, colours, safe text, lines, hover box, card.

**Styles.** Put them inside each element: `<div style='font-size:14px;'>`. Use single quotes in the HTML, because DAX text uses double quotes. Avoid scripts and links to outside files. Secure strips them, along with [other items on this list](https://html-content.com/docs/sanitization).

**Text that comes from data.** Any name or label from a table can hold characters that HTML reads as code. Replace all five, with `&` first. If `&` comes later, it damages the replacements already made.

| Character | Replace with |
|---|---|
| `&` | `&amp;` |
| `<` | `&lt;` |
| `>` | `&gt;` |
| `'` | `&#39;` |
| `"` | `&quot;` |

An apostrophe in a name such as `Children's books` would otherwise end a hover box value early. It is also a safety point: the regular edition [does not clean the content](https://html-content.com/docs/sanitization), and from version 2.0 it [can run scripts](https://html-content.com/docs/visual-editions).

**Minus signs.** Use the true minus sign, `−`, which is wider than a hyphen and easier to see. Put it in the format, after the semicolon: `FORMAT( x, "£#,##0;−£#,##0" )`. Never swap every hyphen in the finished HTML, because style names such as `font-size` contain them.

**Rounding.** Round the difference first, then use that one value for the word, the arrow and the figure. Otherwise a gap of 40p can read "▼ £0 below target".

**The filter.** If a slicer changes what the figure means, say so on the card: the one name chosen, "2 of 4 categories", or "All categories". The example does this in its title.

**Cards that cover several months.** For a year to date or a quarter, agree two things before you start: which month the year begins in, and which month ends the period. Show the period on the card, such as "January to June 2026". Compare like with like: if last year has fewer months of figures than this year, show no rise or fall. Say "Last year has figures for only 9 of these 12 months". The same goes for a target. There is a tested pattern in the example file.

**A separate calendar table.** Ask which column the date slicer uses. If it belongs to a calendar table, a card that looks up last year or adds up months can say "No figures for last year" when there are some. Use the extra measure in the example file, and test with the filter on the calendar's column.

**Blanks.** `FORMAT` turns a blank into empty text, which leaves a label with nothing beside it. Test with `ISBLANK` and say what is missing:

- no rows at all: "No sales records for this selection"
- a month with no sales figure: "No sales recorded for this month"
- no last year: "No figures for last year"
- no target: "No target set"

Zero is not blank. Show £0 as £0. In DAX, `= 0` is also true for a blank, so use `ISBLANK` or `==`.

**Percentages.** Show one only when the figure you divide by is above zero. A percentage of a zero or negative base misleads. A real gap must not read "(0.0%)": the example says "less than 0.1%".

**Hover box.** Add the class `tooltipEnabled` to an element, then a pair of attributes for each line:

```html
<div class='tooltipEnabled'
     data-tooltip-title-00='Target' data-tooltip-value-00='£20,930'
     data-tooltip-title-01='Same month last year' data-tooltip-value-01='£20,600'>
```

The endings (`00`, `01`) must match within a pair. Give every blank a word, and make text safe here too. **Figures shown only in a hover box are lost in a PDF and on paper.** Anything a PDF reader needs goes on the card. People who do not use a mouse may not reach the box either.

## 4. Colour

- Never let colour carry the meaning alone. Add an arrow and a word: "▼ £254 below target".
- Avoid red against green. The example uses dark blue and dark orange.
- Text needs a contrast of at least 4.5 to 1 against its background, as [Microsoft's accessibility page](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-accessibility-creating-reports) advises. The example's four text colours measure from 7.3 to 14.8 on white.
- Set the card's background in the measure, or check the text against the page colour as well.
- Up is not always good. For a cost, decide what each colour means before you write the measure.

## 5. Test the awkward cases

Write down what each case should show before you run it.

| Case | What to look for |
|---|---|
| A negative figure | True minus sign, words that still make sense, no percentage of a negative base |
| A month with no data | A clear message, not an empty card or a loss of 100% |
| A month with no last year | Words in place of the figure, on the card and in the hover box |
| A zero target | The gap in pounds, no percentage, no error |
| Several months, with part of last year missing | Words saying how many months there are, and no rise or fall |
| A very small gap | "Less than 0.1%", not "0.0%" |
| The longest text | Fits the card, with special characters showing correctly |

Also test a missing target, a gap of exactly nothing, and a normal month.

If your data has no such case, make one inside the query. [queries/check-edge-cases.dax](queries/check-edge-cases.dax) shows how: it defines `Sales Amount` and `Sales Target` with made-up values for single months. For a card that adds up several months, make a whole period negative, zero or blank instead, because one odd month disappears into the total. It holds the whole example card. The comments mark where to paste yours and which expected texts to rewrite. One trap: other measures already saved in the model ignore a version defined in your query. Define every measure between the one you changed and the card as well.

## 6. Check it in four places

A pass in one place does not cover the others.

1. **In a query.** Run the card for every month and every awkward case, and read the HTML text. Compare the figures with ones worked out separately from the raw data, not with the same measures. [queries/check-every-month.dax](queries/check-every-month.dax) lists the card for every month.
2. **On the page.** Get HTML Content (the edition you chose) from AppSource. With the person's yes, save the measure and put it in the visual's **Values** field. Start at 320 wide and 220 high, the size that suits the example; long names need about 260 high. Look at it in the longest case and the empty case. Hold the mouse over it. Change each slicer.
3. **In the browser.** Publish it, if the person agrees, and look again where readers will use it.
4. **In a PDF.** Export from the website as well as from Desktop.

**A quick local look.** Before step 2 you can save the HTML in a file and open it in a browser, inside a box the size of the card. It shows wrapping, cut-off text and colour early. It is not the visual: it does not show the hover box, what Secure removes, or how Power BI sizes the card. Leave spare height, and never report it as "tested in Power BI".

**Something missing in Secure?** While editing the report, turn on **Content formatting**, then **Enable diagnostics**, and open the [Sanitizer tab](https://html-content.com/docs/diagnostics). It lists what was removed.

## What to report

- The measure, and whether it is saved in the model or only tested in a query.
- Each case: what you expected and what it showed.
- Which of the four places you checked, and which you did not.
- The edition, and whether PDF export from the website was tested.
