# Checked Figures

Power BI methods, tested on small sample reports you can open yourself.

Each write-up says what was tested, in which version, and what was not tested. All data is made up.

## Write-ups

| Write-up | What it covers | Sample |
|---|---|---|
| [Hover boxes on an HTML card, and PDF export](write-ups/hover-boxes-and-pdf-export.md) | Add a hover box to a card built from one DAX measure, and choose the edition of the visual that exports from the Power BI website | [Example Bookshop](samples/example-bookshop) |
| [Checking an AI assistant's changes to a Power BI model](write-ups/checking-ai-changes.md) | Find the figures that moved when they should not have, with a worked example and a prompt to reuse | [Example Bookshop Checks](samples/checking-changes) |
| [Five ways a Power BI test can mislead you](write-ups/five-ways-a-test-can-mislead-you.md) | Checks that pass when something is wrong, or raise a false alarm, and how to avoid each one | [Example Bookshop Checks](samples/checking-changes) |
| [Blank Deneb visual: what to check, in order](write-ups/blank-deneb-visual.md) | Find out why a Deneb chart is empty, what does not cause it, and why working charts can go missing from a PDF | [Blank Deneb](samples/blank-deneb) |
| [Built-in, HTML or Deneb: which to use, and why](write-ups/which-visual-to-use.md) | Choose between Power BI's own charts and two add-on visuals, with timings for more charts and more data, and what each one could draw | [Three ways](samples/three-ways), [Chart count](samples/chart-count), [Data size](samples/data-size), [Flexibility](samples/flexibility) |

## Skills

A skill is a folder of written instructions that an AI assistant reads before it does a job. These are written for any assistant, and tested only with Claude.

| Skill | What it does |
|---|---|
| [HTML cards](skills/html-cards) | Builds and checks a card made from one DAX measure, including the awkward cases such as blanks and missing targets |
| [Safe model changes](skills/safe-model-changes) | Changes a measure, column, table, relationship or query without other figures moving unnoticed |
| [DAX diagnosis](skills/dax-diagnosis) | Finds why a figure is wrong, and proves the cause before suggesting a fix |

To use one, copy its whole folder to where your assistant keeps its skills. Otherwise, give the assistant the folder and ask it to start with `SKILL.md`. Each skill tells the assistant to ask before it changes a model.

## Tools

| Tool | What it does |
|---|---|
| [Snapshot](tools/snapshot) | Records figures before and after a change and says what moved. One Python file with nothing to install beside Python. It never connects to a model |

## Using a sample

1. Download this repository (**Code**, then **Download ZIP**) and unzip it.
2. Open the `.pbip` file in Power BI Desktop.
3. If the visuals are blank, choose **Refresh now**.

The Example Bookshop sample uses the HTML Content visuals, and the Blank Deneb sample uses the Deneb visual. Three ways, Chart count, Data size and Flexibility use both. All are by Daniel Marsh-Patrick, and Power BI Desktop loads them from AppSource. They are not included here.

## Licence

- Code, samples, skills and tools: [MIT](LICENSE).
- Write-ups: [CC BY 4.0](LICENSE-write-ups.md).
- `CY25SU11.json` in the samples is Microsoft's standard report theme, which Power BI Desktop saves with a report. It is not ours and is not covered by these licences.

This is an independent project. It is not connected with or endorsed by Microsoft or the author of HTML Content and Deneb.
