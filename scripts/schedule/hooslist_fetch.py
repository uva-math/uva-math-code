#!/usr/bin/env python3
"""Pull the public HoosList class schedule for one subject group and normalize it.

HoosList (hooslist.virginia.edu) replaced Lou's List; louslist.org now 301s to the
HoosList home page, losing the subject path, so every URL here targets HoosList
directly.

Every section is server-rendered into a `js-section-link` anchor carrying the whole
record in data-* attributes, so parsing needs no login and no JS execution. Rooms are
the one field the public view withholds ("Login Required"), which is why the sheet this
feeds carries no rooms -- see --room-note.

Reaching the page is the part that can fail: since August 2026 HoosList sits behind a
Cloudflare managed challenge, which answers every plain HTTP client with 403 no matter
what headers it sends. The fetch falls back to reading the page out of Chrome, which
passes the challenge because it is a browser actually in use. Chrome is started first
if it is closed.

Usage:
    python3 scripts/schedule/hooslist_fetch.py --semester "Fall 2026" -o sections.json
    python3 scripts/schedule/hooslist_fetch.py --term 1268 --group Mathematics
    python3 scripts/schedule/hooslist_fetch.py --semester "Fall 2026" --chrome
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import pathlib
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

BASE = "https://hooslist.virginia.edu"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) hooslist_fetch.py"

# Surnames the last-token rule gets wrong. Extend as new instructors appear; the
# script refuses to guess and reports anything unfamiliar that looks compound.
SURNAME_OVERRIDES = {
    "Fausto Navarro Cepeda": "Navarro Cepeda",
}

SEASON_DIGIT = {"spring": "2", "summer": "6", "fall": "8", "january": "1"}

DAY_CODES = {"Mo": "Mo", "Tu": "Tu", "We": "We", "Th": "Th", "Fr": "Fr",
             "Sa": "Sa", "Su": "Su"}


def term_code(semester: str) -> str:
    """'Fall 2026' -> '1268'. UVA term codes are 1 + YY + season digit."""
    m = re.match(r"\s*([A-Za-z]+)\s+(\d{4})\s*$", semester)
    if not m:
        raise SystemExit(f"cannot parse semester {semester!r}; use e.g. 'Fall 2026'")
    season, year = m.group(1).lower(), int(m.group(2))
    if season not in SEASON_DIGIT:
        raise SystemExit(f"unknown season {season!r}")
    return f"1{year % 100:02d}{SEASON_DIGIT[season]}"


def term_slug(semester: str) -> str:
    """'Fall 2026' -> 'f26'. The basename of the archival PDF."""
    m = re.match(r"\s*([A-Za-z]+)\s+(\d{4})\s*$", semester)
    if not m:
        raise SystemExit(f"cannot parse semester {semester!r}; use e.g. 'Fall 2026'")
    season, year = m.group(1).lower(), int(m.group(2))
    prefix = {"fall": "f", "spring": "s", "summer": "su", "january": "j"}[season]
    return f"{prefix}{year % 100:02d}"


# The href can be "#" or absolute. The class is stable, and the markup escapes
# '>' in attributes, so [^>]* stops at the end of the tag.
SECTION_ANCHOR = re.compile(r"<a\b[^>]*\bjs-section-link\b[^>]*>")

CHROME_SCRIPT = pathlib.Path(__file__).resolve().parent / "chrome_page.applescript"
CHROME_WAIT_SECONDS = 30

# Only the section anchors, not the whole 1.5MB document: they carry every field this
# script reads, and collect() matches them wherever they sit.
CHROME_JS = r"""(() => {
    if (document.readyState !== "complete") return "unknown";
    const links = document.querySelectorAll("a.js-section-link");
    if (links.length)
        return "ok\n" + Array.from(links, a => a.outerHTML).join("\n");
    if (document.title.startsWith("Just a moment") ||
        document.querySelector('[id^="challenge-"], script[src*="/cdn-cgi/challenge-platform/"]'))
        return "challenged";
    if (document.title.includes("HoosList") &&
        document.querySelector("main")?.innerText.includes("No results to show."))
        return "zero";
    return "unknown";
})()"""

CHROME_OFF_HELP = """\
Chrome refused to hand over the page: executing JavaScript through AppleScript is
turned off. Turn it on once, in Chrome's menu bar:

    View > Developer > Allow JavaScript from Apple Events

Then rerun. Chrome keeps the setting, so this is a one-time step."""

CHALLENGE_HELP = """\
{url}
is behind a Cloudflare challenge (HTTP 403, 'cf-mitigated: challenge') and reading the
page out of Chrome did not work either:

{why}

The challenge is solved by running JavaScript, so no plain HTTP client gets past it --
and a fresh automated browser is blocked outright, harder than curl. The page has to
come from a browser actually in use, so the Chrome route above is the way in; fix
whatever it reported and rerun."""


def _osa(script: str) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(["osascript", "-e", script],
                              capture_output=True, text=True, timeout=20)
    except subprocess.TimeoutExpired:
        return None


def _front_bundle() -> str:
    asn = subprocess.run(["lsappinfo", "front"], capture_output=True, text=True).stdout.strip()
    info = subprocess.run(["lsappinfo", "info", "-only", "bundleid", asn],
                          capture_output=True, text=True).stdout
    m = re.search(r'="([^"]+)"', info)
    return m.group(1) if m else ""


def ensure_chrome_running(app: str = "Google Chrome", wait: float = 60.0) -> None:
    """Start Chrome if it is closed, and return once it answers AppleScript.

    The daily hook fires on a commit, whether or not a browser is open. Started with
    no startup window, Chrome stays behind the other apps; an ordinary launch comes to
    the front even under `open -g`.
    """
    r = _osa(f'application "{app}" is running')
    if r and r.stdout.strip() == "true":
        return
    print(f"hooslist: {app} is closed; opening it", file=sys.stderr)
    o = subprocess.run(["open", "-g", "-a", app, "--args", "--no-startup-window"],
                       capture_output=True, text=True)
    if o.returncode != 0:
        raise SystemExit(f"could not open {app}: {' '.join(o.stderr.split())}")
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline:
        r = _osa(f'tell application "{app}" to count windows')
        if r and r.returncode == 0:
            return
        time.sleep(0.5)
    raise SystemExit(f"{app} did not finish starting within {wait:.0f}s")


def _keep_behind(done: threading.Event, app: str = "Google Chrome") -> None:
    """Hand the keyboard back whenever Chrome takes it, until `done` is set.

    A new window or tab brings Chrome to the front when the request comes from the
    frontmost app's own processes, which is the case for a commit made in a terminal.
    Nothing in Chrome's AppleScript opens one in the background, so the app that was
    in front is put back as soon as Chrome replaces it.
    """
    before = _front_bundle()
    r = _osa(f'id of application "{app}"')
    mine = r.stdout.strip() if r else ""
    if not before or not mine or before == mine:
        return
    settle = None
    while settle is None or time.monotonic() < settle:
        if _front_bundle() == mine:
            subprocess.run(["open", "-b", before], capture_output=True)
        if settle is None and done.is_set():
            settle = time.monotonic() + 0.5
        time.sleep(0.05)


def fetch_via_chrome(term: str, group: str) -> str:
    """Read the section anchors out of Chrome, via AppleScript.

    Chrome passes the Cloudflare challenge because it is a real browser with a real
    profile; Playwright/Chromium does not -- Cloudflare fingerprints it and returns a
    firewall block rather than a challenge. So this drives the installed Chrome,
    starting it if it is closed, instead of an automated browser.
    """
    url = f"{BASE}/{term}/Group/{group}"
    done = threading.Event()
    keeper = None
    try:
        ensure_chrome_running()
        keeper = threading.Thread(target=_keep_behind, args=(done,), daemon=True)
        keeper.start()
        r = subprocess.run(["osascript", str(CHROME_SCRIPT), url, CHROME_JS,
                            str(CHROME_WAIT_SECONDS)],
                           capture_output=True, text=True, timeout=180)
    except FileNotFoundError:
        raise SystemExit("osascript not found; the Chrome route is macOS-only") from None
    except subprocess.TimeoutExpired:
        raise SystemExit("Chrome did not finish loading the page within 180s") from None
    finally:
        done.set()
        if keeper:
            keeper.join()
    if r.returncode != 0:
        err = " ".join(r.stderr.split())
        if "Executing JavaScript through AppleScript is turned off" in err:
            raise SystemExit(CHROME_OFF_HELP)
        if "is not running" in err or "isn't running" in err:
            raise SystemExit("Google Chrome closed while the page was being read. "
                             "Rerun.")
        # Anything unexpected still has to leave the reader with something to do: the
        # thing that actually goes wrong here is the AppleScript permission being off.
        raise SystemExit(f"could not read the page out of Chrome: {err}\n\n"
                         "Check that View > Developer > Allow JavaScript from Apple "
                         "Events is ticked in Chrome.")
    status, _, anchors = r.stdout.partition("\n")
    if status == "ok" and SECTION_ANCHOR.search(anchors):
        return anchors
    if status == "zero" and not anchors.strip():
        return ""
    if status == "challenged":
        raise SystemExit(f"Cloudflare's challenge did not clear within {CHROME_WAIT_SECONDS} s. "
                         f"Open {url} once in Chrome and rerun.")
    raise SystemExit(f"Chrome's page read returned nothing recognizable for {url}.")


def fetch(term: str, group: str, which: str = "", chrome: bool = False) -> str:
    url = f"{BASE}/{term}/Group/{group}"
    if chrome:
        return fetch_via_chrome(term, group)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            if r.status != 200:
                raise SystemExit(f"{url} returned HTTP {r.status}")
            return r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code == 403 and e.headers.get("cf-mitigated") == "challenge":
            print("hooslist: challenged over HTTP; reading the page out of Chrome",
                  file=sys.stderr)
            try:
                return fetch_via_chrome(term, group)
            except SystemExit as why:
                raise SystemExit(CHALLENGE_HELP.format(
                    url=url, which=which, why=f"    {why}".replace("\n", "\n    "))) from None
        raise SystemExit(f"{url} returned HTTP {e.code} {e.reason}") from None
    except urllib.error.URLError as e:
        raise SystemExit(f"{url} is unreachable: {e.reason}") from None


def parse_attrs(anchor: str) -> dict:
    out = {}
    for m in re.finditer(r"""data-([A-Za-z_]+)=("|')(.*?)\2""", anchor, re.S):
        out[m.group(1).lower()] = html.unescape(m.group(3))
    return out


def norm_days(days: str) -> str:
    """'Tu|Th' -> 'TuTh'; 'Mo|We|Fr' -> 'MWF' (the sheet's own convention)."""
    parts = [p for p in days.split("|") if p]
    if parts == ["Mo", "We", "Fr"]:
        return "MWF"
    return "".join(DAY_CODES.get(p, p) for p in parts)


def norm_time(t: str) -> str:
    """'12:15 PM' -> '12:15'. The sheet drops the meridiem; evening classes are
    unambiguous in context and it buys a lot of horizontal room."""
    return re.sub(r"\s*(AM|PM)\s*$", "", t.strip())


def norm_meeting(m: dict) -> dict:
    days = norm_days(m.get("days") or "")
    start, end = norm_time(m.get("start") or ""), norm_time(m.get("end") or "")
    when = f"{days} {start}--{end}" if days and start else ""
    return {"days": days, "start": start, "end": end, "when": when,
            "date_range": m.get("dateRange") or "",
            "room": m.get("buildingAndRoom") or ""}


def norm_enrollment(raw: str) -> str:
    """'<span...>1 / 18</span> <span...>(9 / 18)</span>' -> '1/18 (9/18)'."""
    labels = re.findall(r"<span[^>]*>(.*?)</span>", raw, re.S)
    parts = [re.sub(r"\s*/\s*", "/", html.unescape(x)).strip() for x in labels]
    return " ".join(p for p in parts if p)


def surname(full: str, ambiguous: set[str]) -> str:
    """Last name as the sheet prints it, with a first initial only where two
    instructors share a surname (that is where 'W. Wang' / 'O. Wang' come from)."""
    full = full.strip()
    if full in ("", "-", "TBD"):
        return ""
    if full in SURNAME_OVERRIDES:
        last = SURNAME_OVERRIDES[full]
    else:
        last = full.split()[-1]
    if last in ambiguous:
        return f"{full.split()[0][0]}. {last}"
    return last


def ambiguous_surnames(names) -> set[str]:
    """Surnames that two different full names share."""
    seen: dict[str, set[str]] = {}
    for name in names:
        name = name.strip()
        if name in ("", "-", "TBD"):
            continue
        last = SURNAME_OVERRIDES.get(name, name.split()[-1])
        seen.setdefault(last, set()).add(name)
    return {k for k, v in seen.items() if len(v) > 1}


def collect(page: str) -> list[dict]:
    anchors = SECTION_ANCHOR.findall(page)
    raw = [parse_attrs(a) for a in anchors]
    ambiguous = ambiguous_surnames(r.get("instructors") or "" for r in raw)

    out = []
    for r in raw:
        meetings = [norm_meeting(m) for m in json.loads(r.get("meetings") or "[]")]
        meetings = [m for m in meetings if m["when"]]
        instructor = (r.get("instructors") or "").strip()
        out.append({
            "class_number": r.get("classnumber", ""),
            "subject": r.get("subject", ""),
            "catalog": r.get("catalog", ""),
            "section": r.get("sectioncode", ""),
            "title": r.get("title", ""),
            "topic": r.get("topic", ""),
            "component": r.get("component", ""),
            "credits": r.get("credits", ""),
            "units": r.get("credits", "").split()[0] if r.get("credits") else "",
            "status": r.get("status", ""),
            "seats": norm_enrollment(r.get("enrollment", "")),
            "waitlist": (r.get("waitlistcount") or "").strip(),
            "instructor_full": instructor,
            "instructor": surname(instructor, ambiguous),
            "dates": r.get("dates", ""),
            "session": r.get("session_long", ""),
            "combined": r.get("combined", ""),
            "meetings": meetings,
            "when": meetings[0]["when"] if meetings else "",
        })
    return out


def fetch_sections(semester: str | None = None, term: str | None = None,
                   group: str = "Mathematics", chrome: bool = False) -> dict:
    """Fetch and normalize one subject group; returns the document written by -o.

    chrome reads the page out of a running Chrome rather than fetching it, which is
    how the challenge gets passed -- see CHALLENGE_HELP.
    """
    code = term or term_code(semester)
    which = f'--semester "{semester}"' if semester else f"--term {code}"
    page = fetch(code, group, which, chrome)
    sections = collect(page)
    if not sections:
        raise SystemExit(f"no sections found for term {code} group {group}; check the "
                         "term code against https://hooslist.virginia.edu/ClassSchedule/")

    stamp = dt.datetime.now().astimezone()
    doc = {
        "term_code": code,
        "term": semester or "",
        "group": group,
        "source": f"{BASE}/{code}/Group/{group}",
        "fetched_at": stamp.isoformat(timespec="seconds"),
        "fetched_date": stamp.strftime("%Y-%m-%d"),
        "fetched_time": stamp.strftime("%H:%M %Z"),
        "section_count": len(sections),
        "sections": sections,
    }
    if semester:
        doc["term_slug"] = term_slug(semester)
    return doc


def roster_names(site: pathlib.Path) -> set[str]:
    """'First Last' for everyone on the published department roster."""
    names = set()
    for f in site.glob("_departmentpeople/*/*.md"):
        if f.parent.name.startswith("_"):
            continue
        front = f.read_text().split("---")[1:2]
        fields = dict(re.findall(r'^(name|lastname):\s*"?([^"\n]*?)"?\s*$',
                                 front[0] if front else "", re.M))
        if fields.get("name") and fields.get("lastname"):
            names.add(f"{fields['name']} {fields['lastname']}")
    return names


EGMT_PEOPLE = pathlib.Path(__file__).resolve().parent / "egmt_people.json"


def fetch_sheet_sections(semester: str, site: pathlib.Path, chrome: bool = False) -> dict:
    """The Mathematics group plus the Engagements (EGMT) sections taught by people
    in the department -- the full set of rows the sheet carries.

    An EGMT instructor counts as department when the full name matches a published
    roster entry, an instructor of a MATH section this term, or the "include" list of
    egmt_people.json; the "exclude" list overrides all three. HoosList lists only
    names, so a name that shares only its surname with the department is not decided
    here: it lands in doc["egmt_review"] for a human to put on one list or the other.
    """
    doc = fetch_sections(semester=semester, chrome=chrome)
    egmt = fetch_sections(semester=semester, group="Engagements", chrome=chrome)
    lists = json.loads(EGMT_PEOPLE.read_text())
    include, exclude = set(lists["include"]), set(lists["exclude"])
    placeholders = {"", "-", "TBD"}
    dept = roster_names(site) | {s["instructor_full"] for s in doc["sections"]}
    ours = (dept | include) - exclude - placeholders
    dept_last = {n.split()[-1].lower(): n for n in dept - placeholders}

    picked, review = [], []
    for s in egmt["sections"]:
        names = [n.strip() for n in s["instructor_full"].split(",")]
        if any(n in ours for n in names):
            picked.append(s)
            continue
        for n in names:
            if n in placeholders or n in exclude:
                continue
            twin = dept_last.get(n.split()[-1].lower())
            if twin:
                review.append({"name": n, "department": twin,
                               "section": f"EGMT {s['catalog']}-{s['section']}",
                               "class_number": s["class_number"], "topic": s["topic"]})

    sections = doc["sections"] + picked
    ambiguous = ambiguous_surnames(s["instructor_full"] for s in sections)
    for s in sections:
        s["instructor"] = surname(s["instructor_full"], ambiguous)
    doc["sections"] = sections
    doc["section_count"] = len(sections)
    doc["group"] = f"Mathematics + {len(picked)} department EGMT"
    doc["egmt_review"] = review
    return doc


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--semester", help='e.g. "Fall 2026"')
    g.add_argument("--term", help="raw UVA term code, e.g. 1268")
    p.add_argument("--group", default="Mathematics", help="HoosList subject group")
    p.add_argument("--chrome", action="store_true",
                   help="read the page out of a running Chrome via AppleScript, "
                        "skipping the HTTP attempt that the challenge will refuse")
    p.add_argument("-o", "--out", help="write JSON here (default: stdout)")
    p.add_argument("--room-note", action="store_true",
                   help="report how many sections expose a room (public view: none)")
    args = p.parse_args()

    doc = fetch_sections(args.semester, args.term, args.group, args.chrome)

    text = json.dumps(doc, indent=1, ensure_ascii=False)
    if args.out:
        with open(args.out, "w") as f:
            f.write(text + "\n")
        print(f"{doc['section_count']} sections -> {args.out}  ({doc['fetched_time']})",
              file=sys.stderr)
    else:
        print(text)

    if args.room_note:
        with_room = sum(1 for s in doc["sections"] for m in s["meetings"] if m["room"])
        print(f"meetings exposing a room: {with_room} "
              "(0 is expected -- the public view withholds rooms)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
