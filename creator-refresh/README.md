# TikTok creator refresh kit

Find up to five creators in a TikTok search, then track their newest videos across two runs. You get a profile input you can paste and a report of new videos and engagement changes. If nothing moved, the report says so, and it says when it could not check.

It runs on your computer with Python 3.10 or newer and needs nothing else installed. It is tested on Python 3.10, 3.11 and 3.14. It reads exported files only. It never contacts TikTok or Apify.

## The three steps

1. **Search.** Run [TikTok Search API](https://apify.com/deepmine/tiktok-search-api). The [trending videos by topic example](https://apify.com/deepmine/tiktok-search-api/examples/tiktok-search-trending-videos-by-topic) is a good start. Export the dataset as JSON with **All fields**.
2. **Pick creators.** Run `pick` on the export. Open [TikTok Scraper](https://apify.com/deepmine/tiktok-scraper) in Apify Console and switch the input to JSON. Replace everything in the JSON input with `profile_input.json`. Do not merge it into what is there: the form fills `startUrls` with three example links, and any link left in would be scraped and billed. The file sets `startUrls` to an empty list for that reason. It asks for the newest 10 videos of each profile with pinned videos left out. Keep the Actor's default run options, which give 512 MB of memory. Export the run as JSON with **All fields**.
3. **Compare.** Later, run the same input again and export it the same way. Run `compare` on the two exports, oldest first.

The [recent profile videos example](https://apify.com/deepmine/tiktok-scraper/examples/compare-recent-tiktok-profile-videos) shows the same kind of input. If you start from it, set memory to at least 512 MB in its run options, because its saved options can be older than the current build.

**Export with All fields.** The Overview and other table views in Apify Console leave out video IDs, creator IDs, pinned flags and scrape times. The kit needs them, so it stops with an error on such an export and writes nothing.

Run the commands from this folder. Replace `search.json` and the profile file names with your own exports.

```bash
python3 creator_refresh.py pick search.json \
  --posted-after YYYY-MM-DD --posted-before YYYY-MM-DD \
  --min-followers 10000 --max-followers 99999 --min-comments 20

python3 creator_refresh.py compare profiles_run1.json profiles_run2.json
```

Set `--posted-after` and `--posted-before` to the first and last posting dates you want, such as the last 90 days. Both dates are included and read as UTC days. Leave either one out to keep all dates on that side.

`pick` writes `profile_input.json`, `watchlist.json` and `pick_report.json`. If no creator qualifies, it writes nothing, keeps your existing files and exits with code 1. `compare` reads `watchlist.json` and writes `compare_report.json` and `compare_report.md`. It exits with code 1 when no creator could be compared. Use `--help` on either command for every option.

## Try it with the sample files

The `examples` folder holds one invented scenario: a search on two cooking keywords and two profile runs four days apart for the same five creators. Every name, ID and number in it is made up. The sample uses fixed dates that fit its invented videos, so it gives the same result on any day.

```bash
cd examples
python3 ../creator_refresh.py pick search_export.json \
  --posted-after 2026-09-03 --posted-before 2026-12-03 \
  --min-followers 10000 --max-followers 99999 --min-comments 20
python3 ../creator_refresh.py compare profiles_run1.json profiles_run2.json
```

Compare your results with `examples/output`. The sample covers a renamed creator, a creator with no change, one missing from the second run whose old handle now belongs to another account, a deleted video and rows that do not belong.

## How creators are picked

- Each search row must have a video ID and creator ID stored as text, and a video link that agrees with both. Other rows are skipped and counted in `pick_report.json`.
- Your date window and limits apply to each video first. Then videos are grouped by creator ID. A creator whose first row misses your limits can still qualify through a later video.
- Rows with a missing count are skipped when you filter on that count. A missing count is not treated as zero.
- Creators are ranked by qualifying videos, then total comments on them, then top plays. Ties go to the lower creator ID, so the same file always gives the same list. If the last place is decided that way, the report says so.
- A creator who appears under two handles in the same export is left out rather than guessed. The same applies when two creator IDs share one handle.

## How runs are compared

- Videos are matched by video ID and creators by creator ID, never by handle. A row whose handle belongs to a tracked creator but whose creator ID differs is skipped.
- If a tracked creator changed their handle, the report notes it. `nextProfileInput` in `compare_report.json` uses the handle the second run shows for that creator ID. A creator missing from the second run keeps the handle from the first run.
- A handle is left out of `nextProfileInput`, with a warning, when the second run shows it on another creator ID, or one creator under two handles. Scraping it could bill another account. Check those profiles by hand. The handles in `nextProfileInput` are never repeated.
- `nextProfileInput` is a suggestion. The kit never runs, schedules or pays for anything.
- Only each creator's newest 10 videos in each run are compared. A video counts as new only if it was posted after the first run. An older video that moved into the newest 10 is listed separately.
- If all 10 videos in the second run are newer than the first run, the creator posted at least that many. More may have been missed, so the report says "at least" and warns.
- A first-run video counts as missing only if the second run returned older videos and not that one. If the second run returned fewer than 10 videos, older first-run videos are "not reached", not missing.
- A creator gets "no change" only when both runs include them, no new video appeared, and every shared video has all five counts in both runs with none moved. A missing count is never read as unchanged. A creator missing from either run is "incomplete". If videos left the window or counts were missing, the status is "unclear".
- The second export must be scraped after the first. Otherwise `compare` stops. `--allow-unordered` overrides this for exports whose scrape times overlap. Even then, each creator is compared only if the second run scraped them after the first. A creator without a scrape time in either run is "incomplete".

## Cost and limits

- List prices checked December 24, 2026, per 1,000 results: TikTok Search API $0.15 on Free and $0.15 on Starter. TikTok Scraper $0.17 on Free and $0.17 on Starter. Check each Actor page for current prices before you run.
- A 200-video search is about $0.03 on Starter. Five profiles with 10 videos each is 50 videos, about $0.01 per refresh. Neither Actor bills Apify platform usage on top. The Free plan has a monthly credit limit.
- Set a maximum cost per run in Apify before you schedule anything. A start link left in the input adds up to 10 more videos per link to every run.
- TikTok ends most searches after about 200 videos. A strict keyword can return fewer matching creators than five.
- A profile can return fewer than 10 videos if it is private, removed or has posted less. The report then marks that creator incomplete or unclear, unless it has new videos or count changes.
- Counts are what TikTok showed at scrape time. Small differences between runs can come from TikTok, not from real activity.
- The kit reads JSON or JSON Lines exports. Export as JSON, not CSV or Excel.

## Check the kit

Run this from this folder. The tests use only the sample files and never go online.

```bash
python3 -m unittest discover -s tests -v
```
