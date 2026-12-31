# API benchmarks

On December 18, 2026 (UTC), AnyAPI tested 34 competing products and its own API on 75 inputs. The 1,000 records include five calls to CompsAPI for the eBay reference prices. Each service received each input in its study once, with one exception. API Tool Calls received only the first 11 of the 20 YouTube videos. AnyAPI sells access to the kinds of data compared here.

| Benchmark | What we checked | Inputs | Services | Data |
| --- | --- | --- | --- | --- |
| eBay sold listings | Whether a sold item shows the accepted Best Offer price instead of the asking price | 5 search queries | 9, plus CompsAPI as reference | [providers](2026-12-18/ebay-api/providers.csv), [observations](2026-12-18/ebay-api/observations.csv), [outputs](2026-12-18/ebay-api/outputs.json), [responses](2026-12-18/ebay-api/responses.jsonl), [run costs](2026-12-18/ebay-api/run-costs.csv) |
| Google Maps places | Whether a search by place name puts that place first | 14 places | 13 | [providers](2026-12-18/google-maps-api-pricing/providers.csv), [observations](2026-12-18/google-maps-api-pricing/observations.csv), [outputs](2026-12-18/google-maps-api-pricing/outputs.json), [responses](2026-12-18/google-maps-api-pricing/responses.jsonl), [run costs](2026-12-18/google-maps-api-pricing/run-costs.csv) |
| Google Maps reviews | Whether reviews for a place come back with review IDs | 7 places | 13 | [providers](2026-12-18/google-reviews-api/providers.csv), [observations](2026-12-18/google-reviews-api/observations.csv), [outputs](2026-12-18/google-reviews-api/outputs.json), [responses](2026-12-18/google-reviews-api/responses.jsonl), [run costs](2026-12-18/google-reviews-api/run-costs.csv) |
| Instagram profiles | Whether a handle returns that account, using handles the organization links from its own website | 29 handles | 14 | [providers](2026-12-18/instagram-api/providers.csv), [observations](2026-12-18/instagram-api/observations.csv), [outputs](2026-12-18/instagram-api/outputs.json), [responses](2026-12-18/instagram-api/responses.jsonl), [run costs](2026-12-18/instagram-api/run-costs.csv) |
| YouTube transcripts | Whether the transcript is in the language spoken, checked by two known phrases per video | 20 videos (11 for API Tool Calls) | 14 | [providers](2026-12-18/youtube-transcript-api/providers.csv), [observations](2026-12-18/youtube-transcript-api/observations.csv), [outputs](2026-12-18/youtube-transcript-api/outputs.json), [responses](2026-12-18/youtube-transcript-api/responses.jsonl), [run costs](2026-12-18/youtube-transcript-api/run-costs.csv) |

The YouTube study first ran on 11 videos and was then extended with 9 more verified videos. The data from the first run is at commit [f7f2c57e3f6961e1cbb41c0d1093f2c65f8b960d](https://github.com/getanyapi-com/api-benchmarks/tree/f7f2c57e3f6961e1cbb41c0d1093f2c65f8b960d).

## Read the data

- `observations.csv` records each input, service, access method, timestamp, HTTP status, outcome and score. Where available, `reference_url` links to the page used to check the answer.
- `outputs.json` has one entry per observation. Join on `service` and `input_id` within a study. Each `output` contains selected response fields and measurements. These include language and phrase counts, profile statistics, ordered place results, review ratings and dates, or listing prices. Calls that produced no data carry an error code.
- `responses.jsonl` holds the response body each service returned. Each line has `service`, `input_id` and `response`, in the same order as `observations.csv`. The `response` field contains the parsed JSON body, including HTTP error bodies. For 29 EnrichedNow Instagram jobs and 5 Soldgraph eBay jobs, we saved only the final reply. The files exclude HTTP headers and may differ in whitespace and formatting from the originals.
- `run-costs.csv` lists the cost of running all inputs on each service. See [Run costs](#run-costs).
- `providers.csv` lists published prices, billing units, plan conditions and sources. Coverage differs from the test panel. Some products appear only in one file, and names can vary slightly between files.

The response bodies include public review text, reviewer names, transcript text, profile biographies, business contact details, listing titles and seller information. The string `[redacted]` replaces private account and billing information, request and job IDs, internal routing and diagnostic data, pagination cursors and access parameters in links. Credentials and cached request links are excluded. Some links may have expired.

The derived `outputs.json` files are smaller. They omit credentials, account details, request IDs, individual request charges, reviewer names, review text, profile biographies, transcript text, listing titles and sellers. In `outputs.json` we replaced eBay listing IDs with study IDs such as `L0001`. The same listing has the same ID across services. The eBay arrays there are sorted by study ID, so position has no ranking meaning.

## Check the scores

Run the following command with Python 3.8 or later. It uses only the standard library and runs offline.

```
python3 score.py
```

The script checks for missing or duplicate calls and matches each observation to exactly one output. It checks the recorded counts against the fields in those outputs and prints each service's results and failed calls. For YouTube it checks that the study holds exactly the 20 listed videos, that API Tool Calls has exactly the original 11 and that every other service has all 20. It also checks that `run-costs.csv` lists every service once with its number of calls, and prints each service's cost and basis with the total for each study and the whole run. A failed check returns exit status 1.

| Study | How the score is calculated |
| --- | --- |
| Maps places | Count inputs where the first returned place ID equals the expected ID. |
| Maps reviews | Count places that returned at least one review ID on the first page. Each observation shows the number of distinct IDs. A blank count means the call failed or the service supplied reviews without IDs. Zero means the page was empty. Page sizes vary. |
| Instagram | Count handles that match the returned username, ignoring case. |
| YouTube | Count videos matching both test phrases in the spoken language. A translation can miss both phrases. API Tool Calls is scored out of 11 videos and every other service out of 20. This check uses the recorded phrase counts and does not measure the accuracy of the entire transcript. |
| eBay | Count listings with a displayed or explicit accepted price equal to the reference accepted price, divided by all matched test listings. Searches with no overlap add nothing to either count. |

The first four studies include every input a service received in its denominator. HTTP errors and reported failures with HTTP 200 count as misses. An empty answer or a missing target can also be a miss even if the request succeeded. The script checks the parsed `outputs.json` files and does not read `responses.jsonl`. Material omitted from `outputs.json`, such as transcript text or individual review IDs, can be checked in `responses.jsonl` where the service returned it.

## Prices

Compare the published prices in USD per 1,000 requests across each study. A published price is what a vendor's paid plan or pack charges. It is separate from the run costs below, which are what our own test calls cost on the accounts we already had. Run costs are published only in this dataset.

The price directories reflect public pricing and documentation checked on December 16 and 18, 2026, except for eight Instagram rows checked again on December 22. See each row for the check date. When a rate per 1,000 is available, check the assumptions in that row. Some rates require a larger purchase or full use of a plan. Currencies are shown as published. For YouTube, Instagram and eBay one request returns one transcript, one profile or one sold search, so the directory's rate per 1,000 is a rate per 1,000 requests.

On December 31, 2026, we corrected the prices of eight services in the Instagram directory. The first version used the rate of a smaller plan or pack, which made these services look more expensive than the lowest rate they publish. The new rates are the ones AnyAPI's website has shown since December 22. The benchmark calls, results and run costs did not change. The earlier prices are at commit [1aba9fa2a93310d00c1a7a12993210f1567ca86e](https://github.com/getanyapi-com/api-benchmarks/tree/1aba9fa2a93310d00c1a7a12993210f1567ca86e).

| Service | Earlier USD per 1,000 | Corrected USD per 1,000 |
| --- | ---: | ---: |
| ScrapeCreators | 1.88 | 0.99 |
| Scrappa | 0.30 | 0.20 |
| LurkAPI | 0.93 | 0.59 |
| OmkarCloud | 0.80 | 0.37 |
| SocialTap | 1.45 | 0.75 |
| APIAll (RapidAPI) | 0.495 | 0.3545 |
| Instagram Public Data (RapidAPI) | 0.60 | 0.198 |
| EnrichedNow | 0.145 | 0.0832 |

In the two Maps directories, `usd_per_1000_requests` is the vendor's rate per 1,000 requests, the basis for price sorting and scoring. `request_basis` says how the rate per request was worked out, and `request_plan` names the plan or pack it comes from. A vendor that bills in credits is converted at its credits per request. For example, Serper charges 3 credits per Maps search, and at $0.30 per 1,000 credits that is $0.90 per 1,000 requests. AnyAPI returned 10 reviews per request in this study, so its metered review price uses 10. Other services have different page sizes. See each row for the request and plan assumptions. For SoldComps.io on eBay, the five searches returned 87 sales. The rate uses the average of 17.4 sales per request.

The older Maps columns are kept as historical bulk figures and are no longer used for the comparison: `usd_per_1000_places_entry`, `usd_per_1000_reviews_entry`, `usd_per_1000_reviews_full_use`, `other_unit_usd_per_1000` and `other_unit`. They state a price per 1,000 places or reviews, using the original page sizes in each row, or a rate in the vendor's own unit where we could not establish one per place or review.

AnyAPI's rows link to its catalog. The site reads AnyAPI's price per request from the catalog when the comparison loads.

## Run costs

The 1,000 calls cost an estimated **$0.59** in total. We used existing plans, prepaid balances and free allowances. No new purchases were needed. AnyAPI's 75 calls account for $0.04497 at the customer price recorded in the responses.

| Study | Calls | Estimated cost in USD |
| --- | ---: | ---: |
| [YouTube transcripts](2026-12-18/youtube-transcript-api/run-costs.csv) | 271 | $0.199839 |
| [Instagram profiles](2026-12-18/instagram-api/run-costs.csv) | 406 | $0.187058 |
| [Google Maps places](2026-12-18/google-maps-api-pricing/run-costs.csv) | 182 | $0.109555 |
| [Google Maps reviews](2026-12-18/google-reviews-api/run-costs.csv) | 91 | $0.046258 |
| [eBay sold listings, including CompsAPI](2026-12-18/ebay-api/run-costs.csv) | 50 | $0.045451 |
| **Total** | **1,000** | **$0.588161** |

Each row in `run-costs.csv` names a `service`, its number of `calls` and the combined `cost_usd` for those calls. We rounded each service's subtotal to the nearest millionth of a dollar before adding it to the study total.

| Cost basis (`basis`) | Calls | How we calculated it |
| --- | ---: | --- |
| `receipt` | 133 | We summed the dollar charges the service returned. |
| `usage` | 335 | We multiplied metered usage by our account's unit rate. |
| `estimate` | 241 | We applied the recorded rates to requests, pages or returned items. We assumed each call was billable unless the response or billing terms indicated otherwise. |
| `free` | 291 | The calls used a free allowance and cost $0. |

The `uncharged_calls` column counts waived requests and zero-cost cache hits on paid accounts. It includes two failed Crawl4AI review requests under its billing policy. Free allowances appear separately under `free`.

Estimates assume full use of included plan units. Serper reported 42 units across 14 searches. We priced them at the automatic refill rate because the responses do not identify the prepaid pack. For SocialCrawl we used the study's recorded USD estimate for paid calls on a GBP plan. A different plan, exchange rate or cache history can change the cost of repeating the test. The totals measure usage and exclude the cost of buying an entire subscription. The offline script checks coverage and adds up the figures. It cannot verify private receipts.

## Accounts and settings

The `access` column records how each service was tested. Free plans may behave differently from paid plans. On Instagram, SocialTap's first five calls used a keyless trial and the other 24 used free signup credits. On YouTube, FreeTranscriptAPI ran the first 11 videos anonymously and the 9 added videos on a free account. API Tool Calls ran the first 11 videos anonymously. Its daily limit per IP address stopped further calls, and it offers no free account, so it has no results for the 9 added videos.

## eBay notes

- CompsAPI is the reference and has no score. Its test set for a query is its sales with a confirmed accepted offer, one unit sold, and a known asking price that differs from the accepted price. That gave 126 items across the five queries. Its own accuracy was not tested.
- eBay Sold Listings API (ebaysoldlistingsapi.com) was called on a free plan with `bestOfferPrice=true`. Of its 92 matched items, 17 came back with the accepted price, 54 were still pending, 4 were not available and the rest had no status.
- SoldComps (sold-comps.com) was called on a free plan with `hydrateBoa=true`, which runs only on subscription credits. None of its accepted prices came back filled in.
- Soldgraph, SoldFetch and soldcomps.io were called on free plans with a plain sold search, CompSniper with its default request (no Best Offer setting), OpenWeb Ninja on an existing Basic plan with `show_only=sold_items`, and ScrapeBadger and AnyAPI with API keys.
- Soldgraph answers with HTTP 202 and a job to poll. Those rows are completed calls.
- CompSniper and OpenWeb Ninja had no overlap with the reference set for `macbook pro 14 m2`. The same was true of soldcomps.io for `rolex datejust 36`.

## Limits

The original calls ran from 00:43 to 01:19 UTC. The additional YouTube calls ran from 03:43 to 03:48 UTC. A single attempt per input gives a snapshot. For example, upAPI returned HTTP 503 on every Maps call during the run. Results may differ on another day, on another plan or for other inputs. API Tool Calls covers 11 of the 20 YouTube videos, so its fraction is not directly comparable with the other services. We used YouTube captions as the sole reference for the 9 added videos. For Hindi, Korean and Russian, only automatic captions were available. Some test phrases are single words. The price directories cover a broader selection than the test panel and may omit products.
