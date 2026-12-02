import json
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest

from examples.transcript_documents import records
from migrations.convert_input import CONFIG, CONTRACTS, convert_input, validate_input

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = os.environ.get("TIKTOK_ACTOR_SOURCE_ROOT")
SOURCE_SUFFIX = os.environ.get("TIKTOK_ACTOR_SOURCE_SUFFIX", "")
RULE_KEYS = {
    "type", "enum", "minimum", "maximum", "minItems", "maxItems",
    "uniqueItems", "pattern", "items", "minLength", "maxLength",
}
VIDEO = "https://www.tiktok.com/@zachking/video/7655004069190192398"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def project(spec):
    return {key: project(value) if key == "items" else value
            for key, value in spec.items() if key in RULE_KEYS}


def documented_cases():
    for name in ("clockworks", "apidojo"):
        pages = (ROOT / "migrations" / f"from-{name}.md").read_text(encoding="utf-8")
        for before, profile, after in re.findall(
            r"\x60\x60\x60json\n(.*?)\n\x60\x60\x60\s*To [^\n]+profile \x60(.*?)\x60:\s*\x60\x60\x60json\n(.*?)\n\x60\x60\x60",
            pages, flags=re.S,
        ):
            yield profile, json.loads(before), json.loads(after)


def schemas():
    if not SOURCE_ROOT:
        return CONTRACTS
    live = {}
    for actor in CONTRACTS:
        name = actor.split("/")[1]
        path = Path(SOURCE_ROOT) / (name + SOURCE_SUFFIX) / ".actor" / "input_schema.json"
        live[actor] = read_json(path)
    return live


class Migrations(unittest.TestCase):
    def test_documented_cases(self):
        checked = set()
        actual = schemas()
        for profile, source, expected in documented_cases():
            with self.subTest(profile=profile):
                actor, payload, warnings = convert_input(profile, source, strict=True)
                self.assertEqual(payload, expected)
                self.assertEqual(warnings, [])
                validate_input(actor, payload, actual)
                checked.add(profile)
        self.assertEqual(checked, set(CONFIG["profiles"]))

    def test_contract_matches_actor_sources(self):
        for actor, full in schemas().items():
            with self.subTest(actor=actor):
                projected = {
                    "required": full.get("required", []),
                    "properties": {key: project(spec) for key, spec in full["properties"].items()},
                }
                self.assertEqual(projected, CONTRACTS[actor])

    def test_cli_keeps_warnings_out_of_json(self):
        result = subprocess.run(
            [sys.executable, "migrations/convert_input.py", "apidojo", "-"],
            input=json.dumps({"keywords": ["coffee"], "location": "US", "maxItems": 5}),
            cwd=ROOT, capture_output=True, text=True, check=True,
        )
        self.assertEqual(json.loads(result.stdout), {"searchQueries": ["coffee"], "resultsPerInput": 20})
        self.assertIn("deepmine/tiktok-scraper", result.stderr)
        self.assertIn("location was not mapped", result.stderr)
        self.assertIn("maxItems was not mapped", result.stderr)

    def test_reply_limits_and_dates(self):
        actor, payload, warnings = convert_input("clockworks-comments", {
            "postURLs": [VIDEO], "profiles": ["nasa"], "resultsPerPage": 4,
            "profileScrapeSections": ["reposts"], "profileSorting": "oldest",
            "oldestPostDateUnified": "2026-11-02", "newestPostDate": "2026-11-20",
            "excludePinnedPosts": False, "commentsPerPost": 10,
            "topLevelCommentsPerPost": 8, "maxRepliesPerComment": 2,
        })
        self.assertEqual(payload, {
            "videos": [VIDEO], "profiles": ["nasa"], "videosPerProfile": 4,
            "profileSections": ["reposts"], "profileSorting": "oldest",
            "postedAfter": "2026-11-02", "postedBefore": "2026-11-20",
            "excludePinnedPosts": False, "maxCommentsPerVideo": 8,
            "includeReplies": True, "maxRepliesPerComment": 2,
        })
        self.assertIn("counts replies", warnings[0])
        validate_input(actor, payload, schemas())
        _, payload, _ = convert_input("clockworks-comments", {
            "postURLs": [VIDEO], "commentsPerPost": 5,
            "topLevelCommentsPerPost": 20, "maxRepliesPerComment": 0,
        }, strict=True)
        self.assertEqual(payload["maxCommentsPerVideo"], 5)
        self.assertFalse(payload["includeReplies"])

    def test_rejects_out_of_schema_and_unrepresentable_inputs(self):
        cases = [
            ("clockworks-hashtag", {"hashtags": ["a"], "resultsPerPage": 5001}, "schema"),
            ("clockworks-search", {"searchQueries": ["a"], "videoSearchSorting": "MOST_LIKED"}, "no equivalent"),
            ("clockworks-search", {"searchQueries": ["a"], "searchSection": "/user"}, "User Search"),
            ("clockworks-profile", {"profiles": ["a"], "profileScrapeSections": ["liked"]}, "schema"),
            ("clockworks", {"searchQueries": ["a"], "resultsPerPage": True}, "integer"),
            ("apidojo", {"keywords": ["a"], "startUrls": ["https://www.tiktok.com/location/london"]}, "URL type"),
            ("apidojo", {"startUrls": ["https://tiktok.com.example.org/@nasa"]}, "HTTPS TikTok"),
            ("apidojo-comments", {"postURLs": [VIDEO], "includeReplies": True}, "per-thread"),
        ]
        for profile, body, message in cases:
            with self.subTest(profile=profile, body=body), self.assertRaisesRegex(ValueError, message):
                convert_input(profile, body, strict=True)

    def test_url_aliases_and_related_count(self):
        actor, payload, warnings = convert_input("apidojo", {
            "startUrls": [{"url": VIDEO}, "https://www.tiktok.com/@nasa"],
            "postURLs": [VIDEO], "leastDiggs": 100, "excludePinnedPosts": False,
        }, strict=True)
        self.assertEqual(payload["startUrls"], [VIDEO, "https://www.tiktok.com/@nasa"])
        self.assertEqual(payload["minLikes"], 100)
        self.assertEqual(warnings, [])
        validate_input(actor, payload, schemas())
        actor, payload, warnings = convert_input("clockworks-video", {
            "postURLs": [VIDEO], "scrapeRelatedVideos": True, "resultsPerPage": 100,
        })
        self.assertEqual(payload["relatedVideos"], 30)
        self.assertTrue(warnings)
        validate_input(actor, payload, schemas())

    def test_all_tracked_json_parses(self):
        folders = ("migrations", "mcp", "examples", "n8n")
        for folder in folders:
            paths = list((ROOT / folder).glob("*.json"))
            self.assertTrue(paths)
            for path in paths:
                with self.subTest(path=path.name):
                    read_json(path)

    def test_transcript_documents_keep_citations(self):
        fixture = read_json(ROOT / "examples" / "transcript-sample.json")
        malformed = {"videoUrl": fixture[0]["videoUrl"], "videoId": "different", "transcript": "ignore"}
        untimed = {
            "videoUrl": VIDEO + "?test=1", "videoId": "7655004069190192398",
            "transcript": "Text without timing.", "language": "es",
            "segments": [{"start": 4, "end": 2, "text": "invalid timing"}],
        }
        found = list(records(fixture + fixture + [malformed, untimed, {"videoUrl": VIDEO}]))
        self.assertEqual(len(found), 3)
        self.assertEqual(found[0][1], "Set the timer.")
        self.assertEqual(found[0][2]["source"], fixture[0]["videoUrl"])
        self.assertEqual(found[0][2]["start_seconds"], 0.5)
        self.assertEqual(found[0][2]["end_seconds"], 1.8)
        self.assertEqual(found[2][2]["source"], VIDEO)
        self.assertNotIn("start_seconds", found[2][2])
