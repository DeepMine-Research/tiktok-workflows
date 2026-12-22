# Move an Apidojo TikTok workflow to DeepMine

Choose a profile below and run the [local converter](README.md) on your saved input. The examples show Actor input bodies.

## Mixed input: TikTok Scraper

From [Apidojo TikTok Scraper](https://apify.com/apidojo/tiktok-scraper/input-schema):

```json
{"keywords":["coffee brewing"],"startUrls":[{"url":"https://www.tiktok.com/@nasa"}],"resultsPerPage":15,"sortType":"DATE_POSTED"}
```

To [DeepMine TikTok Scraper](https://apify.com/deepmine/tiktok-scraper/input-schema), profile `apidojo`:

```json
{"searchQueries":["coffee brewing"],"startUrls":["https://www.tiktok.com/@nasa"],"resultsPerInput":15,"sortOrder":"mostRecent"}
```

`postURLs` and `startUrls` merge into one deduplicated `startUrls` list. Use simple URL strings or request-list objects that contain just `url`. The mixed Actor does not accept a total result limit like Apidojo's `maxItems`. For keyword-only jobs, use the Search API profile below. Otherwise set conservative per-source limits and an Apify run charge cap.

## Keyword searches: Search API

From [Apidojo TikTok Scraper](https://apify.com/apidojo/tiktok-scraper/input-schema):

```json
{"keywords":["coffee brewing","espresso tips"],"resultsPerPage":15,"maxItems":25,"sortType":"DATE_POSTED","dateRange":"THIS_WEEK"}
```

To [DeepMine TikTok Search API](https://apify.com/deepmine/tiktok-search-api/input-schema), profile `apidojo-search`:

```json
{"keywords":["coffee brewing","espresso tips"],"maxVideosPerKeyword":15,"maxVideosTotal":25,"sortOrder":"mostRecent","datePosted":"thisWeek"}
```

Use `apidojo` for `MOST_LIKED`, since Search API's `mostViews` is a different measure. `YESTERDAY` has no direct match. Check date boundaries on a small sample. The converter does not map country targeting, place URLs, custom mapping code, or delivery connectors.

## Creator feeds: Profile Videos

From [Apidojo Profile Scraper](https://apify.com/apidojo/tiktok-profile-scraper/input-schema):

```json
{"usernames":["nasa"],"maxPostsPerProfile":15,"profileSorting":"latest","excludePinnedPosts":true}
```

To [DeepMine Profile Videos](https://apify.com/deepmine/tiktok-profile-videos/input-schema), profile `apidojo-profile`:

```json
{"profiles":["nasa"],"maxVideosPerProfile":15,"profileSorting":"latest","excludePinnedPosts":true}
```

Provide handles with `usernames` or profile links with `startUrls`. The converter flags `until` and `since` for review. Set `postedAfter` to your earliest date and `postedBefore` to your latest date. Compare results around those dates and check pinned posts in your target order.

## Comments: Comments Scraper

From [Apidojo Comments Scraper](https://apify.com/apidojo/tiktok-comments-scraper/input-schema):

```json
{"postURLs":["https://www.tiktok.com/@zachking/video/7655004069190192398"],"maxCommentsPerPost":20,"includeReplies":false}
```

To [DeepMine Comments Scraper](https://apify.com/deepmine/tiktok-comments-scraper/input-schema), profile `apidojo-comments`:

```json
{"videos":["https://www.tiktok.com/@zachking/video/7655004069190192398"],"maxCommentsPerVideo":20,"includeReplies":false}
```

If you enable replies, cap them with `maxRepliesPerComment`. Apidojo's `maxCommentsPerPost` counts replies and DeepMine's `maxCommentsPerVideo` counts top-level comments. Set a lower top-level cap if including replies would exceed your budget.

## Reconnect destinations

Move row customizations to your code or to an n8n mapping step. For example, Apidojo's TikTok Scraper uses `postPage`, `views`, and `channel.username`. DeepMine Search API exposes `url`, `plays`, and `author`; Profile Videos uses `videoUrl`, `plays`, and `authorUsername`. Inspect one destination dataset before mapping additional fields. See the [n8n templates](../README.md#import-an-n8n-workflow) for examples with Slack, Sheets, and Notion.

## Compare published prices

USD per 1,000 base results on December 21, 2026. None of these listings showed a start fee. Follow the Store links for current rates.

| Actor | Billable result | Free | Bronze | Silver | Gold |
| --- | --- | ---: | ---: | ---: | ---: |
| [Apidojo TikTok Scraper](https://apify.com/apidojo/tiktok-scraper/pricing) | Dataset item | $0.300 | $0.297 | $0.294 | $0.291 |
| [DeepMine TikTok Scraper](https://apify.com/deepmine/tiktok-scraper/pricing) | Result | $0.17 | $0.17 | $0.16 | $0.15 |
| [DeepMine Search API](https://apify.com/deepmine/tiktok-search-api/pricing) | Keyword video | $0.15 | $0.15 | $0.14 | $0.12 |
| [Apidojo Profile Scraper](https://apify.com/apidojo/tiktok-profile-scraper/pricing) | Dataset item | $0.300 | $0.297 | $0.294 | $0.291 |
| [DeepMine Profile Videos](https://apify.com/deepmine/tiktok-profile-videos/pricing) | Video | $0.099 | $0.099 | $0.089 | $0.089 |
| [Apidojo Comments Scraper](https://apify.com/apidojo/tiktok-comments-scraper/pricing) | Dataset item | $0.300 | $0.297 | $0.291 | $0.279 |
| [DeepMine Comments Scraper](https://apify.com/deepmine/tiktok-comments-scraper/pricing) | Comment or reply | $0.15 | $0.15 | $0.12 | $0.10 |
