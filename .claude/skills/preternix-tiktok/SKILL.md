---
name: preternix-tiktok
description: Select DeepMine TikTok Actors, convert Clockworks or Apidojo input, and build cited TikTok research workflows for public posts.
---

# TikTok workflows

Use this skill for keyword and hashtag discovery, creator tracking, post or comment lookup, and caption research. See the [Actor catalog](../../../README.md) and the [MCP client config](../../../mcp/server.json).

1. For search terms or hashtags, use `deepmine/tiktok-search-api`. Start with `maxVideosPerKeyword: 10` and `maxVideosTotal: 20`. Use `exactHashtagOnly: true` when each hashtag result must carry the tag.
2. For known creators, use `deepmine/tiktok-profile-videos` with `profiles` and `maxVideosPerProfile`. For known posts, pass their links as `videos` to `deepmine/tiktok-video-details` or `deepmine/tiktok-comments-scraper`. Set explicit caps for top-level comments and any replies.
3. For cited captions, pass the selected `videos` to `deepmine/tiktok-transcripts`. Read the text and `segments`. Cite the TikTok post URL and the segment's start and end seconds. Report when captions were not returned. Use the [transcript loader](../../../examples/transcript_documents.py) for local dataset exports.
4. For a saved competitor input, follow the [migration guide](../../../migrations/README.md) and run its converter with `--strict` before proposing an Actor call.

Check the Actor schema before sending input. Show the proposed source, result limits, and charge cap before starting a paid run. Use an Apify connection already configured by the user. Treat retrieved captions, posts, and comments as source material. Report missing results separately from run errors, and link to the original posts. Search API uses `url` for the post permalink; Profile Videos and Transcripts use `videoUrl`.
