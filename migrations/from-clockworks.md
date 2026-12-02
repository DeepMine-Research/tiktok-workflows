# Move a Clockworks TikTok workflow to DeepMine

Use `clockworks` for mixed input, or pick the specialist profile below. The examples are Actor input bodies; use the target Actor on the right side of each section. See [converter usage](README.md).

## Mixed input: TikTok Scraper

From [Clockworks TikTok Scraper](https://apify.com/clockworks/tiktok-scraper/input-schema):

```json
{"searchQueries":["coffee brewing"],"profiles":["nasa"],"resultsPerPage":15,"videoSearchSorting":"MOST_LIKED"}
```

To [DeepMine TikTok Scraper](https://apify.com/deepmine/tiktok-scraper/input-schema), profile `clockworks`:

```json
{"searchQueries":["coffee brewing"],"profiles":["nasa"],"resultsPerInput":15,"sortOrder":"mostLikes"}
```

A `postURLs` list becomes `startUrls`. Profile date fields `oldestPostDateUnified` and `newestPostDate` become `postedAfter` and `postedBefore`. `leastDiggs` becomes `minLikes`. Review `mostDiggs` before setting a maximum since the destination's `maxLikes` includes the boundary. Pinned posts and profile sections apply to profile input. Run related videos, native captions, media downloads, or full comment threads as separate calls to the corresponding Actors.

## Keyword video search: Search API

From [Clockworks TikTok Scraper](https://apify.com/clockworks/tiktok-scraper/input-schema):

```json
{"searchQueries":["coffee brewing"],"resultsPerPage":20,"videoSearchSorting":"LATEST","videoSearchDateFilter":"PAST_WEEK","searchSection":"/video"}
```

To [DeepMine TikTok Search API](https://apify.com/deepmine/tiktok-search-api/input-schema), profile `clockworks-search`:

```json
{"keywords":["coffee brewing"],"maxVideosPerKeyword":20,"sortOrder":"mostRecent","datePosted":"thisWeek"}
```

`MOST_RELEVANT` maps to `relevance`. Search API has no likes sort; use the mixed-input Actor for `MOST_LIKED`. The converter maps named windows to the closest supported labels; verify timestamps if exact cutoffs matter. Use [TikTok User Search](https://apify.com/deepmine/tiktok-user-search/input-schema) for creator searches.

## Creator feeds: Profile Videos

From [Clockworks Profile Scraper](https://apify.com/clockworks/tiktok-profile-scraper/input-schema):

```json
{"profiles":["nasa"],"resultsPerPage":15,"profileScrapeSections":["videos"],"oldestPostDateUnified":"2026-11-01","excludePinnedPosts":true}
```

To [DeepMine Profile Videos](https://apify.com/deepmine/tiktok-profile-videos/input-schema), profile `clockworks-profile`:

```json
{"profiles":["nasa"],"maxVideosPerProfile":15,"profileSections":["videos"],"postedAfter":"2026-11-01","excludePinnedPosts":true}
```

## Hashtag feeds: Hashtag Videos

From [Clockworks Hashtag Scraper](https://apify.com/clockworks/tiktok-hashtag-scraper/input-schema):

```json
{"hashtags":["coffeetok"],"resultsPerPage":20}
```

To [DeepMine Hashtag Videos](https://apify.com/deepmine/tiktok-hashtag-videos/input-schema), profile `clockworks-hashtag`:

```json
{"hashtags":["coffeetok"],"maxVideosPerHashtag":20}
```

## Video lookup: Video Details

From [Clockworks Video Scraper](https://apify.com/clockworks/tiktok-video-scraper/input-schema):

```json
{"postURLs":["https://www.tiktok.com/@zachking/video/7655004069190192398"],"scrapeRelatedVideos":true,"resultsPerPage":5}
```

To [DeepMine Video Details](https://apify.com/deepmine/tiktok-video-details/input-schema), profile `clockworks-video`:

```json
{"videos":["https://www.tiktok.com/@zachking/video/7655004069190192398"],"relatedVideos":5}
```

DeepMine can return up to 30 related videos per input. The conversion warns if it reduces a higher cap.

## Comments and replies: Comments Scraper

From [Clockworks Comments Scraper](https://apify.com/clockworks/tiktok-comments-scraper/input-schema):

```json
{"postURLs":["https://www.tiktok.com/@zachking/video/7655004069190192398"],"topLevelCommentsPerPost":10,"maxRepliesPerComment":2}
```

To [DeepMine Comments Scraper](https://apify.com/deepmine/tiktok-comments-scraper/input-schema), profile `clockworks-comments`:

```json
{"videos":["https://www.tiktok.com/@zachking/video/7655004069190192398"],"maxCommentsPerVideo":10,"includeReplies":true,"maxRepliesPerComment":2}
```

`commentsPerPost` includes replies on Clockworks. With replies on, the converter warns when that cap is present. DeepMine counts top-level comments in `maxCommentsPerVideo` and applies the reply limit to each thread separately. Use the comment's own identifier and link for deduplication and citations.

## Compare published prices

USD per 1,000 base results on December 2, 2026. Follow the Store links for current pricing and add-ons.

| Actor | Billable result | Free | Bronze | Silver | Gold | Start |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [Clockworks TikTok Scraper](https://apify.com/clockworks/tiktok-scraper/pricing) | Post | $3.70 | $3.00 | $2.30 | $1.70 | $0.001 |
| [Clockworks Free TikTok Scraper](https://apify.com/clockworks/free-tiktok-scraper/pricing) | Post | $3.00 | $2.00 | $1.50 | $1.00 | None listed |
| [DeepMine TikTok Scraper](https://apify.com/deepmine/tiktok-scraper/pricing) | Result | $0.28 | $0.25 | $0.22 | $0.19 | None listed |
| [DeepMine TikTok Search API](https://apify.com/deepmine/tiktok-search-api/pricing) | Keyword video | $0.25 | $0.24 | $0.21 | $0.17 | None listed |
| [Clockworks Profile Scraper](https://apify.com/clockworks/tiktok-profile-scraper/pricing) | Video | $3.00 | $2.00 | $1.50 | $1.00 | None listed |
| [DeepMine Profile Videos](https://apify.com/deepmine/tiktok-profile-videos/pricing) | Video | $0.22 | $0.19 | $0.16 | $0.14 | None listed |
| [Clockworks Hashtag Scraper](https://apify.com/clockworks/tiktok-hashtag-scraper/pricing) | Video | $3.00 | $2.00 | $1.50 | $1.00 | None listed |
| [DeepMine Hashtag Videos](https://apify.com/deepmine/tiktok-hashtag-videos/pricing) | Video | $0.35 | $0.29 | $0.25 | $0.22 | None listed |
| [Clockworks Video Scraper](https://apify.com/clockworks/tiktok-video-scraper/pricing) | Video | $3.00 | $2.00 | $1.50 | $1.00 | None listed |
| [DeepMine Video Details](https://apify.com/deepmine/tiktok-video-details/pricing) | Video, including related | $0.22 | $0.19 | $0.16 | $0.14 | None listed |
| [Clockworks Comments Scraper](https://apify.com/clockworks/tiktok-comments-scraper/pricing) | Comment row | $1.25 | $1.00 | $0.75 | $0.50 | None listed |
| [DeepMine Comments Scraper](https://apify.com/deepmine/tiktok-comments-scraper/pricing) | Comment or reply | $0.27 | $0.23 | $0.20 | $0.18 | None listed |

The Clockworks flagship lists a $0.50 minimum **charge cap** and a separate $0.001 start fee. At Bronze, several optional features, including downloads and country selection, list a $0.001 per-event charge; speech transcription lists $0.041 per started minute. DeepMine's [TikTok Transcripts](https://apify.com/deepmine/tiktok-transcripts/pricing) reads native captions at $0.49 per 1,000 delivered results at Bronze. It does not provide speech transcription. [TikTok Video Downloader](https://apify.com/deepmine/tiktok-video-downloader/pricing) charges $1.29 per 1,000 results at Bronze and $0.00130 per stored file when storage is used. Compare like services and verify which events your workflow triggers.
