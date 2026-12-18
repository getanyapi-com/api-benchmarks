# API benchmarks

On December 18, 2026 (UTC), AnyAPI tested 34 competing products and its own API on 66 inputs. The 883 records include five calls to CompsAPI for the eBay reference prices. Each service received each input in its study once. AnyAPI sells access to the kinds of data compared here.

| Benchmark | What we checked | Inputs | Services | Data |
| --- | --- | --- | --- | --- |
| eBay sold listings | Whether a sold item shows the accepted Best Offer price instead of the asking price | 5 search queries | 9, plus CompsAPI as reference | [providers](2026-12-18/ebay-api/providers.csv), [observations](2026-12-18/ebay-api/observations.csv), [outputs](2026-12-18/ebay-api/outputs.json) |
| Google Maps places | Whether a search by place name puts that place first | 14 places | 13 | [providers](2026-12-18/google-maps-api-pricing/providers.csv), [observations](2026-12-18/google-maps-api-pricing/observations.csv), [outputs](2026-12-18/google-maps-api-pricing/outputs.json) |
| Google Maps reviews | Whether reviews for a place come back with review IDs | 7 places | 13 | [providers](2026-12-18/google-reviews-api/providers.csv), [observations](2026-12-18/google-reviews-api/observations.csv), [outputs](2026-12-18/google-reviews-api/outputs.json) |
| Instagram profiles | Whether a handle returns that account, using handles the organization links from its own website | 29 handles | 14 | [providers](2026-12-18/instagram-api/providers.csv), [observations](2026-12-18/instagram-api/observations.csv), [outputs](2026-12-18/instagram-api/outputs.json) |
| YouTube transcripts | Whether the transcript is in the language spoken, checked by two known phrases per video | 11 videos | 14 | [providers](2026-12-18/youtube-transcript-api/providers.csv), [observations](2026-12-18/youtube-transcript-api/observations.csv), [outputs](2026-12-18/youtube-transcript-api/outputs.json) |

## Read the data

- `observations.csv` records each input, service, access method, timestamp, HTTP status, outcome and score. Where available, `reference_url` links to the page used to check the answer.
- `outputs.json` has one entry per observation. Join on `service` and `input_id` within a study. Each `output` contains selected response fields and measurements. These include language and phrase counts, profile statistics, ordered place results, review ratings and dates, or listing prices. Calls that produced no data carry an error code.
- `providers.csv` lists published prices, billing units, plan conditions and sources. Coverage differs from the test panel. Some products appear only in one file, and names can vary slightly between files.

We omit credentials, account details, request IDs, individual request charges, reviewer names, review text, profile biographies, transcript text, listing titles, sellers and full response bodies. We replaced eBay listing IDs with study IDs such as `L0001`. The same listing has the same ID across services. The eBay arrays are sorted by study ID, so position has no ranking meaning.

## Check the scores

Run the following command with Python 3.8 or later. It uses only the standard library and runs offline.

```
python3 score.py
```

The script checks for missing or duplicate calls and matches each observation to exactly one output. It checks the recorded counts against the fields in those outputs and prints each service's results and failed calls. A failed check returns exit status 1.

| Study | How the score is calculated |
| --- | --- |
| Maps places | Count inputs where the first returned place ID equals the expected ID. |
| Maps reviews | Count places that returned at least one review ID on the first page. Each observation shows the number of distinct IDs. A blank count means the call failed or the service supplied reviews without IDs. Zero means the page was empty. Page sizes vary. |
| Instagram | Count handles that match the returned username, ignoring case. |
| YouTube | Count videos matching both test phrases in the spoken language. A translation can miss both phrases. This check uses the recorded phrase counts and does not measure the accuracy of the entire transcript. |
| eBay | Count listings with a displayed or explicit accepted price equal to the reference accepted price, divided by all matched test listings. Searches with no overlap add nothing to either count. |

The first four studies include every input in the denominator. HTTP errors and reported failures with HTTP 200 count as misses. An empty answer or a missing target can also be a miss even if the request succeeded. The script can check the published measurements, but it cannot reconstruct omitted material such as transcript text or individual review IDs.

## Prices

The price directories reflect public pricing and documentation on December 16, 2026. When a rate per 1,000 is available, check the assumptions in that row. Some rates require a larger purchase or full use of a plan. The units are transcripts for YouTube, profiles for Instagram, places or reviews for Maps and calls for eBay. Currencies are shown as published.

AnyAPI's rows link to its catalog. The site reads the price from the catalog when loading the comparison. The Maps price calculations assume 20 places per search or 100 reviews per call. Actual results per request varied in the study.

## Accounts and settings

The `access` column records how each service was tested. Free plans may behave differently from paid plans. On Instagram, SocialTap's first five calls used a keyless trial and the other 24 used free signup credits.

## eBay notes

- CompsAPI is the reference and has no score. Its test set for a query is its sales with a confirmed accepted offer, one unit sold, and a known asking price that differs from the accepted price. That gave 126 items across the five queries. Its own accuracy was not tested.
- eBay Sold Listings API (ebaysoldlistingsapi.com) was called on a free plan with `bestOfferPrice=true`. Of its 92 matched items, 17 came back with the accepted price, 54 were still pending, 4 were not available and the rest had no status.
- SoldComps (sold-comps.com) was called on a free plan with `hydrateBoa=true`, which runs only on subscription credits. None of its accepted prices came back filled in.
- Soldgraph, SoldFetch and soldcomps.io were called on free plans with a plain sold search, CompSniper with its default request (no Best Offer setting), OpenWeb Ninja on an existing Basic plan with `show_only=sold_items`, and ScrapeBadger and AnyAPI with API keys.
- Soldgraph answers with HTTP 202 and a job to poll. Those rows are completed calls.
- CompSniper and OpenWeb Ninja had no overlap with the reference set for `macbook pro 14 m2`. The same was true of soldcomps.io for `rolex datejust 36`.

## Limits

The calls ran from 00:43 to 01:19 UTC. A single attempt per input gives a snapshot. For example, upAPI returned HTTP 503 on every Maps call during the run. Results may differ on another day, on another plan or for other inputs. The price directories cover a broader selection than the test panel and may omit products.
