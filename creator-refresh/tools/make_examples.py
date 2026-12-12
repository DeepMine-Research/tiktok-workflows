#!/usr/bin/env python3
"""Regenerate the synthetic example exports in ../examples/.

Every handle, ID, caption and count here is invented. Media links point at the
reserved example.invalid domain. Rows use the full column sets of the current
TikTok Search API and TikTok Scraper exports so the kit is tested on real shapes.

    python3 tools/make_examples.py          # rewrite examples/*.json
    python3 tools/make_examples.py --check  # fail if the files are out of date
"""

import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "examples")

SEARCH_EXPORTED = dt.datetime(2026, 12, 3, 14, 0, tzinfo=dt.timezone.utc)
RUN1_AT = dt.datetime(2026, 12, 4, 15, 0, tzinfo=dt.timezone.utc)
RUN2_AT = dt.datetime(2026, 12, 8, 15, 0, tzinfo=dt.timezone.utc)
KEYWORDS = ("budget meal prep", "high protein snacks")


def ts(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def media(kind, vid):
    return "https://example.invalid/%s/%s" % (kind, vid)


def author_id(n):
    return "69000000000000%05d" % n


def video_id(creator, serial):
    return "75%02d00000000%07d" % (creator, serial)


# n, handle, display name, followers
CREATORS = {
    1: ("kitdemo_pantry_pia", "Pantry Pia (demo)", 48200),
    2: ("kitdemo_sheetpan_sam", "Sheet Pan Sam (demo)", 31500),
    3: ("kitdemo_tofu_theo", "Tofu Theo (demo)", 72900),
    4: ("kitdemo_mealprep_mo", "Meal Prep Mo (demo)", 15300),
    5: ("kitdemo_snackbox_eli", "Snack Box Eli (demo)", 88000),
    6: ("kitdemo_crockpot_cy", "Crock Pot Cy (demo)", 22000),
    7: ("kitdemo_oldies_gus", "Old Videos Gus (demo)", 40000),
    8: ("kitdemo_bigchef_hal", "Big Chef Hal (demo)", 1250000),
    9: ("kitdemo_wok_wren", "Wok Wren (demo)", 54000),
    10: ("kitdemo_ricebowl_rae", "Rice Bowl Rae (demo)", 26000),
    11: ("kitdemo_oats_odin", "Overnight Oats Odin (demo)", 61000),
    12: ("kitdemo_newacct_eli", "Different account (demo)", 900),
}


def search_row(keyword, n, serial, posted, plays, comments, handle=None, aid="auto", url_id=None, followers=None):
    h, name, f = CREATORS[n]
    h = handle or h
    vid = video_id(n, serial)
    likes, shares, saves = plays // 12, plays // 150, plays // 60
    caption = "Synthetic demo video %s for %s #demo #kitdemo" % (serial, keyword)
    return {
        "keyword": keyword, "matchedKeywords": [keyword], "id": vid,
        "url": "https://www.tiktok.com/@%s/video/%s" % (h, url_id or vid),
        "embedUrl": "https://www.tiktok.com/embed/v2/%s" % vid,
        "desc": caption, "shortDesc": caption, "captionLanguage": "en",
        "createdAt": ts(posted), "duration": 30 + serial % 30, "width": 720, "height": 1280, "definition": "720p",
        "cover": media("cover", vid), "dynamicCover": media("dynamic-cover", vid), "videoUrl": media("video", vid),
        "hasCaptions": False, "captionLanguages": [], "isAiGenerated": False,
        "placeName": None, "placeAddress": None, "country": None,
        "authorId": author_id(n) if aid == "auto" else aid, "author": h, "nickname": name, "verified": False,
        "avatar": media("avatar", h), "authorBio": "Synthetic demo account", "authorPrivate": False,
        "followers": f if followers is None else followers, "following": 120, "plays": plays, "likes": likes,
        "comments": comments, "shares": shares, "bookmarks": saves, "reposts": 0,
        "hashtags": ["demo", "kitdemo"], "musicTitle": "Demo Sound", "musicAuthor": "Demo Artist",
        "musicUrl": media("music", "demo-sound"), "soundUrl": media("sound", "demo-sound"), "soundIsOriginal": True,
        "soundAlbum": None, "videoCount": 210, "authorLikes": f * 9, "soundId": "7400000000000000001",
        "repostCount": 0,
        "statsV2": {"playCount": plays, "diggCount": likes, "commentCount": comments, "shareCount": shares,
                    "collectCount": saves, "repostCount": 0},
        "isAd": False, "isSponsored": False, "hasTikTokShopProduct": False, "ttSeller": False,
        "isPhotoPost": False, "photos": [], "aigcDescription": None, "creatorSecUid": "SYNTHETIC-SECUID-%02d" % n,
        "authorAvatarLarge": media("avatar-large", h), "creatorEmail": None, "bioLink": None, "subtitleLinks": [],
        "transcript": None, "transcriptLanguage": None, "transcriptSource": None, "onScreenText": None,
        "relatedSearches": [], "topics": [], "mentions": [], "mentionedUsers": [], "poiId": None,
        "placeCity": None, "poiCategory": None, "soundAudioUrl": media("sound-audio", "demo-sound"),
        "soundIsCommercial": None, "soundIsCopyrighted": False, "soundDurationSeconds": 30,
        "duetAllowed": True, "stitchAllowed": True, "isPinned": False,
    }


def day(m, d, h=18):
    return dt.datetime(2026, m, d, h, 0, tzinfo=dt.timezone.utc)


def build_search():
    k1, k2 = KEYWORDS
    rows = [
        # Creator 1: three qualifying videos, ranks first.
        search_row(k1, 1, 901, day(11, 20), 182000, 640),
        search_row(k1, 1, 902, day(11, 2), 95000, 210),
        search_row(k2, 1, 903, day(10, 14), 61000, 88),
        # Creator 2: the first row fails the comment bar, two later rows qualify.
        # Keeping only the first row per creator before filtering would lose them.
        search_row(k1, 2, 901, day(11, 25), 40000, 12),
        search_row(k1, 2, 902, day(11, 18), 120000, 305),
        search_row(k2, 2, 903, day(10, 30), 77000, 140),
        # Creator 3: two qualifying videos, fewer comments than creator 2.
        search_row(k2, 3, 901, day(11, 28), 230000, 260),
        search_row(k2, 3, 902, day(10, 9), 52000, 61),
        # Creator 4: one video found by both keywords, counted once.
        search_row(k1, 4, 901, day(11, 30), 33000, 190),
        search_row(k2, 4, 901, day(11, 30), 33000, 190),
        # Creators 5 and 6: one qualifying video each, 5 has more comments.
        search_row(k2, 5, 901, day(11, 12), 410000, 520),
        search_row(k1, 6, 901, day(11, 6), 28000, 44),
        # Creator 7: big numbers, but every video is older than the window.
        search_row(k1, 7, 901, day(8, 14), 900000, 4100),
        search_row(k2, 7, 902, day(7, 2), 640000, 2300),
        # Creator 8: above the follower range.
        search_row(k1, 8, 901, day(11, 22), 2400000, 9800),
        # Creator 9: same author ID under two handles in one export. Blocked, not guessed.
        search_row(k1, 9, 901, day(11, 26), 150000, 700),
        search_row(k2, 9, 902, day(11, 10), 98000, 330, handle="kitdemo_wok_wren_eats"),
        # Rows that fail validation and never count.
        search_row(k1, 10, 901, day(11, 21), 300000, 900, aid=int(author_id(10))),   # numeric author ID
        search_row(k2, 10, 902, day(11, 19), 280000, 870, aid=None),                 # missing author ID
        search_row(k1, 11, 901, day(11, 23), 500000, 1200, url_id=video_id(11, 999)),  # URL points at another video
        search_row(k2, 11, 902, day(11, 24), 520000, 1300, handle="kitdemo_oats_odin_x"),
    ]
    # The handle in the last row must disagree with its URL, so rebuild that URL by hand.
    rows[-1]["url"] = "https://www.tiktok.com/@kitdemo_oats_odin/video/%s" % rows[-1]["id"]
    return rows


# ------------------------------------------------------------ profile runs

def size_tier(f):
    return "nano" if f < 10000 else "micro" if f < 100000 else "mid" if f < 1000000 else "mega"


def profile_row(n, serial, posted, metrics, scraped, rank, handle=None, creator_id=None, pinned=False, url_id=None):
    h, name, f = CREATORS[n]
    h = handle or h
    vid = video_id(n, serial)
    caption = "Synthetic demo profile video %d" % serial
    row = {
        "cover": media("cover", vid), "creatorName": name, "caption": caption, "captionSnippet": caption,
        "creator": h, "url": "https://www.tiktok.com/@%s/video/%s" % (h, url_id or vid),
        "creatorVerified": False, "isPinned": pinned, "isAd": False,
    }
    row.update(metrics)
    row.update({
        "reposts": 0, "followers": f, "durationSeconds": 25 + serial % 40, "postedAt": ts(posted), "rank": rank,
        "hashtags": ["demo", "kitdemo"], "mentions": None, "mentionedUsers": None, "music": "Demo Sound",
        "soundUrl": media("sound", "demo-sound"), "videoUrl": media("video", vid),
        "videoExpiresAt": ts(scraped + dt.timedelta(hours=6)), "isPhotoPost": False, "isAiGenerated": False,
        "hasCaptions": False, "captionLanguages": [], "captionLanguage": "en", "onScreenText": None,
        "relatedSearches": None, "topics": None, "country": None, "placeName": None, "placeAddress": None,
        "placeCity": None, "width": 720, "height": 1280, "definition": "720p", "format": "mp4",
        "fileSizeBytes": 2000000 + serial, "creatorAvatar": media("avatar", h), "creatorBio": "Synthetic demo account",
        "creatorFollowing": 120, "creatorLikes": f * 9, "creatorVideos": 210, "creatorPrivate": False,
        "soundAuthor": "Demo Artist", "soundAlbum": None, "soundIsOriginal": True, "soundCover": media("sound-cover", "demo"),
        "creatorSizeTier": size_tier(f), "creatorEmail": None, "soundDurationSeconds": 30,
        "soundAudioUrl": media("sound-audio", "demo-sound"), "soundIsCopyrighted": False, "soundIsCommercial": False,
        "commentsAllowed": True, "duetAllowed": True, "stitchAllowed": True, "videoCodec": "h264",
        "videoBitrate": 900000, "dynamicCover": media("dynamic-cover", vid),
        "embedUrl": "https://www.tiktok.com/embed/v2/%s" % vid, "photos": None, "videoId": vid,
        "creatorId": creator_id or author_id(n), "creatorSecUid": "SYNTHETIC-SECUID-%02d" % n,
        "soundId": "7400000000000000001", "poiId": None, "playlistId": "", "hasTikTokShopProduct": False,
        "subtitleLinks": [], "creatorLikedVideos": 0, "creatorFriends": 40, "ttSeller": False, "isSponsored": False,
        "aigcDescription": None, "creatorBioLink": "", "sourceType": "profile", "sourceInput": h,
        "scrapedAt": ts(scraped), "topComments": [],
    })
    return row


def base_metrics(n, serial):
    plays = 20000 + n * 7000 + serial * 1300
    return {"plays": plays, "likes": plays // 11, "comments": plays // 400, "shares": plays // 160, "saves": plays // 70}


def grow(m, pct):
    return {k: v + (v * pct) // 100 for k, v in m.items()}


def history(n, count, newest):
    """Videos for creator n, newest first, one every two days ending at `newest`."""
    return [(serial, newest - dt.timedelta(days=2 * i, hours=n)) for i, serial in enumerate(range(count, 0, -1))]


def build_runs():
    run1, run2 = [], []
    # Creator 1: two new videos after run 1 push the two oldest out; six shared videos grow.
    hist = history(1, 12, day(12, 3))
    in1 = hist[:10]
    new = [(13, day(12, 6)), (14, day(12, 7))]
    in2 = (new[::-1] + hist)[:10]
    run1.append(profile_row(1, 50, day(9, 1), base_metrics(1, 50), RUN1_AT, 0, pinned=True))  # pinned, ignored
    for r, (s, t) in enumerate(in1, 1):
        run1.append(profile_row(1, s, t, base_metrics(1, s), RUN1_AT, r))
    for r, (s, t) in enumerate(in2, 1):
        m = base_metrics(1, s)
        if s in (13, 14):
            m = {"plays": 15000 * (s - 11), "likes": 1300 * (s - 11), "comments": 40 * (s - 11),
                 "shares": 90 * (s - 11), "saves": 210 * (s - 11)}
        elif s % 4:  # serials divisible by 4 stay flat
            m = grow(m, 4 + s % 5)
        run2.append(profile_row(1, s, t, m, RUN2_AT, r))

    # Creator 2: same creator ID, renamed handle in run 2. Every video gains engagement.
    for r, (s, t) in enumerate(history(2, 10, day(12, 1)), 1):
        run1.append(profile_row(2, s, t, base_metrics(2, s), RUN1_AT, r))
        run2.append(profile_row(2, s, t, grow(base_metrics(2, s), 3), RUN2_AT, r, handle="kitdemo_sheetpan_sammy"))

    # Creator 3: nothing moved. Honest no-change for this creator.
    for r, (s, t) in enumerate(history(3, 10, day(11, 29)), 1):
        run1.append(profile_row(3, s, t, base_metrics(3, s), RUN1_AT, r))
        run2.append(profile_row(3, s, t, base_metrics(3, s), RUN2_AT, r))

    # Creator 4: one video disappeared, so an older video entered the newest-10 window.
    hist = history(4, 11, day(12, 2))
    for r, (s, t) in enumerate(hist[:10], 1):
        run1.append(profile_row(4, s, t, base_metrics(4, s), RUN1_AT, r))
    kept = [x for x in hist if x[0] != 8][:10]
    for r, (s, t) in enumerate(kept, 1):
        run2.append(profile_row(4, s, t, base_metrics(4, s), RUN2_AT, r))

    # Creator 5: present in run 1, no rows in run 2 (for example private or removed).
    for r, (s, t) in enumerate(history(5, 10, day(11, 30)), 1):
        run1.append(profile_row(5, s, t, base_metrics(5, s), RUN1_AT, r))

    # Run 2 rows that must not count.
    run2.append(profile_row(12, 1, day(12, 7), base_metrics(12, 1), RUN2_AT, 1, handle="kitdemo_snackbox_eli"))  # creator 5's old handle, different account
    run2.append(profile_row(6, 1, day(12, 7), base_metrics(6, 1), RUN2_AT, 1))  # creator outside the watchlist
    bad = profile_row(3, 99, day(12, 7), base_metrics(3, 99), RUN2_AT, 11, url_id=video_id(3, 98))  # URL and ID disagree
    run2.append(bad)
    return run1, run2


def outputs():
    run1, run2 = build_runs()
    return {"search_export.json": build_search(), "profiles_run1.json": run1, "profiles_run2.json": run2}


def main():
    check = "--check" in sys.argv[1:]
    stale = []
    for name, rows in outputs().items():
        text = json.dumps(rows, indent=2, ensure_ascii=False) + "\n"
        path = os.path.join(OUT, name)
        if check:
            with open(path, encoding="utf-8") as fh:
                if fh.read() != text:
                    stale.append(name)
        else:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
    if stale:
        sys.stderr.write("Out of date: %s\n" % ", ".join(stale))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
