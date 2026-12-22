# TikTok Workflows

Use DeepMine's TikTok Actors on Apify to collect public posts, track creators, and turn existing captions into cited documents.

- [Run a keyword search in Python or Node.js](#run-a-keyword-search)
- [Convert a Clockworks or Apidojo input](migrations/)
- [Import trend alerts or creator tracking into n8n](#import-an-n8n-workflow)
- [Find creators in a search and track their new videos](#track-creators-from-a-search)
- [Connect an MCP client or use the Claude Code skill](#connect-an-mcp-client)
- [Load transcripts into LangChain or LlamaIndex](#load-transcripts-for-rag)

**All-in prices, checked December 15, 2026** (USD per 1,000 results, no start fees):

| Actor | Use it for | Free | Business |
| --- | --- | ---: | ---: |
| [TikTok Scraper](https://apify.com/deepmine/tiktok-scraper) | Profiles, hashtags, links and searches with transcripts | $0.17 | $0.15 |
| [TikTok Search API](https://apify.com/deepmine/tiktok-search-api) | Keyword and hashtag search at volume | $0.15 | $0.12 |

For comparison, `clockworks/tiktok-scraper` lists $3.70 on Free and $1.70 on Business per 1,000 results, plus a start fee and paid add-ons.

> **Running 100k+ rows a month?** Email [enterprise@preternix.com](mailto:enterprise@preternix.com) for a free 1,000-row side-by-side test and a Business plan cost projection.

## Copy-paste quickstart

Each snippet runs [TikTok Scraper](https://apify.com/deepmine/tiktok-scraper) by its permanent Actor ID, `vWLDh80tLmggRWba3`, which stays the same even if the Actor is renamed. `maxTotalChargeUsd` stops the run at $0.05, well above what this small test costs at the price above.

Copy your `APIFY_TOKEN` from the [Apify integrations settings](https://console.apify.com/settings/integrations) first.

**Python** (`pip install "apify-client>=2.5"`)

```python
import os
from decimal import Decimal

from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])
run = client.actor("vWLDh80tLmggRWba3").call(  # TikTok Scraper
    run_input={
        "hashtags": ["booktok"],
        "resultsPerInput": 10,
    },
    max_total_charge_usd=Decimal("0.05"),
)
if not isinstance(run, dict):  # apify-client 3 returns an object
    run = {"defaultDatasetId": run.default_dataset_id}
for item in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(item)
```

**Node.js or TypeScript** (`npm install apify-client`, save as `quickstart.mjs` or `quickstart.ts`)

```typescript
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: process.env.APIFY_TOKEN });
const run = await client.actor('vWLDh80tLmggRWba3').call( // TikTok Scraper
  {
    hashtags: ['booktok'],
    resultsPerInput: 10,
  },
  { maxTotalChargeUsd: 0.05 },
);
const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.log(items);
```

**cURL** (waits for the run, then prints the dataset as JSON)

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/vWLDh80tLmggRWba3/run-sync-get-dataset-items?maxTotalChargeUsd=0.05" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"hashtags":["booktok"],"resultsPerInput":10}'
```

Ready inputs in [examples/presets](examples/presets), each checked against the Actor's input schema on December 15, 2026:

- [`quickstart.json`](examples/presets/quickstart.json): the input above, 10 videos for one hashtag.
- [`keyword-search-this-month.json`](examples/presets/keyword-search-this-month.json): 25 videos from the last 30 days for one search.
- [`profile-with-subtitles.json`](examples/presets/profile-with-subtitles.json): the 10 latest videos of one creator with subtitles.

The same ID is on the Actor's **API** tab in Apify Console. The name `deepmine/tiktok-scraper` works too (`deepmine~tiktok-scraper` in REST URLs).

## Choose an Actor

Start with Search API for keywords or hashtags. Use TikTok Scraper when a single input mixes source types, such as a profile, a search phrase, and a post URL.

| Actor | Use it for | Starter input fields |
| --- | --- | --- |
| [TikTok Search API](https://apify.com/deepmine/tiktok-search-api/input-schema) | Search posts by keyword or hashtag | `keywords`, `hashtags`, `maxVideosPerKeyword`, `maxVideosTotal` |
| [TikTok Scraper](https://apify.com/deepmine/tiktok-scraper/input-schema) | Collect posts from mixed sources or hashtag feeds | `startUrls`, `profiles`, `hashtags`, `searchQueries`, `resultsPerInput` |
| [TikTok Profile Videos](https://apify.com/deepmine/tiktok-profile-videos/input-schema) | List posts from known creators | `profiles`, `maxVideosPerProfile`, `profileSorting` |
| [TikTok Comments Scraper](https://apify.com/deepmine/tiktok-comments-scraper/input-schema) | Read comments and optional replies | `videos`, `maxCommentsPerVideo`, `includeReplies`, `maxRepliesPerComment` |
| [TikTok Video Details](https://apify.com/deepmine/tiktok-video-details/input-schema) | Look up known posts and optional related videos | `videos`, `relatedVideos` |
| [TikTok Subtitles](https://apify.com/deepmine/tiktok-subtitles/input-schema) | Get native captions as text and timed segments, with optional SRT | `videos`, `language`, `includeSrt` |
| [TikTok Video Downloader](https://apify.com/deepmine/tiktok-video-downloader/input-schema) | Get media links or store video files | `videos`, `profiles`, `quality`, `storeFiles` |
| [TikTok Sound Videos](https://apify.com/deepmine/tiktok-sound-videos/input-schema) | Find posts using a sound | `sounds`, `maxVideosPerSound` |
| [TikTok User Search](https://apify.com/deepmine/tiktok-user-search/input-schema) | Find profiles by keyword | `keywords`, `maxUsersPerKeyword` |
| [TikTok Influencer Search](https://apify.com/deepmine/tiktok-influencer-search/input-schema) | Find creators within a follower range | `keywords`, `minFollowers`, `maxFollowers` |
| [TikTok Followers Scraper](https://apify.com/deepmine/tiktok-followers-scraper/input-schema) | List public followers or following | `profiles`, `listType`, `maxUsersPerProfile` |
| [TikTok Reposts Scraper](https://apify.com/deepmine/tiktok-reposts-scraper/input-schema) | Read a creator's reposts | `profiles`, `maxRepostsPerProfile` |
| [TikTok Video Search](https://apify.com/deepmine/tiktok-video-search/input-schema) | Search posts with optional related keywords | `keywords`, `maxVideosPerKeyword`, `relatedKeywords` |
| [TikTok Email Scraper](https://apify.com/deepmine/tiktok-email-scraper/input-schema) | Find publicly listed creator contact details | `keywords`, `profiles`, `maxCreators` |

Search API returns TikTok post permalinks in `url`. Profile Videos and Subtitles return them in `videoUrl`. Preserve IDs as strings. Media file URLs can expire. Transcript and subtitle results depend on caption tracks TikTok makes available; the Actors do not transcribe speech from the audio.

## Run a keyword search

Set `APIFY_TOKEN` in your local environment or secret manager with an [Apify API token](https://console.apify.com/settings/integrations). In Bash, you can enter it without echoing it or putting it in shell history:

```bash
read -rs APIFY_TOKEN
export APIFY_TOKEN
```

From this repository's root, choose Python 3.9+ or Node.js 18+. Neither example needs extra packages.

```bash
python3 examples/tiktok_search.py
```

```bash
node examples/tiktok-search.mjs
```

Both examples print JSON Lines using [the same input](examples/search-input.json). The sample requests up to 10 posts and sets an Apify charge cap of $0.10. A run can return fewer posts than requested. If the connection times out, check the Apify Runs page before trying again.

## Import an n8n workflow

1. In a current n8n release, create a workflow and choose **Import from File**. Both templates start inactive and include a manual trigger.
2. Create an n8n **Bearer Auth** credential for Apify. Select it on every Actor request node and edit the sample inputs.
3. Configure the destination below. A manual execution can start billable Apify runs and write to your destinations. Test with a private destination before activating the schedule.

### Trend alerts to Slack and Google Sheets

Import [TikTok Trend Alerts](n8n/tiktok-trend-alerts-slack-sheets.json). It searches for keywords and exact hashtags every six hours (UTC). Edit **Search TikTok** to change the terms, and set the play threshold in **Select Viral Videos**. The default looks for 100,000 plays within the results of a past-day search. This is a threshold alert, so it can miss videos outside the result cap or search window.

In **Upsert Videos in Google Sheets**, select a Google Sheets credential and spreadsheet. Create a tab called `TikTok Trends` with these tab-separated headers in cell A1, and format the ID column as plain text before the first run:

```text
video_id	tiktok_url	creator	caption	search_terms	plays	likes	shares	posted_at
```

In **Send Slack Digest**, select a Slack OAuth2 credential with permission to post, select the channel, and invite the Slack app if needed. Sheets updates by `video_id`. The Slack digest includes up to 10 videos per run and skips videos sent in the previous seven days after successful active executions. Manual tests do not persist the alert history. Avoid overlapping runs if duplicate Slack messages would be a problem. The template sets a $0.10 Apify charge cap per run.

### Creator tracking to Notion

Import [TikTok Creator Tracker](n8n/tiktok-creator-tracker-notion.json). It reads the latest posts from selected creators each day at 09:00 UTC, then requests captions for up to 10 distinct posts. Change the handles in **Read Creator Videos**. Add the Notion data source ID in **Build Notion Rows**. Share the source with an integration that can read, insert, and update content. Select its Bearer Auth credential on **Find Existing Notion Page** and **Upsert Notion Page**.

| Notion type | Property names |
| --- | --- |
| Title | `Name` |
| URL | `TikTok URL` |
| Number | `Plays`, `Likes`, `Comments`, `Shares` |
| Text | `Video ID`, `Creator`, `Posted At`, `Caption Status`, `Transcript`, `Language`, `Caption Source` |

The template queries by `Video ID` and updates the matching page or creates one. Run one execution at a time to avoid concurrent inserts. If the caption Actor returns no row for a post, the template writes `Not returned this run` and preserves any transcript already in Notion. Long transcripts are limited to 15,200 characters. Each Actor request has a $0.10 Apify charge cap, or $0.20 across both runs.

## Track creators from a search

Use [the creator refresh kit](creator-refresh/) to pick up to five creators from a TikTok Search API export and get a TikTok Scraper input for their newest videos. Run that input twice, then compare the two exports to see new videos and engagement changes. It works on exported files with Python 3.10 or newer and needs no extra packages.

## Connect an MCP client

[The MCP configuration](mcp/server.json) uses Apify's hosted server with remote HTTP and OAuth. It requests the TikTok tools listed in the config, along with tools to inspect Actor details and read datasets.

- **Claude Code:** Copy `mcp/server.json` to `.mcp.json` at your project root, or merge its `mcpServers` entry into your existing config. Use `/mcp` to connect to Apify. The [Claude Code skill](.claude/skills/preternix-tiktok/SKILL.md) is available in this checkout as `/preternix-tiktok`.
- **Cursor or another OAuth client:** Add the URL to your MCP settings and sign in to Apify when prompted. If your client uses a different config format, copy the URL from the server entry.

Try: “Find up to 10 TikTok posts about coffee brewing. Cite the original post links. List the input and cost limit before running.” For large or repeat jobs, use the API or n8n and set `maxTotalChargeUsd` on each run.

## Load transcripts for RAG

Export the default dataset of [TikTok Subtitles](https://apify.com/deepmine/tiktok-subtitles) as JSON. For a local preview without an Actor run, use [the sample dataset](examples/transcript-sample.json). Use Python 3.10+ in a virtual environment and install the package for your framework.

```bash
python -m pip install 'langchain-core>=1,<2'
python examples/langchain_tiktok.py examples/transcript-sample.json
```

```bash
python -m pip install 'llama-index-core>=0.14,<0.15'
python examples/llamaindex_tiktok.py examples/transcript-sample.json
```

Both scripts print documents as JSON Lines. Import `load_documents(path)` from either script to index the documents. Each valid caption segment becomes a document; plain transcript text is used when no timing is available. Keep `source`, `start_seconds`, and `end_seconds` with retrieved text so answers can cite a post and time range. Rows without usable text and a TikTok permalink are skipped. Reindex a video's documents if its caption track changes.

This kit is [MIT licensed](LICENSE).
