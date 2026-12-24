# Telecom Offer Watch

Finds current mobile offers in Bangladesh, then checks each one against its own web page before putting it in a report.

## Why I made it

I work in telecom sales, where offers change all the time. A normal AI search gives a neat list, but some of the details can be wrong.

I saw this while learning to build agents. My first search agent gave me real links, but some of its summaries did not match the pages. So this project has a second agent whose only job is to doubt the first one.

## How it works

1. **Finder agent** searches the web for offers from one operator. It can only search.
2. **Checker agent** opens each page and compares the price, benefit and validity. It can only open pages.
3. **Plain Python** joins the results, compares them with the last run, and writes the report. No AI is used in this step.

Each offer ends up in one of these groups:

| Result | Meaning |
|---|---|
| Confirmed | The page shows the same price, benefit and validity |
| Confirmed on an old page | It matches, but the page is over 180 days old |
| Page is different | The offer is there, but a detail does not match |
| Not found on page | The page opens but does not show the offer |
| Could not read the page | The page did not open, or was empty for the checker. The offer may still be real |
| Not checked | The checker skipped it, so it does not pass |

## Run it

You need Python 3.10 or later and a Claude account.

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your_key
python offer_watch.py
```

Each run writes two files in `reports`: a report to read (`.md`) and a table for Excel (`.csv`). To follow other operators, edit `operators.json`.

Run the tests with `python -m unittest discover -s tests`. They need no internet and no Claude account.

## Limits

* It finds some offers, not every offer. App only and customer specific offers are not on public pages.
* The checker is also an AI, so it can make mistakes. Open the page before you use a price for real work.
* Some operator websites cannot be read by the checker. In my first real run this happened with Banglalink and Teletalk, so for those two the finder looks for news reports instead. The `note` in `operators.json` controls this.
* Offers are matched between runs by name. If a page renames an offer, it shows as new.
* It uses public web pages only. It is a personal learning project and is not connected to any operator.

## Credits

Designed and written with the help of Claude. I learned the basics of agents from Kesha Williams' LinkedIn Learning course, "Claude Agents: Build a Multi-Agent Research System in 7 Days". No course files are included here.
