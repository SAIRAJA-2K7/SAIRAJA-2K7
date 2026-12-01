#!/usr/bin/env python3
"""Scrape daily contribution counts from GitHub's public contributions fragment
(no token needed) and write data/contributions.json with derived stats."""
import datetime, json, os, re, sys
import requests
from bs4 import BeautifulSoup

USER = os.environ.get("GH_PROFILE_USER", "SAIRAJA-2K7")
URL = f"https://github.com/users/{USER}/contributions"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "contributions.json")


def fetch_days():
    r = requests.get(URL, headers={"User-Agent": "profile-readme-bot/1.0"}, timeout=30)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    cells = soup.select("td.ContributionCalendar-day")
    if not cells:
        sys.exit("no calendar cells found, GitHub markup may have changed")
    days = []
    for td in cells:
        date = td.get("data-date")
        if not date:
            continue
        tip = soup.find("tool-tip", attrs={"for": td.get("id")}) if td.get("id") else None
        text = tip.get_text(strip=True) if tip else ""
        m = re.match(r"(\d+)", text)
        count = 0 if re.search(r"no contributions", text, re.I) or not m else int(m.group(1))
        days.append({"date": date, "count": count, "level": int(td.get("data-level") or 0)})
    days.sort(key=lambda d: d["date"])
    return days


def streaks(days):
    cur = 0
    i = len(days) - 1
    if days[i]["count"] == 0:  # today may not be over yet
        i -= 1
    while i >= 0 and days[i]["count"] > 0:
        cur += 1
        i -= 1
    best = run = 0
    for d in days:
        run = run + 1 if d["count"] > 0 else 0
        best = max(best, run)
    return cur, best


def main():
    days = fetch_days()
    cur, best = streaks(days)
    busiest = max(days, key=lambda d: d["count"])
    months = {}
    for d in days:
        months[d["date"][:7]] = months.get(d["date"][:7], 0) + d["count"]
    out = {
        "user": USER,
        "generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total": sum(d["count"] for d in days),
        "active_days": sum(1 for d in days if d["count"] > 0),
        "current_streak": cur,
        "longest_streak": best,
        "busiest": busiest,
        "months": months,
        "days": days,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, "w"), indent=1)
    print(f"{USER}: {out['total']} contributions, streak {cur}/{best}, busiest {busiest}")


if __name__ == "__main__":
    main()
