# Migrate a TikTok workflow

Start with a saved Actor input from [Clockworks](from-clockworks.md) or [Apidojo](from-apidojo.md). The converters run locally with Python 3.9+ or Node.js 18+ and require no additional packages.

```bash
python3 migrations/convert_input.py clockworks input.json --strict
node migrations/convert_input.mjs clockworks input.json --strict
```

Use `-` instead of a file to read standard input. Both converters write just the new input JSON to standard output. The target slug and warnings go to standard error. Paste the JSON into that Actor's input form or use it as the body of a request to [run the Actor](https://docs.apify.com/api/v2/actors-runs-post). No Actor is called during conversion.

| Profile | Source Actor | Target Actor |
| --- | --- | --- |
| `clockworks` | `clockworks/tiktok-scraper` or `clockworks/free-tiktok-scraper` | `deepmine/tiktok-scraper` |
| `clockworks-search` | `clockworks/tiktok-scraper`, keyword videos only | `deepmine/tiktok-search-api` |
| `clockworks-profile` | `clockworks/tiktok-profile-scraper` | `deepmine/tiktok-profile-videos` |
| `clockworks-hashtag` | `clockworks/tiktok-hashtag-scraper` | `deepmine/tiktok-hashtag-videos` |
| `clockworks-video` | `clockworks/tiktok-video-scraper` | `deepmine/tiktok-video-details` |
| `clockworks-comments` | `clockworks/tiktok-comments-scraper` | `deepmine/tiktok-comments-scraper` |
| `apidojo` | `apidojo/tiktok-scraper` | `deepmine/tiktok-scraper` |
| `apidojo-search` | `apidojo/tiktok-scraper`, keywords only | `deepmine/tiktok-search-api` |
| `apidojo-profile` | `apidojo/tiktok-profile-scraper` | `deepmine/tiktok-profile-videos` |
| `apidojo-comments` | `apidojo/tiktok-comments-scraper` | `deepmine/tiktok-comments-scraper` |

Use `--strict` in scripts that should stop when a setting has no equivalent. Omit it to see the closest draft and a warning for each setting to review. Invalid values and inputs with no supported sources fail in both modes. If you omit a per-source limit, most profiles supply a starter value of 20; comment searches by profile default to five videos per profile. The original Actor may have used different defaults.

Compare a small sample before changing a schedule. Check unique post IDs, missing rows, date boundaries, ordering, pinned posts, replies, and your destination's field mappings. Set an Apify run charge cap independently of per-input limits. Use the current Store listing to verify prices for your plan.

Run the offline checks from the repository root:

```bash
python3 -m unittest discover -s tests
node --test tests/workflows.test.mjs
```
