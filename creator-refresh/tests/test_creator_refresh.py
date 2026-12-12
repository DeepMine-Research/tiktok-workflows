"""Offline tests. Run from the kit folder: python3 -m unittest discover -s tests -v"""

import copy
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import unittest

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "tools"))

import creator_refresh as cr  # noqa: E402
import make_examples as mk  # noqa: E402

EX = os.path.join(KIT, "examples")
OUT = os.path.join(EX, "output")
PICK_ARGS = ["--posted-after", "2026-09-03", "--posted-before", "2026-12-03",
             "--min-followers", "10000", "--max-followers", "99999", "--min-comments", "20"]
PICK_KW = dict(posted_after="2026-09-03", posted_before="2026-12-03",
               min_followers=10000, max_followers=99999, min_comments=20)

# Column sets of the current exports (TikTok Search API 1.21 and TikTok Scraper, December 2026).
SEARCH_COLUMNS = (
    "aigcDescription", "author", "authorAvatarLarge", "authorBio", "authorId", "authorLikes", "authorPrivate",
    "avatar", "bioLink", "bookmarks", "captionLanguage", "captionLanguages", "comments", "country", "cover",
    "createdAt", "creatorEmail", "creatorSecUid", "definition", "desc", "duetAllowed", "duration",
    "dynamicCover", "embedUrl", "followers", "following", "hasCaptions", "hasTikTokShopProduct", "hashtags",
    "height", "id", "isAd", "isAiGenerated", "isPhotoPost", "isPinned", "isSponsored", "keyword", "likes",
    "matchedKeywords", "mentionedUsers", "mentions", "musicAuthor", "musicTitle", "musicUrl", "nickname",
    "onScreenText", "photos", "placeAddress", "placeCity", "placeName", "plays", "poiCategory", "poiId",
    "relatedSearches", "repostCount", "reposts", "shares", "shortDesc", "soundAlbum", "soundAudioUrl",
    "soundDurationSeconds", "soundId", "soundIsCommercial", "soundIsCopyrighted", "soundIsOriginal",
    "soundUrl", "statsV2", "stitchAllowed", "subtitleLinks", "topics", "transcript", "transcriptLanguage",
    "transcriptSource", "ttSeller", "url", "verified", "videoCount", "videoUrl", "width",
)
SCRAPER_COLUMNS = (
    "aigcDescription", "caption", "captionLanguage", "captionLanguages", "captionSnippet", "comments",
    "commentsAllowed", "country", "cover", "creator", "creatorAvatar", "creatorBio", "creatorBioLink",
    "creatorEmail", "creatorFollowing", "creatorFriends", "creatorId", "creatorLikedVideos", "creatorLikes",
    "creatorName", "creatorPrivate", "creatorSecUid", "creatorSizeTier", "creatorVerified", "creatorVideos",
    "definition", "duetAllowed", "durationSeconds", "dynamicCover", "embedUrl", "fileSizeBytes", "followers",
    "format", "hasCaptions", "hasTikTokShopProduct", "hashtags", "height", "isAd", "isAiGenerated",
    "isPhotoPost", "isPinned", "isSponsored", "likes", "mentionedUsers", "mentions", "music", "onScreenText",
    "photos", "placeAddress", "placeCity", "placeName", "playlistId", "plays", "poiId", "postedAt", "rank",
    "relatedSearches", "reposts", "saves", "scrapedAt", "shares", "soundAlbum", "soundAudioUrl",
    "soundAuthor", "soundCover", "soundDurationSeconds", "soundId", "soundIsCommercial", "soundIsCopyrighted",
    "soundIsOriginal", "soundUrl", "sourceInput", "sourceType", "stitchAllowed", "subtitleLinks",
    "topComments", "topics", "ttSeller", "url", "videoBitrate", "videoCodec", "videoExpiresAt", "videoId",
    "videoUrl", "width",
)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def load(name):
    with open(os.path.join(EX, name), encoding="utf-8") as fh:
        return json.load(fh)


def run_cli(*args, cwd=None):
    return subprocess.run([sys.executable, os.path.join(KIT, "creator_refresh.py")] + list(args),
                          cwd=cwd, capture_output=True, text=True)


def watchlist(*pairs, videos=10):
    return {"kit": cr.KIT, "version": 1, "videosPerCreator": videos,
            "creators": [{"creatorId": c, "handle": h} for c, h in pairs]}


class Examples(unittest.TestCase):
    def test_examples_match_generator(self):
        for name, rows in mk.outputs().items():
            self.assertEqual(load(name), rows, name)

    def test_cli_reproduces_committed_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = run_cli("pick", os.path.join(EX, "search_export.json"), *PICK_ARGS,
                        "--input-out", "profile_input.json", "--watchlist-out", "watchlist.json",
                        "--report-out", "pick_report.json", cwd=tmp)
            self.assertEqual(p.returncode, 0, p.stderr)
            c = run_cli("compare", os.path.join(EX, "profiles_run1.json"), os.path.join(EX, "profiles_run2.json"),
                        "--watchlist", "watchlist.json", cwd=tmp)
            self.assertEqual(c.returncode, 0, c.stderr)
            for name in ("profile_input.json", "watchlist.json", "pick_report.json",
                         "compare_report.json", "compare_report.md"):
                with open(os.path.join(tmp, name), encoding="utf-8") as a, \
                        open(os.path.join(OUT, name), encoding="utf-8") as b:
                    self.assertEqual(a.read(), b.read(), name)

    def test_example_scenario_outcomes(self):
        r = json.loads(read(os.path.join(OUT, "compare_report.json")))
        status = {e["handle"]: e["status"] for e in r["creators"]}
        self.assertEqual(status, {
            "kitdemo_pantry_pia": "changed", "kitdemo_sheetpan_sam": "changed", "kitdemo_tofu_theo": "no_change",
            "kitdemo_snackbox_eli": "incomplete", "kitdemo_mealprep_mo": "unclear"})
        self.assertEqual(r["verdict"], "changes_found")
        self.assertEqual(r["totals"]["newVideos"], 2)
        self.assertEqual(r["totals"]["enteredWindow"], 1)
        self.assertEqual(r["nextProfileInput"]["profiles"],
                         ["kitdemo_pantry_pia", "kitdemo_sheetpan_sammy", "kitdemo_tofu_theo", "kitdemo_mealprep_mo"])
        self.assertTrue(any("kitdemo_snackbox_eli" in w and "another creator ID" in w for w in r["warnings"]))

    def test_examples_are_synthetic(self):
        handle = re.compile(r"^kitdemo_[a-z_]+$")
        for name in ("search_export.json", "profiles_run1.json", "profiles_run2.json"):
            text = read(os.path.join(EX, name))
            self.assertNotRegex(text, r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}", name)
            hosts = set(re.findall(r"https://([^/\"]+)/", text))
            self.assertLessEqual(hosts, {"www.tiktok.com", "example.invalid"}, name)
            for row in json.loads(text):
                h = row.get("author") or row.get("creator")
                self.assertRegex(h, handle)
                self.assertTrue(row.get("creatorEmail") is None)

    def test_examples_use_current_column_sets(self):
        for name, cols in (("search_export.json", SEARCH_COLUMNS), ("profiles_run1.json", SCRAPER_COLUMNS),
                           ("profiles_run2.json", SCRAPER_COLUMNS)):
            for row in load(name):
                self.assertEqual(set(row), set(cols), name)


class Pick(unittest.TestCase):
    def setUp(self):
        self.rows = load("search_export.json")

    def pick(self, rows=None, **kw):
        args = dict(PICK_KW)
        args.update(kw)
        return cr.pick(self.rows if rows is None else rows, **args)

    def test_profile_input_shape(self):
        inp, wl, rep = self.pick()
        self.assertEqual(set(inp), {"profiles", "startUrls", "resultsPerInput", "profileSections", "profileSorting",
                                    "excludePinnedPosts"})
        self.assertEqual(inp["startUrls"], [])
        self.assertEqual(inp["resultsPerInput"], 10)
        self.assertIs(inp["excludePinnedPosts"], True)
        self.assertEqual(len(inp["profiles"]), 5)
        self.assertEqual(inp["profiles"], [c["handle"] for c in wl["creators"]])
        for c in wl["creators"]:
            self.assertIsInstance(c["creatorId"], str)

    def test_filter_before_dedup(self):
        first = {}
        for r in self.rows:
            if isinstance(r.get("authorId"), str):
                first.setdefault(r["authorId"], r)
        sam = mk.author_id(2)
        self.assertLess(first[sam]["comments"], 20, "fixture: creator 2's first row must fail the bar")
        inp, wl, _ = self.pick()
        self.assertIn(sam, [c["creatorId"] for c in wl["creators"]])
        self.assertEqual(next(c for c in wl["creators"] if c["creatorId"] == sam)["qualifyingVideos"], 2)

    def test_bad_ids_and_mismatches_never_count(self):
        _, wl, rep = self.pick()
        ex = rep["excludedRows"]
        for k in ("author_id_not_string", "author_id_missing", "url_video_id_mismatch", "handle_url_mismatch"):
            self.assertEqual(ex.get(k), 1, k)
        ids = [c["creatorId"] for c in wl["creators"]]
        self.assertNotIn(mk.author_id(10), ids)
        self.assertNotIn(mk.author_id(11), ids)

    def test_renamed_handle_blocked_not_tied(self):
        _, wl, rep = self.pick()
        self.assertEqual(rep["blocked"], [{"authorId": mk.author_id(9), "reason": "renamed_or_inconsistent_handle", "handleCount": 2}])
        self.assertNotIn(mk.author_id(9), [c["creatorId"] for c in wl["creators"]])

    def test_handle_shared_by_two_ids_blocked(self):
        rows = copy.deepcopy(self.rows)
        twin = copy.deepcopy(rows[0])
        twin["id"] = mk.video_id(1, 777)
        twin["url"] = "https://www.tiktok.com/@kitdemo_pantry_pia/video/" + twin["id"]
        twin["authorId"] = "6999999999999999999"
        rows.append(twin)
        _, wl, rep = self.pick(rows)
        self.assertNotIn("kitdemo_pantry_pia", [c["handle"] for c in wl["creators"]])
        self.assertEqual(rep["blockedReasons"].get("handle_shared_by_other_author_id"), 2)

    def test_video_id_on_two_authors_dropped(self):
        rows = copy.deepcopy(self.rows)
        clash = copy.deepcopy(rows[6])  # creator 3 video
        clash["authorId"] = mk.author_id(1)
        clash["author"] = "kitdemo_pantry_pia"
        clash["url"] = "https://www.tiktok.com/@kitdemo_pantry_pia/video/" + clash["id"]
        rows.append(clash)
        _, _, rep = self.pick(rows)
        self.assertEqual(rep["excludedRows"]["video_author_conflict"], 2)

    def test_out_of_window_and_missing_dates(self):
        _, wl, rep = self.pick()
        self.assertEqual(rep["excludedRows"]["out_of_window"], 2)
        self.assertNotIn(mk.author_id(7), [c["creatorId"] for c in wl["creators"]])
        rows = copy.deepcopy(self.rows)
        rows[0]["createdAt"] = None
        _, _, rep2 = self.pick(rows)
        self.assertEqual(rep2["excludedRows"]["date_missing"], 1)
        _, _, rep3 = self.pick(rows, posted_after=None, posted_before=None)
        self.assertNotIn("date_missing", rep3["excludedRows"])

    def test_missing_metric_is_not_zero(self):
        rows = copy.deepcopy(self.rows)
        rows[4]["comments"] = None
        _, _, rep = self.pick(rows)
        self.assertEqual(rep["excludedRows"]["comments_unavailable"], 1)

    def test_deterministic_under_shuffle(self):
        base = self.pick()
        for seed in range(5):
            rows = copy.deepcopy(self.rows)
            random.Random(seed).shuffle(rows)
            got = self.pick(rows)
            self.assertEqual(got[0], base[0])
            self.assertEqual(got[1], base[1])
            self.assertEqual(got[2]["ranking"], base[2]["ranking"])

    def test_boundary_tie_is_reported(self):
        rows = copy.deepcopy(self.rows)
        for r in rows:  # make creator 6 tie creator 4 on every metric
            if r.get("authorId") == mk.author_id(6):
                r["comments"], r["plays"] = 190, 33000
        _, wl, rep = self.pick(rows)
        self.assertTrue(any("tie on every ranking metric" in n for n in rep["notes"]))
        self.assertEqual(wl["creators"][4]["creatorId"], mk.author_id(4))  # lower ID wins, repeatably

    def test_limits(self):
        with self.assertRaises(cr.KitError):
            self.pick(max_creators=6)
        inp, _, _ = self.pick(max_creators=2, videos=10)
        self.assertEqual(len(inp["profiles"]), 2)
        _, _, rep = self.pick(min_followers=10 ** 9)
        self.assertEqual(rep["selectedCreators"], 0)
        self.assertTrue(rep["notes"])


class Compare(unittest.TestCase):
    def setUp(self):
        self.run1 = load("profiles_run1.json")
        self.run2 = load("profiles_run2.json")
        self.wl = json.loads(read(os.path.join(OUT, "watchlist.json")))

    @staticmethod
    def later(rows, hours=24):
        out = copy.deepcopy(rows)
        for r in out:
            r["scrapedAt"] = "2026-12-05T15:00:00Z"
        return out

    def test_honest_no_change(self):
        wl = watchlist((mk.author_id(3), "kitdemo_tofu_theo"))
        r = cr.compare(wl, self.run1, self.later(self.run1))
        self.assertEqual(r["verdict"], "no_change")
        self.assertEqual(r["totals"]["unchangedVideos"], 10)
        self.assertIn("No change", cr.render_markdown(r))

    def test_missing_creator_is_incomplete_not_no_change(self):
        wl = watchlist((mk.author_id(3), "kitdemo_tofu_theo"), (mk.author_id(5), "kitdemo_snackbox_eli"))
        run2 = [r for r in self.later(self.run1) if r["creatorId"] != mk.author_id(5)]
        r = cr.compare(wl, self.run1, run2)
        self.assertEqual(r["verdict"], "incomplete")
        self.assertIn("Incomplete", cr.render_markdown(r))

    def test_unavailable_counts_are_not_no_change(self):
        wl = watchlist((mk.author_id(3), "kitdemo_tofu_theo"))
        run2 = self.later(self.run1)
        for row in run2:
            if row["creatorId"] == mk.author_id(3):
                for k in cr.METRICS:
                    row[k] = None
        r = cr.compare(wl, self.run1, run2)
        self.assertEqual(r["verdict"], "unclear")
        self.assertEqual(r["totals"]["notComparableVideos"], 10)

    def test_matches_by_id_not_handle(self):
        r = cr.compare(self.wl, self.run1, self.run2)
        self.assertEqual(r["run2"]["excludedRows"]["handle_on_other_creator_id"], 1)
        eli = next(e for e in r["creators"] if e["handle"] == "kitdemo_snackbox_eli")
        self.assertEqual(eli["status"], "incomplete")
        sam = next(e for e in r["creators"] if e["creatorId"] == mk.author_id(2))
        self.assertEqual(sam["handleNowSeenAs"], ["kitdemo_sheetpan_sammy"])
        self.assertEqual(len(sam["engagementChanges"]), 10)

    def test_new_vs_entered_window_vs_pushed_out(self):
        r = cr.compare(self.wl, self.run1, self.run2)
        pia = next(e for e in r["creators"] if e["handle"] == "kitdemo_pantry_pia")
        self.assertEqual([v["videoId"] for v in pia["newVideos"]], [mk.video_id(1, 13), mk.video_id(1, 14)])
        self.assertEqual(pia["pushedOut"], [mk.video_id(1, 3), mk.video_id(1, 4)])
        mo = next(e for e in r["creators"] if e["handle"] == "kitdemo_mealprep_mo")
        self.assertEqual(mo["enteredWindow"], [mk.video_id(4, 1)])
        self.assertEqual(mo["missingInRun2"], [mk.video_id(4, 8)])
        self.assertEqual(mo["newVideos"], [])

    def test_video_posted_before_run1_is_not_new(self):
        wl = watchlist((mk.author_id(3), "kitdemo_tofu_theo"))
        run1 = [r for r in self.run1 if r["creatorId"] == mk.author_id(3)]
        late = mk.profile_row(3, 50, mk.day(12, 4, 9), mk.base_metrics(3, 50), mk.RUN2_AT, 1)
        r = cr.compare(wl, run1, self.later(run1) + [late])
        e = r["creators"][0]
        self.assertEqual(e["newVideos"], [])
        self.assertEqual(e["postedBeforeRun1ButAbsent"], [mk.video_id(3, 50)])
        self.assertEqual(e["status"], "unclear")

    def test_window_trims_to_newest(self):
        wl = watchlist((mk.author_id(3), "kitdemo_tofu_theo"), videos=4)
        r = cr.compare(wl, self.run1, self.later(self.run1))
        self.assertEqual(r["creators"][0]["unchangedVideos"], 4)
        self.assertEqual(r["run1"]["excludedRows"]["outside_newest_window"], 6)

    def test_conflicting_duplicates_dropped(self):
        wl = watchlist((mk.author_id(3), "kitdemo_tofu_theo"))
        run2 = self.later(self.run1)
        dup = copy.deepcopy(next(r for r in run2 if r["creatorId"] == mk.author_id(3)))
        exact = copy.deepcopy(dup)
        dup["plays"] += 5
        r = cr.compare(wl, self.run1, run2 + [dup])
        self.assertEqual(r["run2"]["excludedRows"]["conflicting_duplicate"], 1)
        self.assertEqual(r["verdict"], "unclear")  # one video left run 2's set
        r2 = cr.compare(wl, self.run1, run2 + [exact])
        self.assertEqual(r2["run2"]["excludedRows"]["duplicate_row"], 1)
        self.assertEqual(r2["verdict"], "no_change")

    def test_numeric_ids_rejected(self):
        wl = watchlist((mk.author_id(3), "kitdemo_tofu_theo"))
        run2 = self.later(self.run1)
        for row in run2:
            if row["creatorId"] == mk.author_id(3):
                row["videoId"] = int(row["videoId"])
        r = cr.compare(wl, self.run1, run2)
        self.assertEqual(r["run2"]["excludedRows"]["video_id_not_string"], 10)
        self.assertEqual(r["verdict"], "incomplete")

    def test_run_order_enforced(self):
        with self.assertRaises(cr.KitError):
            cr.compare(self.wl, self.run2, self.run1)
        r = cr.compare(self.wl, self.run2, self.run1, allow_unordered=True)
        self.assertTrue(r["warnings"])

    def test_bad_watchlist(self):
        for wl in (None, {}, {"creators": []}, watchlist((123, "a")), watchlist(("1", "a"), ("1", "b")),
                   watchlist(("1", "a"), ("2", "a"))):
            with self.assertRaises(cr.KitError):
                cr.compare(wl, self.run1, self.run2)


class Cli(unittest.TestCase):
    def test_errors_are_short_and_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = os.path.join(tmp, "bad.csv")
            with open(bad, "w") as fh:
                fh.write("id,url\n1,2\n")
            p = run_cli("pick", bad, cwd=tmp)
            self.assertEqual(p.returncode, 2)
            self.assertIn("not JSON", p.stderr)
            self.assertNotIn("Traceback", p.stderr)
            p = run_cli("compare", "missing1.json", "missing2.json", cwd=tmp)
            self.assertEqual(p.returncode, 2)
            self.assertNotIn("Traceback", p.stderr)

    def test_jsonl_and_items_wrapper(self):
        rows = load("search_export.json")
        with tempfile.TemporaryDirectory() as tmp:
            jl = os.path.join(tmp, "s.jsonl")
            with open(jl, "w") as fh:
                fh.write("\n".join(json.dumps(r) for r in rows))
            wrapped = os.path.join(tmp, "w.json")
            with open(wrapped, "w") as fh:
                json.dump({"items": rows}, fh)
            self.assertEqual(cr.load_rows(jl), rows)
            self.assertEqual(cr.load_rows(wrapped), rows)

    def test_no_selection_exits_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = run_cli("pick", os.path.join(EX, "search_export.json"), "--min-followers", "999999999", cwd=tmp)
            self.assertEqual(p.returncode, 1)
            self.assertIn("No creator qualified", p.stderr)



# ------------------------------------------------ second-pass regressions

SEARCH = os.path.join(EX, "search_export.json")
RUN1 = os.path.join(EX, "profiles_run1.json")
RUN2 = os.path.join(EX, "profiles_run2.json")
SENTINEL = '{"kept": true}\n'


def dump(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


def sentinels(tmp, *names):
    for n in names:
        with open(os.path.join(tmp, n), "w", encoding="utf-8") as fh:
            fh.write(SENTINEL)


def only(rows, n):
    return [r for r in rows if r.get("creatorId") == mk.author_id(n)]


def restamp(rows, when):
    out = copy.deepcopy(rows)
    for r in out:
        r["scrapedAt"] = when
    return out


def creator_rows(n, handle, scraped, grow_pct=0, count=10, newest=None):
    """Ten rows for creator n under `handle`, scraped at `scraped`."""
    out = []
    for r, (s, t) in enumerate(mk.history(n, count, newest or mk.day(12, 1)), 1):
        m = mk.base_metrics(n, s)
        out.append(mk.profile_row(n, s, t, mk.grow(m, grow_pct) if grow_pct else m, scraped, r, handle=handle))
    return out


class FullExports(unittest.TestCase):
    """Finding 1: projected or wrong exports stop clearly and never overwrite files."""

    def test_pick_rejects_overview_projection(self):
        rows = [{k: v for k, v in r.items() if k not in ("id", "authorId")} for r in load("search_export.json")]
        with self.assertRaises(cr.KitError) as ctx:
            cr.pick(rows, **PICK_KW)
        self.assertIn("All fields", str(ctx.exception))
        self.assertIn("id, authorId", str(ctx.exception))
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "overview.json")
            dump(src, rows)
            sentinels(tmp, "profile_input.json", "watchlist.json", "pick_report.json")
            p = run_cli("pick", src, *PICK_ARGS, cwd=tmp)
            self.assertEqual(p.returncode, 2)
            self.assertIn("All fields", p.stderr)
            for n in ("profile_input.json", "watchlist.json", "pick_report.json"):
                self.assertEqual(read(os.path.join(tmp, n)), SENTINEL, n)

    def test_compare_rejects_table_view_projection(self):
        drop = ("videoId", "creatorId", "isPinned", "sourceType", "scrapedAt")
        run2 = [{k: v for k, v in r.items() if k not in drop} for r in load("profiles_run2.json")]
        wl = json.loads(read(os.path.join(OUT, "watchlist.json")))
        with self.assertRaises(cr.KitError) as ctx:
            cr.compare(wl, load("profiles_run1.json"), run2)
        self.assertIn("All fields", str(ctx.exception))
        self.assertIn("videoId", str(ctx.exception))
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "run2_overview.json")
            dump(src, run2)
            dump(os.path.join(tmp, "watchlist.json"), wl)
            sentinels(tmp, "compare_report.json", "compare_report.md")
            p = run_cli("compare", RUN1, src, cwd=tmp)
            self.assertEqual(p.returncode, 2)
            self.assertIn("run2_overview.json has no videoId", p.stderr)
            for n in ("compare_report.json", "compare_report.md"):
                self.assertEqual(read(os.path.join(tmp, n)), SENTINEL, n)

    def test_missing_metric_column_is_not_a_full_export(self):
        run2 = [{k: v for k, v in r.items() if k != "saves"} for r in load("profiles_run2.json")]
        with self.assertRaises(cr.KitError):
            cr.compare(json.loads(read(os.path.join(OUT, "watchlist.json"))), load("profiles_run1.json"), run2)

    def test_wrong_actor_hints(self):
        with self.assertRaises(cr.KitError) as ctx:
            cr.pick(load("profiles_run1.json"), **PICK_KW)
        self.assertIn("TikTok Scraper export", str(ctx.exception))
        wl = json.loads(read(os.path.join(OUT, "watchlist.json")))
        with self.assertRaises(cr.KitError) as ctx:
            cr.compare(wl, load("profiles_run1.json"), load("search_export.json"))
        self.assertIn("TikTok Search API export", str(ctx.exception))

    def test_empty_exports_write_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = os.path.join(tmp, "empty.json")
            dump(empty, [])
            dump(os.path.join(tmp, "watchlist.json"), json.loads(read(os.path.join(OUT, "watchlist.json"))))
            sentinels(tmp, "profile_input.json", "pick_report.json", "compare_report.json", "compare_report.md")
            p = run_cli("pick", empty, cwd=tmp)
            self.assertEqual(p.returncode, 2)
            self.assertIn("no rows", p.stderr)
            c = run_cli("compare", RUN1, empty, cwd=tmp)
            self.assertEqual(c.returncode, 2)
            for n in ("profile_input.json", "pick_report.json", "compare_report.json", "compare_report.md"):
                self.assertEqual(read(os.path.join(tmp, n)), SENTINEL, n)
            self.assertNotEqual(read(os.path.join(tmp, "watchlist.json")), SENTINEL)

    def test_no_pick_keeps_existing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            sentinels(tmp, "profile_input.json", "watchlist.json", "pick_report.json")
            p = run_cli("pick", SEARCH, "--min-followers", "999999999", cwd=tmp)
            self.assertEqual(p.returncode, 1)
            self.assertIn("Nothing was written", p.stderr)
            for n in ("profile_input.json", "watchlist.json", "pick_report.json"):
                self.assertEqual(read(os.path.join(tmp, n)), SENTINEL, n)

    def test_all_rows_invalid_points_at_full_export(self):
        rows = copy.deepcopy(load("search_export.json"))
        for r in rows:
            r["authorId"] = 5
        _, _, rep = cr.pick(rows, **PICK_KW)
        self.assertEqual(rep["selectedCreators"], 0)
        self.assertTrue(any("All fields" in n for n in rep["notes"]))

    def test_compare_with_nothing_compared_exits_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            dump(os.path.join(tmp, "watchlist.json"), watchlist((mk.author_id(5), "kitdemo_snackbox_eli")))
            c = run_cli("compare", RUN1, RUN2, cwd=tmp)
            self.assertEqual(c.returncode, 1)
            self.assertIn("no creator could be compared", c.stderr)


class Windows(unittest.TestCase):
    """Finding 2: a full newest-N window of new videos is a lower bound, and short runs are not deletions."""

    def setUp(self):
        self.run1, self.run2 = load("profiles_run1.json"), load("profiles_run2.json")

    def test_window_full_of_new_videos_is_at_least(self):
        wl = watchlist((mk.author_id(1), "kitdemo_pantry_pia"), videos=2)
        r = cr.compare(wl, self.run1, self.run2)
        e = r["creators"][0]
        self.assertTrue(e["newVideosAtLeast"])
        self.assertTrue(r["newVideosAtLeast"])
        self.assertEqual(len(e["newVideos"]), 2)
        self.assertEqual(e["missingInRun2"], [])
        self.assertEqual(len(e["pushedOut"]), 2)
        md = cr.render_markdown(r)
        self.assertIn("| at least 2 |", md)
        self.assertIn("at least 2 new", md)
        self.assertTrue(any("at least 2 new videos" in w for w in r["warnings"]))
        r3 = cr.compare(watchlist((mk.author_id(1), "kitdemo_pantry_pia"), videos=3), self.run1, self.run2)
        self.assertFalse(r3["newVideosAtLeast"])
        self.assertEqual(len(r3["creators"][0]["newVideos"]), 2)

    def test_short_run2_is_not_reported_missing(self):
        wl = watchlist((mk.author_id(1), "kitdemo_pantry_pia"), (mk.author_id(3), "kitdemo_tofu_theo"))
        short = []
        for n in (1, 3):
            rows = sorted(only(self.run2, n), key=lambda r: r["postedAt"], reverse=True)
            short += [r for r in rows if not r["isPinned"] and r["url"].endswith(r["videoId"])][:6]
        r = cr.compare(wl, self.run1, short)
        pia, theo = r["creators"]
        self.assertEqual(pia["missingInRun2"], [])
        self.assertEqual(len(pia["notReachedInRun2"]), 6)
        self.assertEqual(pia["status"], "changed")
        self.assertEqual(theo["missingInRun2"], [])
        self.assertEqual(len(theo["notReachedInRun2"]), 4)
        self.assertEqual(theo["status"], "unclear")
        self.assertEqual(r["totals"]["missingInRun2"], 0)
        self.assertIn("run 2 returned 6 of 10 videos", cr.render_markdown(r))

    def test_short_run2_never_gives_no_change(self):
        wl = watchlist((mk.author_id(3), "kitdemo_tofu_theo"))
        run2 = sorted(Compare.later(only(self.run1, 3)), key=lambda r: r["postedAt"], reverse=True)[:6]
        r = cr.compare(wl, self.run1, run2)
        self.assertEqual(r["verdict"], "unclear")


class PartialCounts(unittest.TestCase):
    """Finding 3: any of the five counts missing in either run blocks no_change."""

    def setUp(self):
        self.run1 = only(load("profiles_run1.json"), 3)
        self.wl = watchlist((mk.author_id(3), "kitdemo_tofu_theo"))

    def test_four_counts_missing_is_not_no_change(self):
        run2 = Compare.later(self.run1)
        for row in run2:
            for k in ("plays", "likes", "shares", "saves"):
                row[k] = None
        r = cr.compare(self.wl, self.run1, run2)
        e = r["creators"][0]
        self.assertEqual(e["status"], "unclear")
        self.assertEqual(e["unchangedVideos"], 0)
        self.assertEqual(e["notComparableVideos"], 10)
        self.assertNotEqual(r["verdict"], "no_change")

    def test_each_single_count_missing_in_either_run(self):
        for k in cr.METRICS:
            for side in (1, 2):
                run1, run2 = copy.deepcopy(self.run1), Compare.later(self.run1)
                (run1 if side == 1 else run2)[0][k] = None
                r = cr.compare(self.wl, run1, run2)
                self.assertEqual(r["creators"][0]["notComparableVideos"], 1, (k, side))
                self.assertEqual(r["verdict"], "unclear", (k, side))

    def test_change_with_a_missing_count_is_still_a_change(self):
        run2 = Compare.later(self.run1)
        run2[0]["plays"] = None
        run2[0]["likes"] += 5
        r = cr.compare(self.wl, self.run1, run2)
        c = r["creators"][0]["engagementChanges"][0]
        self.assertEqual(c["delta"], {"likes": 5})
        self.assertEqual(c["countsUnavailable"], ["plays"])
        self.assertEqual(r["verdict"], "changes_found")


class Handles(unittest.TestCase):
    """Finding 4: run 2 proves the owner by creator ID; unsafe handles are left out with a warning."""

    SAM, SAMMY, SAMMY2 = "kitdemo_sheetpan_sam", "kitdemo_sheetpan_sammy", "kitdemo_sheetpan_sammy2"
    R1, R2 = mk.RUN1_AT, mk.RUN2_AT

    def check(self, r):
        profiles = r["nextProfileInput"]["profiles"]
        self.assertEqual(len(profiles), len(set(profiles)))
        self.assertEqual(r["nextProfileInput"]["startUrls"], [])
        return profiles

    def wl(self):
        return watchlist((mk.author_id(2), self.SAM))

    def test_two_step_rename_uses_run2(self):
        r = cr.compare(self.wl(), creator_rows(2, self.SAMMY, self.R1), creator_rows(2, self.SAMMY2, self.R2, 3))
        self.assertEqual(self.check(r), [self.SAMMY2])
        self.assertEqual(r["creators"][0]["handlesSeen"], {"run1": [self.SAMMY], "run2": [self.SAMMY2]})
        self.assertEqual(r["warnings"], [])

    def test_reverted_rename_uses_run2(self):
        r = cr.compare(self.wl(), creator_rows(2, self.SAMMY, self.R1), creator_rows(2, self.SAM, self.R2, 3))
        self.assertEqual(self.check(r), [self.SAM])
        self.assertEqual(r["creators"][0]["handlesSeen"]["run1"], [self.SAMMY])
        self.assertNotIn("handleNowSeenAs", r["creators"][0])

    def test_split_handle_in_run2_is_left_out(self):
        run2 = creator_rows(2, self.SAM, self.R2, 3)
        for row in run2[5:]:
            row["creator"] = self.SAMMY
            row["url"] = row["url"].replace("@%s/" % self.SAM, "@%s/" % self.SAMMY)
        r = cr.compare(self.wl(), creator_rows(2, self.SAM, self.R1), run2)
        self.assertEqual(self.check(r), [])
        self.assertIsNone(r["creators"][0]["nextHandle"])
        self.assertTrue(any("@%s, @%s" % (self.SAM, self.SAMMY) in w for w in r["warnings"]))
        self.assertIn("Left out of the next input", cr.render_markdown(r))

    def test_handle_taken_by_tracked_creator_is_not_reused(self):
        theo = "kitdemo_tofu_theo"
        wl = watchlist((mk.author_id(2), self.SAM), (mk.author_id(3), theo))
        run1 = creator_rows(2, self.SAM, self.R1) + creator_rows(3, theo, self.R1)
        run2 = creator_rows(2, theo, self.R2, 3)  # creator 2 now uses creator 3's old handle; creator 3 is gone
        r = cr.compare(wl, run1, run2)
        self.assertEqual(self.check(r), [theo])
        self.assertEqual([e["nextHandle"] for e in r["creators"]], [theo, None])
        self.assertTrue(any("another creator ID" in w for w in r["warnings"]))

    def test_reassigned_handle_is_left_out(self):
        r = cr.compare(json.loads(read(os.path.join(OUT, "watchlist.json"))),
                       load("profiles_run1.json"), load("profiles_run2.json"))
        self.assertNotIn("kitdemo_snackbox_eli", self.check(r))
        eli = next(e for e in r["creators"] if e["creatorId"] == mk.author_id(5))
        self.assertIsNone(eli["nextHandle"])

    def test_no_run2_rows_keeps_run1_handle(self):
        wl = watchlist((mk.author_id(2), self.SAM), (mk.author_id(3), "kitdemo_tofu_theo"))
        run1 = creator_rows(2, self.SAMMY, self.R1) + creator_rows(3, "kitdemo_tofu_theo", self.R1)
        run2 = creator_rows(3, "kitdemo_tofu_theo", self.R2)
        r = cr.compare(wl, run1, run2)
        self.assertEqual(self.check(r), [self.SAMMY, "kitdemo_tofu_theo"])
        self.assertEqual(r["creators"][0]["nextHandleFrom"], "run 1")

    def test_duplicate_next_handles_are_dropped(self):
        d = {"handles": {"1": {"x"}, "2": {"x"}}, "owners": {}}
        empty = {"handles": {"1": set(), "2": set()}, "owners": {}}
        chosen, _, warnings = cr.next_handles(["1", "2"], {"1": "a", "2": "b"}, d, empty)
        self.assertEqual(chosen, {"1": None, "2": None})
        self.assertEqual(len(warnings), 2)


class ScrapeInput(unittest.TestCase):
    """Finding 5: clear the Console prefill and do not repeat stale run options."""

    def test_inputs_clear_start_urls(self):
        inp = json.loads(read(os.path.join(OUT, "profile_input.json")))
        self.assertEqual(inp["startUrls"], [])
        r = json.loads(read(os.path.join(OUT, "compare_report.json")))
        self.assertEqual(r["nextProfileInput"]["startUrls"], [])

    def test_readme_explains_replacement_and_memory(self):
        text = read(os.path.join(KIT, "README.md"))
        self.assertIn("Replace everything in the JSON input", text)
        self.assertIn("startUrls", text)
        self.assertIn("512 MB", text)
        self.assertNotIn("256 MB", text)
        self.assertNotIn("It matches the", text)


class ScrapeOrder(unittest.TestCase):
    """Finding 6: per-creator scrape order, no backwards deltas, no negative zero, no contradictory headline."""

    def setUp(self):
        self.run1 = only(load("profiles_run1.json"), 1) + only(load("profiles_run1.json"), 3)
        self.wl = watchlist((mk.author_id(1), "kitdemo_pantry_pia"), (mk.author_id(3), "kitdemo_tofu_theo"))

    def overlapping(self, theo_time):
        pia = restamp(only(self.run1, 1), "2026-12-04T16:00:00Z")
        for row in pia:
            if row["plays"] is not None:
                row["plays"] += 100
        theo = restamp(only(self.run1, 3), theo_time)
        for row in theo:
            row["plays"] -= 500  # would be a backwards delta if compared
        return pia + theo

    def test_reversed_creator_is_not_compared(self):
        run2 = self.overlapping("2026-12-04T14:00:00Z")
        with self.assertRaises(cr.KitError):
            cr.compare(self.wl, self.run1, run2)
        r = cr.compare(self.wl, self.run1, run2, allow_unordered=True)
        pia, theo = r["creators"]
        self.assertEqual(pia["status"], "changed")
        self.assertEqual(theo["status"], "incomplete")
        self.assertIn("not after run 1", theo["reason"])
        self.assertNotIn("engagementChanges", theo)
        self.assertGreaterEqual(min(r["engagementDeltaTotals"].values()), 0)
        self.assertEqual(r["runOrder"], "overlapping")
        self.assertIsNone(r["hoursBetweenRuns"])
        md = cr.render_markdown(r)
        self.assertNotIn("-0.0", md)
        self.assertNotIn("hours after", md)

    def test_same_moment_is_not_compared(self):
        r = cr.compare(self.wl, self.run1, copy.deepcopy(self.run1), allow_unordered=True)
        self.assertEqual(r["creatorsCompared"], 0)
        self.assertEqual(r["verdict"], "incomplete")
        with tempfile.TemporaryDirectory() as tmp:
            dump(os.path.join(tmp, "watchlist.json"), self.wl)
            dump(os.path.join(tmp, "a.json"), self.run1)
            c = run_cli("compare", os.path.join(tmp, "a.json"), os.path.join(tmp, "a.json"),
                        "--allow-unordered", cwd=tmp)
            self.assertEqual(c.returncode, 1)

    def test_missing_creator_scrape_time(self):
        run2 = Compare.later(self.run1)
        for row in run2:
            if row["creatorId"] == mk.author_id(3):
                row["scrapedAt"] = None
        r = cr.compare(self.wl, self.run1, run2)
        theo = r["creators"][1]
        self.assertEqual(theo["status"], "incomplete")
        self.assertIn("no scrape time", theo["reason"])

    def test_no_negative_zero_hours(self):
        t = cr.parse_time("2026-12-04T15:00:00Z")
        self.assertEqual(str(cr._hours(t, t - cr.dt.timedelta(seconds=1))), "0.0")
        run2 = restamp(self.run1, "2026-12-04T15:00:30Z")
        r = cr.compare(self.wl, self.run1, run2)
        self.assertEqual(r["hoursBetweenRuns"], 0.0)
        self.assertIn("less than 0.1 hours after", cr.render_markdown(r))

    def test_all_compared_but_unclear_headline(self):
        wl = watchlist((mk.author_id(3), "kitdemo_tofu_theo"), (mk.author_id(4), "kitdemo_mealprep_mo"))
        r = cr.compare(wl, load("profiles_run1.json"), load("profiles_run2.json"))
        self.assertEqual([e["status"] for e in r["creators"]], ["no_change", "unclear"])
        self.assertEqual(r["verdict"], "unclear")
        md = cr.render_markdown(r)
        self.assertIn("**Unclear: every creator was compared", md)
        self.assertNotIn("could not be compared", md)


if __name__ == "__main__":
    unittest.main()
