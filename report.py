"""Plain Python with no AI: joins the results, compares runs, writes files."""
import csv
import re
from datetime import date
from pathlib import Path

OLD_AFTER_DAYS = 180

STATUS_TEXT = {
    "confirmed": "Confirmed",
    "different": "Page is different",
    "not_found": "Not found on page",
    "unreadable": "Could not read the page",
    "not_checked": "Not checked",
}
COLUMNS = [
    "operator", "name", "price_tk", "benefit", "validity",
    "status", "change", "page_date", "page_says", "url",
]


def page_age(page_date: str, today: date) -> int | None:
    """Age of a page in days, or None if its date is missing or not usable."""
    try:
        age = (today - date.fromisoformat(page_date)).days
    except (TypeError, ValueError):
        return None
    return age if age >= 0 else None


def join_checks(operator: str, offers: list[dict], checks: list[dict]) -> list[dict]:
    """Attach the checker's answer to each offer.

    An offer the checker skipped becomes "not_checked". It never passes."""
    by_id = {check["id"]: check for check in checks}
    rows = []
    for number, offer in enumerate(offers):
        check = by_id.get(number, {})
        rows.append({
            "operator": operator,
            **{key: offer[key] for key in ("name", "price_tk", "benefit", "validity", "url")},
            "status": check.get("status", "not_checked"),
            "page_says": check.get("page_says", ""),
            "page_date": check.get("page_date", ""),
        })
    return rows


def offer_key(row: dict) -> tuple[str, str]:
    """Same operator and same name, ignoring capitals, spaces and symbols."""
    return row["operator"], re.sub(r"[\W_]+", "", row["name"].casefold())


def mark_changes(rows: list[dict], previous: list[dict]) -> list[dict]:
    """Say what changed since the last run."""
    before = {offer_key(row): row for row in previous}
    marked = []
    for row in rows:
        old = before.get(offer_key(row))
        if not previous:
            change = "First run"
        elif old is None:
            change = "New"
        elif old["price_tk"] != row["price_tk"]:
            change = f"Price was Tk {old['price_tk']:g}"
        else:
            change = "Same"
        marked.append({**row, "change": change})
    return marked


def _cell(value) -> str:
    return " ".join(str(value).split()).replace("|", "\\|")


def render_markdown(rows: list[dict], failed: list[str], today: date) -> str:
    confirmed = [r for r in rows if r["status"] == "confirmed"]
    current = [r for r in confirmed if (page_age(r["page_date"], today) or 0) <= OLD_AFTER_DAYS]
    old = [r for r in confirmed if r not in current]
    doubtful = [r for r in rows if r["status"] != "confirmed"]

    lines = [
        f"# Mobile offers in Bangladesh: {today:%d %B %Y}", "",
        f"{len(rows)} offers found. {len(current)} confirmed on their page, "
        f"{len(old)} confirmed on an old page, {len(doubtful)} not confirmed.",
    ]
    for name in failed:
        lines += ["", f"**{name} is missing from this report because its run failed.**"]

    for title, group in (("Confirmed", current), (f"Confirmed, but the page is over {OLD_AFTER_DAYS} days old", old)):
        if group:
            lines += ["", f"## {title}", "",
                      "| Operator | Offer | Price (Tk) | Customer gets | Validity | Change | Page date |",
                      "|---|---|---|---|---|---|---|"]
            for r in group:
                lines.append(
                    f"| {_cell(r['operator'])} | [{_cell(r['name'])}]({r['url']}) | {r['price_tk']:g} "
                    f"| {_cell(r['benefit'])} | {_cell(r['validity'])} | {_cell(r['change'])} "
                    f"| {_cell(r['page_date']) or 'No date'} |"
                )
    if doubtful:
        lines += ["", "## Not confirmed: check these yourself", "",
                  "| Operator | Offer | Price claimed (Tk) | Result | What the page says |",
                  "|---|---|---|---|---|"]
        for r in doubtful:
            lines.append(
                f"| {_cell(r['operator'])} | [{_cell(r['name'])}]({r['url']}) | {r['price_tk']:g} "
                f"| {STATUS_TEXT[r['status']]} | {_cell(r['page_says'])} |"
            )
    return "\n".join(lines) + "\n"


def write_csv(rows: list[dict], path: Path) -> None:
    # utf-8-sig lets Excel show Bangla and the Taka sign correctly.
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
