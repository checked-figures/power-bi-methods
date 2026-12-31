# The message that asks for a yes

Fill in every line. If you cannot fill one in, you are not ready to ask. Keep it short. If many figures should move, group them and put the full list in a file.

## Template

> **Model:** [name], data to [latest date]
>
> **Change:** [object type and name], in table [name]. One change only.
>
> **Why:** [one sentence]
>
> **Now:**
> ```
> [full current text]
> ```
> **New:**
> ```
> [full new text]
> ```
> **How:** [who makes the change, and where; whether a refresh is needed]
>
> **Also uses it:** [every dependant, to the end of the chain, or "nothing in the model"]
>
> **Should move:** [measure, which rows, from what to what]
>
> **Should not move:** everything else. I will compare [number] figures by [breakdowns].
>
> **I will stop and undo if:** [stop rule]
>
> **Way back:** [name of the saved copy], and the old text above.
>
> **Not covered:** [visuals, other reports, descriptions that will be out of date, anything left out]
>
> Shall I make this change? Please answer yes or no, or tell me what to alter.

If the person will make the change, say so throughout: "I will ask you to undo it if" and "Are you happy to make this change exactly as shown?"

## Filled in

> **Model:** Example Bookshop Checks, data to December 2026
>
> **Change:** measure *Sales Last Year*, in table Sales. One change only.
>
> **Why:** the card is blank for 2025, and you asked for £0.
>
> **Now:**
> ```dax
> SUMX(
>     VALUES( Sales[Month] ),
>     VAR _YearBefore = EDATE( Sales[Month], -12 )
>     RETURN CALCULATE( [Sales Amount], Sales[Month] = _YearBefore )
> )
> ```
> **New:**
> ```dax
> COALESCE(
>     SUMX(
>         VALUES( Sales[Month] ),
>         VAR _YearBefore = EDATE( Sales[Month], -12 )
>         RETURN CALCULATE( [Sales Amount], Sales[Month] = _YearBefore )
>     ),
>     0
> )
> ```
>
> **Also uses it:** *Change on Last Year*, and through that, *Months Up on Last Year*.
>
> **Should move:** *Sales Last Year*, from blank to £0, in the 12 months of 2025.
>
> **Should not move:** everything else.

Filling in "Also uses it" is where this plan fails. *Change on Last Year* skips a month when last year is blank, so it would move too. A trial with `queries/try_first.dax` gives £145,128 for its total, not £558. So do not send this one. Send a request to add *Sales Last Year (Shown)* instead:

```dax
Sales Last Year (Shown) = COALESCE( [Sales Last Year], 0 )
```

That only adds a measure, so it takes the short route. Pointing the card at the new measure is a change to the report, so say that it is needed too.

## What counts as a yes

| Answer | Treat it as |
|---|---|
| "Yes", "go ahead", "do it", in reply to this message | Yes, for this change only |
| "Looks good, but call it something else" | Not yet. Send the new version |
| "Makes sense" or a question | Not yet. Answer, then ask again |
| "Do whatever you think best" | Not yet. Name the change and ask for yes or no |
| No reply | No |
