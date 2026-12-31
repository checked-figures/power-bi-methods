# Example: the bookshop card

One card for the latest month in the filter: sales, the gap to target, the gap to last year and the biggest selling category, with a hover box. The title names the categories chosen. The data is made up.

It needs a table called `Sales`, with one row for each category in each month:

- `Month`: the first day of the month, as a date
- `Category`: text
- `Sales` and `Target`: numbers

It also needs two measures: `Sales Amount = SUM( Sales[Sales] )` and `Sales Target = SUM( Sales[Target] )`. The "Example Bookshop" samples in the Checked Figures repository have all of these.

## Measure 1: the text from data

Categories that tie are listed together. A month with no sales above zero gives a blank, and the card then says "none".

```dax
Biggest Seller =
    VAR _Month = MAX( Sales[Month] )
    VAR _Categories =
        FILTER(
            ADDCOLUMNS(
                CALCULATETABLE( VALUES( Sales[Category] ), Sales[Month] = _Month ),
                "@Sales", CALCULATE( [Sales Amount], Sales[Month] = _Month )
            ),
            [@Sales] > 0
        )
    RETURN
        CONCATENATEX( TOPN( 1, _Categories, [@Sales], DESC ), Sales[Category], ", ", Sales[Category], ASC )
```

## Measure 2: the filter in words

One category gives its name, several give "2 of 4 categories", and no filter gives "All categories". It counts the categories left after every filter except the month, so it also works when the slicer is on another table, such as a table of category groups.

```dax
Category Shown =
    VAR _Chosen = CALCULATETABLE( VALUES( Sales[Category] ), REMOVEFILTERS( Sales[Month] ) )
    VAR _HowMany = COUNTROWS( _Chosen )
    VAR _All = COUNTROWS( ALL( Sales[Category] ) )
    RETURN
        SWITCH(
            TRUE(),
            _HowMany = _All, "All categories",
            _HowMany = 1, CONCATENATEX( _Chosen, Sales[Category] ),
            _HowMany & " of " & _All & " categories"
        )
```

## Measure 3: the card

```dax
Bookshop Card HTML =
    VAR _Month = MAX( Sales[Month] )

    -- 1. Figures. Rounded once, so the words, signs and figures always agree.
    VAR _Sales = CALCULATE( [Sales Amount], Sales[Month] = _Month )
    VAR _Target = CALCULATE( [Sales Target], Sales[Month] = _Month )
    VAR _LastYear = CALCULATE( [Sales Amount], Sales[Month] = EDATE( _Month, -12 ) )
    VAR _GapTarget = ROUND( _Sales - _Target, 0 )
    VAR _GapLastYear = ROUND( _Sales - _LastYear, 0 )

    -- 2. Formats. The minus after each semicolon is the true minus sign (U+2212).
    VAR _Money = "£#,##0;−£#,##0"
    VAR _Percent = "+0.0%;−0.0%;0.0%"

    -- 3. Colours. Dark blue and dark orange, each readable on white. Never the only signal.
    VAR _Up = "#1F4E8C"
    VAR _Down = "#9A3412"
    VAR _Plain = "#4B5563"

    -- 4. Text from data, made safe for HTML. The ampersand must be replaced first.
    VAR _SellerAmp = SUBSTITUTE( COALESCE( [Biggest Seller], "none" ), "&", "&amp;" )
    VAR _SellerTags = SUBSTITUTE( SUBSTITUTE( _SellerAmp, "<", "&lt;" ), ">", "&gt;" )
    VAR _Seller = SUBSTITUTE( SUBSTITUTE( _SellerTags, "'", "&#39;" ), """", "&quot;" )
    VAR _ShownAmp = SUBSTITUTE( [Category Shown], "&", "&amp;" )
    VAR _ShownTags = SUBSTITUTE( SUBSTITUTE( _ShownAmp, "<", "&lt;" ), ">", "&gt;" )
    VAR _Shown = SUBSTITUTE( SUBSTITUTE( _ShownTags, "'", "&#39;" ), """", "&quot;" )

    -- 5. Comparison lines. A percentage is shown only when the base is above zero, and never as 0.0%.
    VAR _TargetRatio = IF( _Target > 0, DIVIDE( _GapTarget, _Target ) )
    VAR _TargetPercent =
        SWITCH(
            TRUE(),
            ISBLANK( _TargetRatio ), "",
            ROUND( ABS( _TargetRatio ), 3 ) = 0, " (less than 0.1%)",
            " (" & FORMAT( _TargetRatio, _Percent ) & ")"
        )
    VAR _TargetLine =
        SWITCH(
            TRUE(),
            ISBLANK( _Target ), "<span style='color:" & _Plain & ";'>No target set</span>",
            _GapTarget > 0, "<span style='color:" & _Up & ";'>▲ " & FORMAT( _GapTarget, _Money ) & " above target" & _TargetPercent & "</span>",
            _GapTarget < 0, "<span style='color:" & _Down & ";'>▼ " & FORMAT( ABS( _GapTarget ), _Money ) & " below target" & _TargetPercent & "</span>",
            "<span style='color:" & _Plain & ";'>● Level with target</span>"
        )
    VAR _LastYearRatio = IF( _LastYear > 0, DIVIDE( _GapLastYear, _LastYear ) )
    VAR _LastYearPercent =
        SWITCH(
            TRUE(),
            ISBLANK( _LastYearRatio ), "",
            ROUND( ABS( _LastYearRatio ), 3 ) = 0, " (less than 0.1%)",
            " (" & FORMAT( _LastYearRatio, _Percent ) & ")"
        )
    VAR _LastYearLine =
        SWITCH(
            TRUE(),
            ISBLANK( _LastYear ), "<span style='color:" & _Plain & ";'>No figures for last year</span>",
            _GapLastYear > 0, "<span style='color:" & _Up & ";'>▲ " & FORMAT( _GapLastYear, _Money ) & " up on last year" & _LastYearPercent & "</span>",
            _GapLastYear < 0, "<span style='color:" & _Down & ";'>▼ " & FORMAT( ABS( _GapLastYear ), _Money ) & " down on last year" & _LastYearPercent & "</span>",
            "<span style='color:" & _Plain & ";'>● Level with last year</span>"
        )

    -- 6. Hover box. Every value has words for a blank.
    VAR _Hover =
        "class='tooltipEnabled'"
            & " data-tooltip-title-00='Target' data-tooltip-value-00='" & IF( ISBLANK( _Target ), "not set", FORMAT( _Target, _Money ) ) & "'"
            & " data-tooltip-title-01='Same month last year' data-tooltip-value-01='" & IF( ISBLANK( _LastYear ), "no figures", FORMAT( _LastYear, _Money ) ) & "'"
            & " data-tooltip-title-02='Biggest seller' data-tooltip-value-02='" & _Seller & "'"

    -- 7. The card.
    VAR _Box = "style='box-sizing:border-box;padding:16px;background:#FFFFFF;color:#1F2933;font-family:Segoe UI,sans-serif;font-size:14px;line-height:1.4;overflow-wrap:anywhere;'"
    VAR _Title = "<div style='color:" & _Plain & ";'>Sales, " & FORMAT( _Month, "mmmm yyyy" ) & " · " & _Shown & "</div>"
    RETURN
        SWITCH(
            TRUE(),
            ISBLANK( _Month ), "<div " & _Box & ">No sales records for this selection</div>",
            ISBLANK( _Sales ), "<div " & _Box & ">" & _Title & "<div>No sales recorded for this month</div></div>",
            "<div " & _Hover & " " & _Box & ">"
                & _Title
                & "<div style='font-size:36px;font-weight:700;line-height:1.2;'>" & FORMAT( ROUND( _Sales, 0 ), _Money ) & "</div>"
                & "<div>" & _TargetLine & "</div>"
                & "<div>" & _LastYearLine & "</div>"
                & "<div style='color:" & _Plain & ";'>Biggest seller: " & _Seller & "</div>"
                & "</div>"
        )
```

## What it should show

These use the sample data as it stands. Sizes are in pixels.

| Filter | Main figure | Against target | Against last year | Hover box |
|---|---|---|---|---|
| December 2026 | £20,676 | ▼ £254 below target (−1.2%) | ▲ £76 up on last year (+0.4%) | £20,930; £20,600; Fiction |
| December 2026, Children only (named in the title) | £5,340 | ▼ £120 below target (−2.2%) | ● Level with last year | £5,460; £5,340; Children |
| March 2025 | £10,450 | ▲ £100 above target (+1.0%) | No figures for last year | £10,350; no figures; Fiction |
| March 2027 (no rows) | No sales records for this selection | | | none |

With several months selected, or no month filter, the card shows the latest one.

## If the report has a calendar table

The card works out its months from `Sales[Month]`. If the slicer uses a date from a separate calendar table, the calendar's filter stays on while the card looks for last year, and it finds nothing. The card then says "No figures for last year" when there are some. A year to date shows one month only.

Do not change the card. Add one more measure and put that in the visual. It reads the month chosen, clears the calendar, and hands the month to the card:

```dax
Bookshop Card For Calendar =
    VAR _Month = MAX( Sales[Month] )
    RETURN CALCULATE( [Bookshop Card HTML], REMOVEFILTERS( 'Calendar' ), Sales[Month] = _Month )
```

Change `'Calendar'` to the name of your table. The same wrapper works for the pattern below.

## A card that covers several months

This example shows one month. For a year to date, replace the figures at the top with a period, and count the months that have figures in both years. This pattern starts the year in January. For a year that starts in April, use `DATE( YEAR( EDATE( _Month, -3 ) ), 4, 1 )`.

```dax
VAR _Month = MAX( Sales[Month] )
VAR _Start = DATE( YEAR( _Month ), 1, 1 )
VAR _Filled =
    FILTER(
        CALCULATETABLE( VALUES( Sales[Month] ), Sales[Month] >= _Start, Sales[Month] <= _Month ),
        NOT ISBLANK( [Sales Amount] )
    )
VAR _Matched =
    FILTER(
        _Filled,
        VAR _YearBefore = EDATE( Sales[Month], -12 )
        RETURN NOT ISBLANK( CALCULATE( [Sales Amount], Sales[Month] = _YearBefore ) )
    )
VAR _MonthsNow = COUNTROWS( _Filled )
VAR _MonthsBefore = COUNTROWS( _Matched )
VAR _Sales = SUMX( _Filled, [Sales Amount] )
VAR _Target = SUMX( _Filled, [Sales Target] )
VAR _LastYear =
    SUMX( _Matched, VAR _YearBefore = EDATE( Sales[Month], -12 ) RETURN CALCULATE( [Sales Amount], Sales[Month] = _YearBefore ) )
VAR _GapLastYear = ROUND( _Sales - _LastYear, 0 )
VAR _LastYearLine =
    SWITCH(
        TRUE(),
        ISBLANK( _MonthsBefore ), "No figures for last year",
        _MonthsBefore < _MonthsNow, "Last year has figures for only " & _MonthsBefore & " of these " & _MonthsNow & " months",
        _GapLastYear > 0, "▲ " & FORMAT( _GapLastYear, "£#,##0" ) & " up on last year",
        _GapLastYear < 0, "▼ " & FORMAT( ABS( _GapLastYear ), "£#,##0" ) & " down on last year",
        "● Level with last year"
    )
```

`_Target` covers the same months as the sales. Do not keep the one-month target from the example, or a year of sales is compared with one month's target. If some months may have no target, count them as `_Matched` does for last year, and say so.

Use `_LastYearLine` as the last-year line, and use `_LastYear` in the hover box only when the two counts are equal. Say the period in the title, for example "Sales, January to June 2026". If `_MonthsNow` is blank, show the "no sales" message. If it is lower than the number of months in the title, a month is missing this year: say that too.

## What was tested

Tested on 31 December 2026 on the sample model, open in Power BI Desktop, by running queries against it.

- **Every month.** The words and figures for all 24 months, on the card and in the hover box, matched figures worked out separately from the raw rows.
- **The awkward cases.** All ten rows of `queries/check-edge-cases.dax` passed.
- **Several months.** The year-to-date pattern above was tested in a query, for all 24 months, and again with the first three months of 2025 removed. Its figures and words matched ones worked out from the raw rows.
- **With a calendar table.** With the month chosen from a calendar, the card alone was wrong for 12 of the 24 months, and the year-to-date pattern for 23. With the extra measure, both were right for all 24. Filters on a category and on a category group were also tried.
- **The checks can fail.** Comparing with the wrong month of last year made 13 of the 24 months disagree. An ordinary hyphen in place of the minus sign, and a missing `&` step, each passed all 24 real months and were caught only by the edge-case query.
- **A local picture.** In Microsoft Edge, the card was drawn 320 wide. The usual card was 154 high, which fits a visual 220 high. With 87 characters in both the title and the last line it was 232 high, which does not: allow 260, or shorten the names.

- **In Power BI Desktop.** The card was placed in HTML Content Secure, 320 by 220, for December 2026, March 2025 and December 2026 with Children only. A person checked the March 2025 card on screen, and it showed what the table above says.

**Not tested:** this measure on the Power BI website or in a PDF. The write-up tested a simpler card there, with the same kind of hover box and inline styles. The year-to-date pattern has not been drawn as a card.
