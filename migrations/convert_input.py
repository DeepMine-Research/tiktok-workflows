"""Convert a saved TikTok Actor input locally (Python 3.9+)."""
import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE / "profiles.json").read_text(encoding="utf-8"))
CONTRACTS = json.loads((HERE / "actor-input-contracts.json").read_text(encoding="utf-8"))
URL = re.compile(r"^https://(?:(?:www|m|vm|vt)\.)?tiktok\.com/[^\s]+$", re.I)
VIDEO_PATH = re.compile(r"^/@[^/]+/(?:video|photo)/[0-9]+/?$")
PROFILE_PATH = re.compile(r"^/@[^/]+/?$")
UNSET = {
    "scrapeRelatedVideos": False, "shouldDownloadVideos": False,
    "shouldDownloadCovers": False, "shouldDownloadSlideshowImages": False,
    "shouldDownloadAvatars": False, "shouldDownloadMusicCovers": False,
    "scrapeRelatedSearchWords": False, "scrapeAdditionalAuthorMeta": False,
    "aiVideoDescription": False, "aiVideoSummary": False,
    "maxFollowersPerProfile": 0, "maxFollowingPerProfile": 0,
    "maxRepliesPerComment": 0, "proxyCountryCode": "None",
    "downloadSubtitlesOptions": "NEVER_DOWNLOAD_SUBTITLES",
}


def integer(value):
    return type(value) is int and abs(value) <= 2**53 - 1


def equals(left, right):
    return type(left) is type(right) and left == right


def check(value, spec):
    kind = spec["type"]
    if kind == "integer":
        return integer(value) and spec.get("minimum", value) <= value <= spec.get("maximum", value)
    if kind == "boolean":
        return type(value) is bool
    if kind == "string":
        return (
            isinstance(value, str)
            and ("enum" not in spec or value in spec["enum"])
            and ("pattern" not in spec or re.search(spec["pattern"], value) is not None)
            and spec.get("minLength", len(value)) <= len(value) <= spec.get("maxLength", len(value))
        )
    if kind == "array":
        if not isinstance(value, list) or not spec.get("minItems", 0) <= len(value) <= spec.get("maxItems", len(value)):
            return False
        if spec.get("uniqueItems") and any(value[i] in value[:i] for i in range(len(value))):
            return False
        return "items" not in spec or all(check(item, spec["items"]) for item in value)
    return kind == "object" and isinstance(value, dict)


def validate_input(actor, payload, contracts=CONTRACTS):
    """Check generated values against the destination Actor input contract."""
    contract = contracts[actor]
    properties = contract["properties"]
    missing = [key for key in contract.get("required", []) if key not in payload]
    if missing:
        raise ValueError(f"Missing required field(s): {', '.join(missing)}.")
    for key, value in payload.items():
        if key not in properties or not check(value, properties[key]):
            raise ValueError(f"Field {key} does not fit the input schema for {actor}.")


def convert_value(key, value, kind, warn):
    if isinstance(kind, dict):
        if isinstance(value, str) and value in kind:
            return kind[value]
        raise ValueError(f"{key} has no equivalent setting.")
    if kind in ("list", "mixedUrls", "videoUrls", "profileUrls") and isinstance(value, list):
        cleaned = []
        for item in value:
            if kind != "list" and isinstance(item, dict):
                if set(item) != {"url"}:
                    raise ValueError(f"{key} URL objects must contain only url.")
                item = item["url"]
            if not isinstance(item, str) or not item.strip():
                raise ValueError(f"{key} must contain nonempty strings.")
            item = item.strip()
            if kind != "list":
                if not URL.fullmatch(item):
                    raise ValueError(f"{key} must contain HTTPS TikTok URLs.")
                url = urlsplit(item)
                path = url.path.rstrip("/")
                short = url.hostname in ("vm.tiktok.com", "vt.tiktok.com") or path.startswith("/t/")
                video = short or VIDEO_PATH.fullmatch(path)
                profile = PROFILE_PATH.fullmatch(path)
                mixed = path.startswith(("/tag/", "/music/")) or (
                    path in ("/search", "/search/top", "/search/video") and parse_qs(url.query).get("q")
                )
                if ((kind == "videoUrls" and not video)
                        or (kind == "profileUrls" and not profile)
                        or (kind == "mixedUrls" and not (video or profile or mixed))):
                    warn(f"{key} contains a TikTok URL type with no equivalent.")
                    continue
            if item not in cleaned:
                cleaned.append(item)
        return cleaned
    if kind == "text" and isinstance(value, str):
        return value.strip()
    if (kind == "integer" and integer(value)) or (kind == "boolean" and type(value) is bool):
        return value
    raise ValueError(f"{key} must be a {kind}.")


def convert_input(profile, source, *, strict=False):
    """Return (Actor slug, input object, warnings). No network requests are made."""
    if not isinstance(source, dict):
        raise ValueError("Input must be a JSON object.")
    if profile not in CONFIG["profiles"]:
        raise ValueError("Unknown conversion profile.")
    spec = CONFIG["profiles"][profile]
    actor = spec["actor"]
    fields = {}
    for group in spec.get("groups", []):
        fields.update(CONFIG["groups"][group])
    fields.update(spec["fields"])
    payload, ignored, warnings = {}, set(), []
    special = spec.get("special")

    def problem(message):
        warnings.append(message)

    if special == "clockworksVideo":
        ignored.update(("scrapeRelatedVideos", "resultsPerPage"))
        if source.get("scrapeRelatedVideos") is True:
            count = source.get("resultsPerPage", 1)
            if not integer(count) or count < 1:
                raise ValueError("resultsPerPage must be a positive integer.")
            payload["relatedVideos"] = min(count, 30)
            if count > 30:
                problem("Related video count was reduced to 30 per post.")
        elif "scrapeRelatedVideos" in source and source["scrapeRelatedVideos"] is not False:
            raise ValueError("scrapeRelatedVideos must be a boolean.")

    if special in ("clockworksComments", "apidojoComments"):
        clockworks = special == "clockworksComments"
        total = "commentsPerPost" if clockworks else "maxCommentsPerPost"
        top = "topLevelCommentsPerPost"
        replies = source.get("maxRepliesPerComment")
        if "maxRepliesPerComment" in source and (not integer(replies) or replies < 0):
            raise ValueError("maxRepliesPerComment must be a nonnegative integer.")
        include = (replies or 0) > 0 if clockworks else source.get("includeReplies", False)
        if type(include) is not bool:
            raise ValueError("includeReplies must be a boolean.")
        payload["includeReplies"] = include
        if include and replies:
            payload["maxRepliesPerComment"] = replies
        elif include:
            problem("Set a per-thread reply limit; the destination uses its own default.")
        if clockworks:
            ignored.add(top)
        else:
            ignored.add("includeReplies")
        ignored.update((total, "maxRepliesPerComment"))
        for key in (total, top) if clockworks else (total,):
            if key in source and (not integer(source[key]) or source[key] < 1):
                raise ValueError(f"{key} must be a positive integer.")
        if include and total in source:
            problem(f"{total} counts replies; maxCommentsPerVideo counts top-level comments only.")
        cap = source.get(top, source.get(total)) if clockworks else source.get(total)
        if clockworks and not include and total in source and top in source:
            cap = min(source[total], source[top])
        if cap is not None:
            payload["maxCommentsPerVideo"] = cap

    for key in sorted(source):
        value = source[key]
        if key in ignored or value is None or value == []:
            continue
        if key in fields:
            target, kind = fields[key]
            if key == "searchSection" and value == "/user":
                raise ValueError("Creator search needs the TikTok User Search Actor.")
            if value == "" and kind == "text":
                continue
            try:
                converted = convert_value(key, value, kind, problem)
            except ValueError as exc:
                if isinstance(kind, dict) and isinstance(value, str):
                    problem(str(exc))
                    continue
                raise
            if target is None or converted is None or converted == "":
                continue
            target = spec.get("rename", {}).get(target, target)
            if isinstance(converted, list):
                payload[target] = list(dict.fromkeys(payload.get(target, []) + converted))
            else:
                payload[target] = converted
        elif value != "" and not (key in UNSET and equals(value, UNSET[key])):
            problem(f"{key} was not mapped; review it before switching.")

    if not any(payload.get(key) for key in spec["sources"]):
        raise ValueError("No supported TikTok source found for this conversion profile.")
    defaults = dict(spec.get("defaults", {}))
    if payload.get("profiles"):
        defaults.update(spec.get("defaultForProfile", {}))
    for key, value in defaults.items():
        payload.setdefault(key, value)
    validate_input(actor, payload)
    if strict and warnings:
        raise ValueError(" ".join(warnings))
    return actor, payload, warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=CONFIG["profiles"])
    parser.add_argument("file", help="Saved JSON input, or - for stdin")
    parser.add_argument("--strict", action="store_true", help="Fail if any setting needs review")
    args = parser.parse_args()
    try:
        content = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        actor, payload, warnings = convert_input(args.profile, json.loads(content), strict=args.strict)
    except json.JSONDecodeError:
        parser.exit(1, "Error: Could not parse the JSON input.\n")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Error: {exc}\n")
    print(f"Target: {actor}", file=sys.stderr)
    for warning in warnings:
        print(f"Warning: {warning}", file=sys.stderr)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
