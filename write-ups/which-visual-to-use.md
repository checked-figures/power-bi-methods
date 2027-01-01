# Built-in, HTML or Deneb: which to use in Power BI, and why

Power BI gives you its own charts. Two free add-on visuals let you go further: **HTML Content**, where a measure writes a small web page, and **Deneb**, where you describe a chart in code (Vega-Lite).

We made the same charts all three ways on made-up bookshop data, then timed them. This page says which we would use, and shows the results behind it.

## The short answer

| You want | Use | Why |
|---|---|---|
| A standard bar, column or line chart, or a table | **Built-in** | Quickest to draw and least to set up |
| A grid coloured by value | **Built-in** matrix | Did the job with colour rules |
| A card mixing a headline, a sentence and a small chart | **HTML** | One visual, and the text arranges itself |
| Several small charts in your own layout | **One HTML card** holding them all | As quick as built-in when we timed eight |
| A statistical or unusual chart | **Deneb** | Works out things like middle values and axes for you |

Two rules cover most cases:

1. **Start with built-in.** Move on only when it cannot show what you need.
2. **Keep Deneb to one chart a page where you can.** The number of Deneb charts is what costs time.

## Speed: the number of charts matters most

Time from the page changing to the last chart being drawn, with eight small bar charts on a page:

| Eight charts on a page | Power BI Desktop | Power BI website |
|---|---|---|
| Built-in | 0.2 to 0.3 seconds | 0.3 seconds or less |
| One HTML card holding all eight | 0.2 seconds | 0.2 to 0.3 seconds |
| Eight separate HTML visuals | 0.5 to 1.0 seconds | 1.1 to 1.6 seconds |
| Eight Deneb visuals | 6.8 to 7.0 seconds | 4.8 to 5.2 seconds |

A single Deneb chart took about 1.1 to 1.3 seconds in the same Desktop test.

This fits our own experience. An earlier report of ours had 6 to 9 Deneb charts on a page and was slow to move around. We did not time those pages.

## Speed: more data made little difference

One dot chart on a page, in Desktop:

| Dots | Built-in | Deneb | HTML |
|---|---|---|---|
| 100 | 0.2 to 0.4 seconds | 0.7 to 0.9 seconds | 0.1 seconds or less |
| 1,000 | 0.1 to 0.2 seconds | 0.6 to 0.7 seconds | 0.1 to 0.3 seconds |
| 3,000 | 0.2 seconds or less | 1.0 seconds | 0.2 to 0.3 seconds |

Thirty times the dots added about 0.3 seconds at most. So one detailed Deneb chart is a better choice than several simple ones.

**Watch for HTML and Deneb on the same page.** With all three types of 3,000-dot chart on one page, the HTML chart took 2.3 seconds and appeared at the same moment as the Deneb one. On its own page it took 0.3 seconds or less. A second test page showed the same pattern. We do not know the cause.

## What each one can draw

| Design | Built-in | HTML | Deneb |
|---|---|---|---|
| **Summary card:** headline, changing sentence, small chart | Three visuals placed together | One visual. Text wraps by itself, and part of a sentence can be bold or coloured | One visual, but we had to position the text and choose where lines break |
| **Coloured grid:** takings by weekday and hour | Worked. Busiest hour coloured, not outlined | Worked, busiest hour outlined | Worked, busiest hour outlined |
| **A dot for every day,** with a box for the typical range | Dots only, and weekdays showed as numbers | Complete, but the measure had to calculate every position | Complete. Deneb worked out the boxes and the axis |

These are our own versions. Someone with more practice may get further with any of the three.

## Clicking, hover boxes and PDF

- **Clicking a bar to filter the page** worked in all three. Built-in needs no setup. In Deneb you switch selection on. In HTML you add the category to the Context field and switch cross-filtering on.
- **Hover boxes** worked in all three.
- **PDF from the Power BI website** was complete for all three. For HTML, choose the **Secure** edition: see [hover boxes and PDF export](hover-boxes-and-pdf-export.md).
- **PDF from Desktop** was complete in these tests too, but in another test Deneb charts on other pages came out empty: see [blank Deneb visual](blank-deneb-visual.md). Check every page before you send it.

## How we timed it

We recorded the screen while changing pages, then read the recording frame by frame.

**Do not use Performance analyzer to rank these three.** It gave about 0.23 seconds for each of them on a page where the recording showed 0.3 seconds or less for built-in and about 1.1 seconds for the other two.

## What we tested, and what we did not

Tested on 1 January 2027 on one PC, with Power BI Desktop 2.161.851.0, Deneb 2.0, HTML Content (Secure) and the Power BI website. Most pages were timed on two to four visits, so treat the figures as a guide to size, not exact values.

Not tested:

- slow calculations, which add their own wait to any visual
- more than 3,000 dots
- slower PCs, phones and PowerPoint
- the dot chart sizes on the website

## Try it

Open the sample files and change pages yourself: [Example_Bookshop_Three_Ways](../samples/three-ways) (clicking and hover boxes), [Example_Bookshop_Chart_Count](../samples/chart-count), [Example_Bookshop_Data_Size](../samples/data-size) and [Example_Bookshop_Flexibility](../samples/flexibility). If the visuals are blank, choose **Refresh now**. Power BI fetches the two add-on visuals from AppSource, so you need to be online.
