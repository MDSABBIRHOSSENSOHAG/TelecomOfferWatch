"""Telecom Offer Watch: finds mobile offers in Bangladesh and verifies them."""
import asyncio
import json
import os
import sys
from datetime import date
from pathlib import Path

from agents import check_offers, find_offers
from report import join_checks, mark_changes, render_markdown, write_csv

HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
LAST_RUN = REPORTS / "last_run.json"


async def watch(operators: list[dict], today: date) -> tuple[list[dict], list[str], float]:
    rows, failed, total = [], [], 0.0
    for operator in operators:
        name, spent = operator["name"], 0.0
        try:
            print(f"{name}: searching...", flush=True)
            offers, cost = await find_offers(operator, today.isoformat())
            spent += cost
            checks = []
            if offers:
                print(f"{name}: found {len(offers)}, now opening each page to check...", flush=True)
                checks, cost = await check_offers(operator, offers)
                spent += cost
            joined = join_checks(name, offers, checks)
            passed = sum(row["status"] == "confirmed" for row in joined)
            print(f"{name}: {passed} of {len(joined)} confirmed. (${spent:.2f})\n", flush=True)
            rows += joined
        except Exception as error:
            # One failed operator must not lose the others.
            print(f"{name}: failed. {error}\n", flush=True)
            failed.append(name)
        total += spent
    return rows, failed, total


def main() -> int:
    today = date.today()
    operators = json.loads((HERE / "operators.json").read_text(encoding="utf-8"))
    previous = json.loads(LAST_RUN.read_text(encoding="utf-8")) if LAST_RUN.exists() else []

    rows, failed, total = asyncio.run(watch(operators, today))
    print(f"Estimated cost at API prices: ${total:.2f}")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("(Not a bill: this run counts toward your Claude plan's limits.)")
    if not rows:
        print("No offers found, so no report was written.")
        return 1

    rows = mark_changes(rows, previous)
    REPORTS.mkdir(exist_ok=True)
    report = REPORTS / f"{today.isoformat()}.md"
    report.write_text(render_markdown(rows, failed, today), encoding="utf-8")
    write_csv(rows, report.with_suffix(".csv"))

    # Keep the old rows of an operator that failed, so the next run can compare.
    kept = [row for row in previous if row["operator"] in failed]
    LAST_RUN.write_text(json.dumps(rows + kept, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Report: reports/{report.name}\nExcel file: reports/{report.stem}.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
