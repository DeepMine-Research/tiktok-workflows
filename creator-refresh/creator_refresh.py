#!/usr/bin/env python3
"""TikTok creator refresh: Search export -> profile input -> compare two profile exports.

Offline, standard library only (Python 3.10+). It never calls TikTok or Apify.

  pick     Read a full TikTok Search API export, filter rows, deduplicate by the
           string author ID, rank creators and write a ready-to-paste TikTok
           Scraper input (up to 5 profiles, 10 unpinned videos each) plus a
           watchlist that maps each handle to its stable creator ID. Nothing is
           written when no creator qualifies.
  compare  Read two TikTok Scraper exports of the same profiles (oldest first)
           and report new videos, engagement changes and honest no-change, by
           stable video and creator IDs.

Run `python3 creator_refresh.py pick -h` or `compare -h` for options.
"""

import argparse
import datetime as dt
import json
import re
import sys

KIT = "tiktok-creator-refresh"
VERSION = 1
MAX_CREATORS = 5
DEFAULT_VIDEOS = 10
METRICS = ("plays", "likes", "comments", "shares", "saves")

HANDLE_RE = re.compile(r"^[A-Za-z0-9_.]{1,64}$")
DIGITS_RE = re.compile(r"^[0-9]{1,24}$")
VIDEO_ID_RE = re.compile(r"^[0-9]{10,20}$")
PAGE_RE = re.compile(
    r"^https://(?:www\.)?tiktok\.com/@([A-Za-z0-9_.]{1,64})/(?:video|photo)/([0-9]{10,20})/?(?:[?#].*)?$",
    re.IGNORECASE,
)


class KitError(Exception):
    """A problem with the user's files or options; printed without a traceback."""


# ---------------------------------------------------------------- loading

def load_rows(path):
    """Load an Apify dataset export: a JSON array, {"items": [...]} or JSON Lines."""
    try:
        with open(path, encoding="utf-8-sig") as fh:
            text = fh.read()
    except OSError as exc:
        raise KitError("Cannot read %s: %s" % (path, exc.strerror or exc))
    stripped = text.strip()
    if not stripped:
        raise KitError("%s is empty. Export the dataset as JSON." % path)
    try:
        data = json.loads(stripped)
    except ValueError:
        data = None
        rows = []
        for n, line in enumerate(stripped.splitlines(), 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except ValueError:
                raise KitError(
                    "%s is not JSON or JSON Lines (line %d). Export the dataset as JSON, not CSV or Excel." % (path, n)
                )
        return rows
    if isinstance(data, dict) and isinstance(data.get("items"), list):
        return data["items"]
    if isinstance(data, list):
        return data
    raise KitError("%s must hold a list of dataset rows." % path)


def load_json(path):
    try:
        with open(path, encoding="utf-8-sig") as fh:
            return json.load(fh)
    except OSError as exc:
        raise KitError("Cannot read %s: %s" % (path, exc.strerror or exc))
    except ValueError as exc:
        raise KitError("%s is not valid JSON: %s" % (path, exc))


def write_json(path, obj):
    text = json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=False) + "\n"
    if path == "-":
        sys.stdout.write(text)
        return
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def write_text(path, text):
    if path == "-":
        sys.stdout.write(text)
        return
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


# ---------------------------------------------------------------- helpers

def parse_time(value):
    """Parse an ISO 8601 timestamp to an aware UTC datetime, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    s = value.strip()
    if s.endswith("Z") or s.endswith("z"):
        s = s[:-1] + "+00:00"
    try:
        t = dt.datetime.fromisoformat(s)
    except ValueError:
        # Python < 3.11 rejects fractional seconds other than 3 or 6 digits.
        m = re.match(r"^(.*?\d{2}:\d{2}:\d{2})\.(\d+)(.*)$", s)
        if not m:
            return None
        try:
            t = dt.datetime.fromisoformat(m.group(1) + "." + (m.group(2) + "000000")[:6] + m.group(3))
        except ValueError:
            return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    return t.astimezone(dt.timezone.utc)


def parse_day(value, name):
    try:
        return dt.datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)
    except (TypeError, ValueError):
        raise KitError("%s must be a date like 2026-12-01, got %r." % (name, value))


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ") if t else None


def num(value):
    """Return an int count, or None when the value is missing or not a whole number."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return None


def id_key(value):
    """Sort numeric ID strings numerically without converting them to numbers."""
    return (len(value), value)


def check_id(value, pattern):
    """Classify an ID field: 'ok', 'missing', 'not_string' or 'malformed'."""
    if value is None or value == "":
        return "missing"
    if not isinstance(value, str):
        return "not_string"
    return "ok" if pattern.match(value) else "malformed"


def bump(counter, key, n=1):
    counter[key] = counter.get(key, 0) + n


# Columns a full export always carries. Apify Console table views (Overview and
# the like) leave some of them out, and the kit cannot work without them.
SEARCH_COLUMNS = ("id", "url", "authorId", "author", "createdAt")
SCRAPER_COLUMNS = ("videoId", "url", "creatorId", "creator", "postedAt", "scrapedAt", "isPinned", "sourceType") + METRICS
FULL_EXPORT_HELP = ("In Apify Console, export the dataset as JSON with All fields, not the Overview or another "
                    "table view. Nothing was written.")


def require_columns(rows, label, required, step):
    """Stop on an empty, projected or wrong-Actor export before anything is written."""
    if not rows:
        raise KitError("%s has no rows. Nothing was written." % label)
    seen = set()
    for row in rows:
        if isinstance(row, dict):
            seen.update(row)
    if not seen:
        raise KitError("%s holds no dataset rows. Nothing was written." % label)
    missing = [k for k in required if k not in seen]
    if not missing:
        return
    hint = ""
    if step == "pick" and {"videoId", "creatorId"} & seen:
        hint = " It looks like a TikTok Scraper export. pick needs the TikTok Search API export."
    elif step == "compare" and {"authorId", "author"} & seen and "videoId" not in seen:
        hint = " It looks like a TikTok Search API export. compare needs two TikTok Scraper exports."
    raise KitError("%s has no %s column, so it is not a full export.%s %s" % (
        label, ", ".join(missing), hint, FULL_EXPORT_HELP))


def scraper_input(handles, videos):
    """TikTok Scraper input. startUrls is cleared because the Console form prefills example links."""
    return {
        "profiles": list(handles),
        "startUrls": [],
        "resultsPerInput": videos,
        "profileSections": ["videos"],
        "profileSorting": "latest",
        "excludePinnedPosts": True,
    }


# ---------------------------------------------------------------- pick

def validate_search_row(row):
    """Return (reason, parsed) for one Search API row. reason is None when valid."""
    if not isinstance(row, dict):
        return "not_a_row", None
    vid = row.get("id")
    status = check_id(vid, VIDEO_ID_RE)
    if status != "ok":
        return "video_id_" + status, None
    m = PAGE_RE.match(row.get("url") or "") if isinstance(row.get("url"), str) else None
    if not m:
        return "url_not_a_video_page", None
    if m.group(2) != vid:
        return "url_video_id_mismatch", None
    status = check_id(row.get("authorId"), DIGITS_RE)
    if status != "ok":
        return "author_id_" + status, None
    handle = row.get("author")
    if not isinstance(handle, str) or not HANDLE_RE.match(handle):
        return "handle_missing_or_malformed", None
    if handle.lower() != m.group(1).lower():
        return "handle_url_mismatch", None
    return None, {
        "videoId": vid,
        "authorId": row["authorId"],
        "handle": handle.lower(),
        "createdAt": parse_time(row.get("createdAt")),
        "followers": num(row.get("followers")),
        "plays": num(row.get("plays")),
        "comments": num(row.get("comments")),
        "keyword": row.get("keyword") if isinstance(row.get("keyword"), str) else None,
    }


def row_filter_reason(p, opts):
    """Apply the window and criteria to one valid row. None means it qualifies."""
    if opts["after"] or opts["before"]:
        if p["createdAt"] is None:
            return "date_missing"
        if opts["after"] and p["createdAt"] < opts["after"]:
            return "out_of_window"
        if opts["before"] and p["createdAt"] >= opts["before"]:
            return "out_of_window"
    for field, lo, hi in (
        ("followers", opts["min_followers"], opts["max_followers"]),
        ("comments", opts["min_comments"], None),
        ("plays", opts["min_plays"], None),
    ):
        if lo is None and hi is None:
            continue
        v = p[field]
        if v is None:
            return field + "_unavailable"
        if (lo is not None and v < lo) or (hi is not None and v > hi):
            return "below_criteria" if (lo is not None and v < lo) else "above_criteria"
    return None


def pick(rows, max_creators=MAX_CREATORS, videos=DEFAULT_VIDEOS, posted_after=None, posted_before=None,
         min_followers=None, max_followers=None, min_comments=None, min_plays=None, source=None):
    if not 1 <= max_creators <= MAX_CREATORS:
        raise KitError("--max-creators must be between 1 and %d." % MAX_CREATORS)
    if not 1 <= videos <= 100:
        raise KitError("--videos-per-creator must be between 1 and 100.")
    opts = {
        "after": parse_day(posted_after, "--posted-after") if posted_after else None,
        "before": (parse_day(posted_before, "--posted-before") + dt.timedelta(days=1)) if posted_before else None,
        "min_followers": min_followers, "max_followers": max_followers,
        "min_comments": min_comments, "min_plays": min_plays,
    }
    required = SEARCH_COLUMNS + tuple(
        f for f, v in (("followers", min_followers if min_followers is not None else max_followers),
                       ("comments", min_comments), ("plays", min_plays)) if v is not None)
    require_columns(rows, source or "The search export", required, "pick")
    excluded = {}
    valid = []
    for row in rows:
        reason, p = validate_search_row(row)
        if reason:
            bump(excluded, reason)
        else:
            valid.append(p)

    # One video ID must belong to one author. Otherwise drop every copy.
    video_authors = {}
    for p in valid:
        video_authors.setdefault(p["videoId"], set()).add(p["authorId"])
    conflicted_videos = {v for v, a in video_authors.items() if len(a) > 1}
    if conflicted_videos:
        kept = []
        for p in valid:
            if p["videoId"] in conflicted_videos:
                bump(excluded, "video_author_conflict")
            else:
                kept.append(p)
        valid = kept

    # Identity map from every valid row, before any filter, so a rename hidden
    # behind an out-of-window row still blocks the creator.
    handles_by_author, authors_by_handle = {}, {}
    for p in valid:
        handles_by_author.setdefault(p["authorId"], set()).add(p["handle"])
        authors_by_handle.setdefault(p["handle"], set()).add(p["authorId"])

    # 1) Filter rows first.
    qualifying = []
    for p in valid:
        reason = row_filter_reason(p, opts)
        if reason:
            bump(excluded, reason)
        else:
            qualifying.append(p)

    # 2) Then deduplicate by the string author ID (and by video ID within it).
    creators = {}
    duplicate_rows = 0
    for p in qualifying:
        c = creators.setdefault(p["authorId"], {"videos": {}, "keywords": set()})
        if p["videoId"] in c["videos"]:
            duplicate_rows += 1
        else:
            c["videos"][p["videoId"]] = p
        if p["keyword"]:
            c["keywords"].add(p["keyword"])

    ranked, blocked = [], []
    for author_id, c in creators.items():
        handles = sorted(handles_by_author[author_id])
        shared = sorted(h for h in handles if len(authors_by_handle[h]) > 1)
        if len(handles) > 1:
            blocked.append({"authorId": author_id, "reason": "renamed_or_inconsistent_handle", "handleCount": len(handles)})
            continue
        if shared:
            blocked.append({"authorId": author_id, "reason": "handle_shared_by_other_author_id", "handleCount": 1})
            continue
        vids = list(c["videos"].values())
        comments = [v["comments"] for v in vids if v["comments"] is not None]
        plays = [v["plays"] for v in vids if v["plays"] is not None]
        followers = [v["followers"] for v in vids if v["followers"] is not None]
        ranked.append({
            "authorId": author_id,
            "handle": handles[0],
            "qualifyingVideos": len(vids),
            "totalComments": sum(comments),
            "maxPlays": max(plays) if plays else 0,
            "followers": max(followers) if followers else None,
            "keywords": sorted(c["keywords"]),
            "videoIds": sorted(c["videos"], key=id_key),
        })

    def metric_key(c):
        return (-c["qualifyingVideos"], -c["totalComments"], -c["maxPlays"])

    ranked.sort(key=lambda c: metric_key(c) + (id_key(c["authorId"]),))
    for i, c in enumerate(ranked, 1):
        c["rank"] = i
    selected = ranked[:max_creators]
    notes = []
    if len(ranked) > max_creators and metric_key(ranked[max_creators - 1]) == metric_key(ranked[max_creators]):
        notes.append(
            "Creators ranked %d and %d tie on every ranking metric. The cut was made by author ID order, "
            "which is arbitrary but repeatable. Review them by hand." % (max_creators, max_creators + 1)
        )
    if not valid:
        notes.append("No row had a text video ID, a text creator ID and a matching video link. Export the "
                     "TikTok Search API dataset as JSON with All fields.")
    elif not selected:
        notes.append("No creator qualified. Widen the window or criteria, or run a larger search.")
    elif len(selected) < max_creators:
        notes.append("Only %d creator(s) qualified out of the %d requested." % (len(selected), max_creators))

    profile_input = scraper_input([c["handle"] for c in selected], videos)
    window = {"postedAfter": posted_after, "postedBefore": posted_before}
    watchlist = {
        "kit": KIT,
        "version": VERSION,
        "videosPerCreator": videos,
        "selection": {
            "window": window,
            "criteria": {k: opts[k] for k in ("min_followers", "max_followers", "min_comments", "min_plays")},
            "rankedBy": ["qualifyingVideos desc", "totalComments desc", "maxPlays desc", "authorId asc"],
        },
        "creators": [
            {"creatorId": c["authorId"], "handle": c["handle"], "rank": c["rank"],
             "qualifyingVideos": c["qualifyingVideos"], "searchVideoIds": c["videoIds"]}
            for c in selected
        ],
    }
    report = {
        "kit": KIT,
        "step": "pick",
        "source": source,
        "rowsRead": len(rows),
        "validRows": len(valid),
        "qualifyingRows": len(qualifying),
        "duplicateQualifyingRows": duplicate_rows,
        "excludedRows": dict(sorted(excluded.items())),
        "qualifyingCreators": len(ranked),
        "blockedCreators": len(blocked),
        "blockedReasons": _count(b["reason"] for b in blocked),
        "selectedCreators": len(selected),
        "window": window,
        "notes": notes,
        "ranking": [
            {k: c[k] for k in ("rank", "handle", "authorId", "qualifyingVideos", "totalComments", "maxPlays", "followers", "keywords")}
            for c in ranked[: max_creators + 5]
        ],
        "blocked": sorted(blocked, key=lambda b: id_key(b["authorId"])),
    }
    return profile_input, watchlist, report


def _count(items):
    out = {}
    for i in items:
        bump(out, i)
    return dict(sorted(out.items()))


# ---------------------------------------------------------------- compare

def validate_profile_row(row):
    if not isinstance(row, dict):
        return "not_a_row", None
    vid = row.get("videoId")
    status = check_id(vid, VIDEO_ID_RE)
    if status != "ok":
        return "video_id_" + status, None
    m = PAGE_RE.match(row.get("url") or "") if isinstance(row.get("url"), str) else None
    if not m:
        return "url_not_a_video_page", None
    if m.group(2) != vid:
        return "url_video_id_mismatch", None
    status = check_id(row.get("creatorId"), DIGITS_RE)
    if status != "ok":
        return "creator_id_" + status, None
    handle = row.get("creator")
    if not isinstance(handle, str) or not HANDLE_RE.match(handle):
        return "handle_missing_or_malformed", None
    if handle.lower() != m.group(1).lower():
        return "handle_url_mismatch", None
    if row.get("isPinned") is True:
        return "pinned", None
    st = row.get("sourceType")
    if st is not None and st != "profile":
        return "not_a_profile_row", None
    posted = parse_time(row.get("postedAt"))
    if posted is None:
        return "date_missing", None
    return None, {
        "videoId": vid,
        "creatorId": row["creatorId"],
        "handle": handle.lower(),
        "postedAt": posted,
        "scrapedAt": parse_time(row.get("scrapedAt")),
        "metrics": {k: num(row.get(k)) for k in METRICS},
        "url": "https://www.tiktok.com/@%s/video/%s" % (handle.lower(), vid),
    }


def index_run(rows, tracked, handle_to_id, per_creator):
    """Validate, attribute and window one export. Returns (by_creator, stats, detail).

    detail is internal: every handle seen per tracked creator, the creator IDs seen
    per handle on any valid row, per-creator scrape times and rows returned.
    """
    excluded = {}
    handles = {cid: {} for cid in tracked}
    owners = {}
    scraped = {cid: [] for cid in tracked}
    seen = {}
    conflicted = set()
    all_scraped = []
    for row in rows:
        reason, p = validate_profile_row(row)
        if reason:
            bump(excluded, reason)
            continue
        cid = p["creatorId"]
        owners.setdefault(p["handle"], set()).add(cid)
        if cid not in tracked:
            # Never match by handle: a known handle on another ID is a different account.
            bump(excluded, "handle_on_other_creator_id" if p["handle"] in handle_to_id else "creator_not_tracked")
            continue
        bump(handles[cid], p["handle"])
        if p["scrapedAt"]:
            scraped[cid].append(p["scrapedAt"])
            all_scraped.append(p["scrapedAt"])
        prev = seen.get(p["videoId"])
        if prev is None:
            seen[p["videoId"]] = p
        elif prev["creatorId"] != cid or prev["metrics"] != p["metrics"]:
            conflicted.add(p["videoId"])
        else:
            bump(excluded, "duplicate_row")
    for vid in conflicted:
        bump(excluded, "conflicting_duplicate")
        del seen[vid]

    by_creator = {cid: [] for cid in tracked}
    for p in seen.values():
        by_creator[p["creatorId"]].append(p)
    for cid, items in by_creator.items():
        items.sort(key=lambda p: (p["postedAt"], id_key(p["videoId"])), reverse=True)
        if len(items) > per_creator:
            bump(excluded, "outside_newest_window", len(items) - per_creator)
            del items[per_creator:]
        by_creator[cid] = {p["videoId"]: p for p in items}
    stats = {
        "rowsRead": len(rows),
        "excludedRows": dict(sorted(excluded.items())),
        "renamedCreators": {cid: sorted(h for h in hs if h != tracked[cid]) for cid, hs in handles.items()
                            if any(h != tracked[cid] for h in hs)},
        "scrapedFrom": iso(min(all_scraped)) if all_scraped else None,
        "scrapedTo": iso(max(all_scraped)) if all_scraped else None,
    }
    detail = {
        "handles": {cid: set(hs) for cid, hs in handles.items()},
        "owners": owners,
        "scrapedFirst": {cid: min(ts) if ts else None for cid, ts in scraped.items()},
        "scrapedLast": {cid: max(ts) if ts else None for cid, ts in scraped.items()},
    }
    return by_creator, stats, detail


def next_handles(order, tracked, d1, d2):
    """Pick the handle to scrape next for each creator ID, or None with a warning.

    Run 2 is the proof of ownership: a handle is used only when run 2 shows it on
    this creator ID and on no other. Without run 2 rows, the run 1 handle (then the
    watchlist handle) is kept unless an export shows it on another creator ID.
    """
    chosen, source, warnings = {}, {}, []
    for cid in order:
        h1, h2 = d1["handles"][cid], d2["handles"][cid]
        if len(h2) > 1:
            chosen[cid] = None
            warnings.append("Creator %s appeared as @%s in run 2. It is left out of nextProfileInput. "
                            "Check the profile by hand." % (cid, ", @".join(sorted(h2))))
            continue
        if h2:
            cand, src = next(iter(h2)), "run 2"
            others = d2["owners"].get(cand, set()) - {cid}
        elif len(h1) > 1:
            chosen[cid] = None
            warnings.append("Creator %s had no rows in run 2 and appeared as @%s in run 1. It is left out of "
                            "nextProfileInput. Check the profile by hand." % (cid, ", @".join(sorted(h1))))
            continue
        else:
            cand, src = (next(iter(h1)), "run 1") if h1 else (tracked[cid], "watchlist")
            others = (d1["owners"].get(cand, set()) | d2["owners"].get(cand, set())) - {cid}
        if others:
            chosen[cid] = None
            warnings.append("@%s now belongs to another creator ID, so scraping it would bill another account. "
                            "Creator %s is left out of nextProfileInput." % (cand, cid))
            continue
        chosen[cid], source[cid] = cand, src
    counts = {}
    for h in chosen.values():
        if h:
            bump(counts, h)
    for cid in order:
        h = chosen[cid]
        if h and counts[h] > 1:
            chosen[cid] = None
            warnings.append("@%s would be used for more than one creator ID. Creator %s is left out of "
                            "nextProfileInput." % (h, cid))
    return chosen, source, warnings


def _hours(a, b):
    """Hours from a to b, rounded to 0.1 and never negative zero."""
    return round((b - a).total_seconds() / 3600, 1) + 0.0


def compare(watchlist, rows1, rows2, allow_unordered=False, source=None):
    if watchlist is None:
        raise KitError("compare needs a watchlist.")
    creators = watchlist.get("creators") if isinstance(watchlist, dict) else None
    if not isinstance(creators, list) or not creators:
        raise KitError("The watchlist has no creators. Create it with the pick command.")
    tracked, order = {}, []
    for c in creators:
        cid, h = (c or {}).get("creatorId"), (c or {}).get("handle")
        if check_id(cid, DIGITS_RE) != "ok" or not isinstance(h, str) or not HANDLE_RE.match(h):
            raise KitError("Every watchlist creator needs a string creatorId of digits and a handle.")
        if cid in tracked:
            raise KitError("The watchlist lists creator ID %s twice." % cid)
        tracked[cid] = h.lower()
        order.append(cid)
    if len(set(tracked.values())) != len(tracked):
        raise KitError("Two watchlist creators share a handle. Rebuild the watchlist.")
    handle_to_id = {h: cid for cid, h in tracked.items()}
    per_creator = watchlist.get("videosPerCreator", DEFAULT_VIDEOS)
    if not isinstance(per_creator, int) or isinstance(per_creator, bool) or not 1 <= per_creator <= 100:
        raise KitError("videosPerCreator in the watchlist must be a whole number from 1 to 100.")
    labels = list(source) if source else ["Run 1", "Run 2"]
    require_columns(rows1, labels[0], SCRAPER_COLUMNS, "compare")
    require_columns(rows2, labels[1], SCRAPER_COLUMNS, "compare")

    run1, s1, d1 = index_run(rows1, tracked, handle_to_id, per_creator)
    run2, s2, d2 = index_run(rows2, tracked, handle_to_id, per_creator)

    warnings = []
    t1_end, t2_start = parse_time(s1["scrapedTo"]), parse_time(s2["scrapedFrom"])
    hours_between, run_order = None, "unknown"
    if t1_end and t2_start:
        if t2_start > t1_end:
            hours_between, run_order = _hours(t1_end, t2_start), "sequential"
        else:
            run_order = "overlapping"
            msg = "Run 2 was not scraped after run 1. Pass the older export first."
            if not allow_unordered:
                raise KitError(msg + " Use --allow-unordered to compare anyway.")
            warnings.append(msg + " Each creator was checked on its own scrape times, and creators scraped "
                            "out of order were not compared.")
    else:
        warnings.append("scrapedAt is missing, so the run order and new-video timing cannot be verified.")

    per = []
    totals = {"newVideos": 0, "videosWithEngagementChange": 0, "unchangedVideos": 0, "notComparableVideos": 0,
              "enteredWindow": 0, "pushedOut": 0, "missingInRun2": 0, "notReachedInRun2": 0,
              "postedBeforeRun1ButAbsent": 0}
    metric_totals = {k: 0 for k in METRICS}
    saturated = 0
    for cid in order:
        b, a = run1[cid], run2[cid]
        handle = tracked[cid]
        h1, h2 = d1["handles"][cid], d2["handles"][cid]
        entry = {"creatorId": cid, "handle": handle, "run1Videos": len(b), "run2Videos": len(a)}
        if h2 - {handle}:
            entry["handleNowSeenAs"] = sorted(h2 - {handle})
        if (h1 | h2) - {handle} or len(h2) > 1:
            entry["handlesSeen"] = {"run1": sorted(h1), "run2": sorted(h2)}
        scrape1, scrape2 = d1["scrapedLast"][cid], d2["scrapedFirst"][cid]
        entry["scrapedAt"] = {"run1": iso(scrape1), "run2": iso(scrape2)}
        reason = None
        if not b and not a:
            reason = "no valid rows in either run"
        elif not b:
            reason = "no valid rows in run 1"
        elif not a:
            reason = "no valid rows in run 2"
        elif scrape1 is None or scrape2 is None:
            reason = "run %s has no scrape time for this creator, so run order and new videos cannot be checked" % (
                "1" if scrape1 is None else "2")
        elif scrape2 <= scrape1:
            reason = "run 2 scraped this creator at %s, not after run 1 at %s, so no change is computed" % (
                iso(scrape2), iso(scrape1))
        if reason:
            entry["status"] = "incomplete"
            entry["reason"] = reason
            per.append(entry)
            continue
        newest_before = max(p["postedAt"] for p in b.values())
        oldest_after = min(p["postedAt"] for p in a.values())
        full2 = len(a) >= per_creator
        # Run 2's newest-N window is full and holds nothing as old as run 1's newest
        # video, so more new videos may sit just outside it.
        window_full_of_new = full2 and oldest_after > newest_before
        new_videos, entered, late, changed, unchanged, not_comp, pushed, missing, not_reached = (
            [], [], [], [], [], [], [], [], [])
        for vid in sorted(set(a) - set(b), key=id_key):
            p = a[vid]
            if p["postedAt"] <= newest_before:
                entered.append(vid)
            elif p["postedAt"] <= scrape1:
                late.append(vid)
            else:
                new_videos.append({"videoId": vid, "url": p["url"], "postedAt": iso(p["postedAt"]),
                                   "metrics": p["metrics"]})
        for vid in sorted(set(b) & set(a), key=id_key):
            m1, m2 = b[vid]["metrics"], a[vid]["metrics"]
            gaps = [k for k in METRICS if m1[k] is None or m2[k] is None]
            moved = {k: m2[k] - m1[k] for k in METRICS if k not in gaps and m2[k] != m1[k]}
            if moved:
                item = {"videoId": vid, "url": a[vid]["url"], "delta": moved, "run2": {k: m2[k] for k in moved}}
                if gaps:
                    item["countsUnavailable"] = gaps
                changed.append(item)
                for k, d in moved.items():
                    metric_totals[k] += d
            elif gaps:
                not_comp.append(vid)  # a missing count is never read as "unchanged"
            else:
                unchanged.append(vid)
        for vid in sorted(set(b) - set(a), key=id_key):
            t = b[vid]["postedAt"]
            if t > oldest_after or (t == oldest_after and not full2):
                missing.append(vid)  # run 2 reached back past it and did not return it
            elif full2:
                pushed.append(vid)
            else:
                not_reached.append(vid)  # run 2 returned fewer than N videos and stopped before it
        changed.sort(key=lambda c: (-abs(c["delta"].get("plays", 0)), id_key(c["videoId"])))
        entry.update({
            "newVideos": new_videos,
            "newVideosAtLeast": window_full_of_new,
            "engagementChanges": changed,
            "unchangedVideos": len(unchanged),
            "notComparableVideos": len(not_comp),
            "enteredWindow": entered,
            "postedBeforeRun1ButAbsent": late,
            "pushedOut": pushed,
            "missingInRun2": missing,
            "notReachedInRun2": not_reached,
        })
        if window_full_of_new:
            saturated += 1
            warnings.append("@%s: all %d videos in run 2's newest-%d window are newer than run 1, so there are "
                            "at least %d new videos and more may have been missed." % (
                                handle, len(a), per_creator, len(new_videos)))
        if new_videos or changed:
            entry["status"] = "changed"
        elif unchanged and not (entered or late or missing or not_comp or not_reached):
            entry["status"] = "no_change"
        else:
            why = []
            if entered or late or missing:
                why.append("the video set changed")
            if not_reached:
                why.append("run 2 returned %d of %d videos and did not reach %d run 1 video(s)" % (
                    len(a), per_creator, len(not_reached)))
            if not_comp:
                why.append("%d shared video(s) were missing a count in one run" % len(not_comp))
            entry["status"] = "unclear"
            entry["reason"] = "no new videos or count moves, but " + "; ".join(why or ["nothing could be compared"])
        totals["newVideos"] += len(new_videos)
        totals["videosWithEngagementChange"] += len(changed)
        totals["unchangedVideos"] += len(unchanged)
        totals["notComparableVideos"] += len(not_comp)
        totals["enteredWindow"] += len(entered)
        totals["pushedOut"] += len(pushed)
        totals["missingInRun2"] += len(missing)
        totals["notReachedInRun2"] += len(not_reached)
        totals["postedBeforeRun1ButAbsent"] += len(late)
        per.append(entry)

    statuses = [e["status"] for e in per]
    if "changed" in statuses:
        verdict = "changes_found"
    elif all(s == "no_change" for s in statuses):
        verdict = "no_change"
    elif "incomplete" in statuses:
        verdict = "incomplete"
    else:
        verdict = "unclear"
    covered = sum(1 for e in per if e["status"] != "incomplete")

    chosen, chosen_from, handle_warnings = next_handles(order, tracked, d1, d2)
    warnings.extend(handle_warnings)
    for e in per:
        e["nextHandle"] = chosen[e["creatorId"]]
        if chosen[e["creatorId"]]:
            e["nextHandleFrom"] = chosen_from[e["creatorId"]]
    next_list = [chosen[cid] for cid in order if chosen[cid]]
    if not next_list:
        warnings.append("No handle is safe to scrape next. nextProfileInput is empty.")

    report = {
        "kit": KIT,
        "step": "compare",
        "source": source,
        "verdict": verdict,
        "creatorsTracked": len(order),
        "creatorsCompared": covered,
        "runOrder": run_order,
        "hoursBetweenRuns": hours_between,
        "videosPerCreator": per_creator,
        "newVideosAtLeast": saturated > 0,
        "creatorsWithFullWindowOfNewVideos": saturated,
        "totals": totals,
        "engagementDeltaTotals": metric_totals,
        "run1": s1,
        "run2": s2,
        "warnings": warnings,
        "creators": per,
        "nextProfileInput": scraper_input(next_list, per_creator),
    }
    return report


def fmt_int(n):
    return "{:,}".format(n)


def fmt_delta(n):
    return ("+" if n > 0 else "") + "{:,}".format(n)


def render_markdown(r):
    t = r["totals"]
    lines = ["# TikTok creator refresh", ""]
    verdict = {
        "changes_found": "Changes found",
        "no_change": "No change: every tracked creator was covered in both runs and nothing moved",
        "incomplete": "Incomplete: at least one creator could not be compared, so no-change is not claimed",
        "unclear": "Unclear: every creator was compared, but videos left the newest window or counts were "
                   "missing, so no-change is not claimed",
    }[r["verdict"]]
    lines.append("**%s.** %d of %d creators compared." % (verdict, r["creatorsCompared"], r["creatorsTracked"]))
    if r["runOrder"] == "sequential":
        h = r["hoursBetweenRuns"]
        lines.append("Run 2 started %s hours after run 1 ended." % ("less than 0.1" if h < 0.1 else h))
    elif r["runOrder"] == "overlapping":
        lines.append("Run 2 did not start after run 1 ended. Each creator was checked on its own scrape times.")
    at_least = "at least " if r["newVideosAtLeast"] else ""
    lines += ["",
              "| New videos | Videos with engagement change | Unchanged | Entered window | Pushed out | Missing in run 2 | Not reached in run 2 |",
              "|---:|---:|---:|---:|---:|---:|---:|",
              "| %s%d | %d | %d | %d | %d | %d | %d |" % (
                  at_least, t["newVideos"], t["videosWithEngagementChange"], t["unchangedVideos"],
                  t["enteredWindow"], t["pushedOut"], t["missingInRun2"], t["notReachedInRun2"]),
              ""]
    for e in r["creators"]:
        head = "## @%s · %s" % (e["handle"], e["status"].replace("_", " "))
        lines.append(head)
        seen = e.get("handlesSeen")
        if seen:
            lines.append("Same creator ID, seen as %s in run 1 and %s in run 2." % (
                ", ".join("@" + h for h in seen["run1"]) or "nothing",
                ", ".join("@" + h for h in seen["run2"]) or "nothing"))
        if e["nextHandle"] is None:
            lines.append("Left out of the next input. See the warnings below.")
        elif e["nextHandle"] != e["handle"]:
            lines.append("The next input uses @%s." % e["nextHandle"])
        if e["status"] == "incomplete":
            lines += ["Not compared: %s." % e["reason"], ""]
            continue
        lines.append("%s%d new · %d changed · %d unchanged" % (
            "at least " if e["newVideosAtLeast"] else "", len(e["newVideos"]), len(e["engagementChanges"]),
            e["unchangedVideos"]))
        for v in e["newVideos"]:
            plays = v["metrics"].get("plays")
            lines.append("- New: %s posted %s, %s plays" % (v["url"], v["postedAt"], fmt_int(plays) if plays is not None else "unknown"))
        for c in e["engagementChanges"][:5]:
            parts = ", ".join("%s %s" % (k, fmt_delta(d)) for k, d in c["delta"].items())
            lines.append("- Changed: %s %s" % (c["url"], parts))
        if len(e["engagementChanges"]) > 5:
            lines.append("- %d more changed video(s) in the JSON report" % (len(e["engagementChanges"]) - 5))
        extra = []
        if e["newVideosAtLeast"]:
            extra.append("every video in run 2's newest-%d window is new, so more new videos may have been missed "
                         "and run 1's videos could not be compared" % r["videosPerCreator"])
        if e["enteredWindow"]:
            extra.append("%d older video(s) entered the newest-%d window and are not counted as new" % (len(e["enteredWindow"]), r["videosPerCreator"]))
        if e["postedBeforeRun1ButAbsent"]:
            extra.append("%d video(s) posted before run 1 but missing from it are not counted as new" % len(e["postedBeforeRun1ButAbsent"]))
        if e["missingInRun2"]:
            extra.append("%d video(s) from run 1 are missing in run 2 (deleted, hidden, pinned or not returned)" % len(e["missingInRun2"]))
        if e["notReachedInRun2"]:
            extra.append("run 2 returned %d of %d videos, so %d older run 1 video(s) were not checked" % (
                e["run2Videos"], r["videosPerCreator"], len(e["notReachedInRun2"])))
        if e["notComparableVideos"]:
            extra.append("%d shared video(s) were missing a count in one run and are not counted as unchanged" % e["notComparableVideos"])
        if e.get("reason") and e["status"] == "unclear":
            extra.append(e["reason"])
        for x in extra:
            lines.append("- Note: " + x)
        lines.append("")
    skipped = {}
    for k in ("run1", "run2"):
        for reason, n in r[k]["excludedRows"].items():
            bump(skipped, "%s %s" % (k.replace("run", "run "), reason.replace("_", " ")), n)
    if skipped:
        lines.append("## Rows left out")
        for k, n in sorted(skipped.items()):
            lines.append("- %s: %d" % (k, n))
        lines.append("")
    for w in r["warnings"]:
        lines.append("Warning: " + w)
    if r["warnings"]:
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(prog="creator_refresh.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("pick", help="Search export -> TikTok Scraper profile input and watchlist")
    p.add_argument("search_export", help="TikTok Search API dataset exported as JSON (full rows)")
    p.add_argument("--max-creators", type=int, default=MAX_CREATORS, help="1 to 5 (default 5)")
    p.add_argument("--videos-per-creator", type=int, default=DEFAULT_VIDEOS, help="default 10")
    p.add_argument("--posted-after", help="keep videos posted on or after this date, YYYY-MM-DD")
    p.add_argument("--posted-before", help="keep videos posted on or before this date, YYYY-MM-DD")
    p.add_argument("--min-followers", type=int)
    p.add_argument("--max-followers", type=int)
    p.add_argument("--min-comments", type=int, help="per video")
    p.add_argument("--min-plays", type=int, help="per video")
    p.add_argument("--input-out", default="profile_input.json", help="TikTok Scraper input to paste ('-' for stdout)")
    p.add_argument("--watchlist-out", default="watchlist.json")
    p.add_argument("--report-out", default="pick_report.json")

    c = sub.add_parser("compare", help="compare two TikTok Scraper exports of the same creators")
    c.add_argument("run1", help="older TikTok Scraper export (JSON)")
    c.add_argument("run2", help="newer TikTok Scraper export (JSON)")
    c.add_argument("--watchlist", default="watchlist.json", help="written by pick (default watchlist.json)")
    c.add_argument("--json-out", default="compare_report.json")
    c.add_argument("--md-out", default="compare_report.md")
    c.add_argument("--allow-unordered", action="store_true", help="compare even if run 2 is not newer")

    args = ap.parse_args(argv)
    try:
        if args.cmd == "pick":
            rows = load_rows(args.search_export)
            profile_input, watchlist, report = pick(
                rows, args.max_creators, args.videos_per_creator, args.posted_after, args.posted_before,
                args.min_followers, args.max_followers, args.min_comments, args.min_plays,
                source=args.search_export.replace("\\", "/").split("/")[-1])
            if not report["selectedCreators"]:
                # Keep the user's current input and watchlist: an empty one would break the next refresh.
                sys.stderr.write("Selected 0 creators from %d rows (%d valid, %d qualifying). Nothing was written, "
                                 "so existing files are unchanged.\n" % (
                                     report["rowsRead"], report["validRows"], report["qualifyingRows"]))
                top = sorted(report["excludedRows"].items(), key=lambda kv: (-kv[1], kv[0]))[:5]
                if top:
                    sys.stderr.write("Rows left out: %s\n" % ", ".join("%s %d" % kv for kv in top))
                for n in report["notes"]:
                    sys.stderr.write("Note: %s\n" % n)
                return 1
            write_json(args.input_out, profile_input)
            write_json(args.watchlist_out, watchlist)
            write_json(args.report_out, report)
            sys.stderr.write("Selected %d creator(s) from %d rows (%d qualifying). Input: %s\n" % (
                report["selectedCreators"], report["rowsRead"], report["qualifyingRows"], args.input_out))
            for n in report["notes"]:
                sys.stderr.write("Note: %s\n" % n)
            return 0
        if args.cmd == "compare":
            report = compare(load_json(args.watchlist), load_rows(args.run1), load_rows(args.run2),
                             allow_unordered=args.allow_unordered,
                             source=[x.replace("\\", "/").split("/")[-1] for x in (args.run1, args.run2)])
            write_json(args.json_out, report)
            write_text(args.md_out, render_markdown(report))
            t = report["totals"]
            sys.stderr.write("%s: %s%d new video(s), %d with engagement change, %d of %d creators compared.\n" % (
                report["verdict"], "at least " if report["newVideosAtLeast"] else "", t["newVideos"],
                t["videosWithEngagementChange"], report["creatorsCompared"], report["creatorsTracked"]))
            for w in report["warnings"]:
                sys.stderr.write("Warning: %s\n" % w)
            if not report["creatorsCompared"]:
                sys.stderr.write("Error: no creator could be compared. See %s.\n" % args.md_out)
                return 1
            return 0
        ap.print_help()
        return 2
    except KitError as exc:
        sys.stderr.write("Error: %s\n" % exc)
        return 2


if __name__ == "__main__":
    sys.exit(main())
