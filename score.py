#!/usr/bin/env python3
"""Recompute each service's result and check every recorded count against outputs.json.

Usage: python3 score.py [data folder]   (default: the 2026-12-18 folder next to this file)

For each benchmark it checks that every service called each of its inputs once, that outputs.json
holds exactly one entry for each (service, input_id) in observations.csv, and that the hits
and total recorded in each observation follow from the values in its output entry. It also
checks that run-costs.csv lists each service with its call count. The YouTube study must hold
exactly the 20 videos listed below. API Tool Calls must have exactly the original 11 and every
other service all 20. It prints each service's calls, failed calls, hits over total, measured
fraction, run cost and cost basis, the estimated cost of each study and of the whole run, then
exits 1 if any check failed. Python 3.8 or later, standard library only, no network.
"""
import csv
import json
import re
import sys
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

SLUGS = (
    "ebay-api",
    "google-maps-api-pricing",
    "google-reviews-api",
    "instagram-api",
    "youtube-transcript-api",
)
SHOWN_ROLES = {"anyapi", "competitor", "reference"}
METRIC = {
    "ebay-api": "matched sold items showing the accepted Best Offer price",
    "google-maps-api-pricing": "searches with the right place first",
    "google-reviews-api": "places with at least one review ID",
    "instagram-api": "handles returning the right profile",
    "youtube-transcript-api": "videos with a transcript in the spoken language",
}
COST_FIELDS = ["service", "calls", "cost_usd", "basis", "uncharged_calls"]
COST_BASES = {"receipt", "usage", "estimate", "free"}
SPOKEN_PHRASES = 2  # two known phrases per video, both must appear
# The 11 videos of the first YouTube run (commit f7f2c57e3f6961e1cbb41c0d1093f2c65f8b960d).
YOUTUBE_ORIGINAL = frozenset({
    "UF8uR6Z6KLc", "J7DzL2_Na80", "Ks-_Mh1QhMc", "aircAruvnKk", "kCc8FmEb1nY", "8S0FDjFBj8o",
    "A1Zb3xFP2ms", "CFcmJu1puLs", "6DXmjKlL0Os", "NPE7i8wuupk", "ldybnuFxdiQ",
})
YOUTUBE_ADDED = frozenset({
    "Yocja_N5s1I", "yv64abAJvEA", "h6fcK_fRYaI", "IDDmrzzB14M", "2igfLjjBuZw", "Wr2YJoQeYsE",
    "t9fP_b8Ebow", "dP_Rl5E9Yg0", "eVGTQerRYbI",
})
# A study's full input set, where the scorer pins it, and services that ran only part of it.
STUDY_INPUTS = {"youtube-transcript-api": YOUTUBE_ORIGINAL | YOUTUBE_ADDED}
PARTIAL = {"youtube-transcript-api": {"API Tool Calls": YOUTUBE_ORIGINAL}}


def count(cell):
    """An empty cell scores as zero; verify() checks where an empty cell is allowed."""
    cell = (cell or "").strip()
    return int(cell) if cell else 0


def is_error(row):
    """A failed call is an HTTP error or an error the service reported with a 200."""
    return int(row["http"]) >= 400 or row["outcome"] == "error"


def stated_test_items(row):
    found = re.search(r"(\d+) single-unit test items", row["detail"])
    return int(found.group(1)) if found else None


def read_observations(folder):
    with open(folder / "observations.csv", newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["role"] in SHOWN_ROLES]


def read_costs(folder, rows):
    """run-costs.csv has one row per service in observations.csv, with the same number of calls."""
    path = folder / "run-costs.csv"
    if not path.exists():
        return {}, [f"{path} is missing"]
    problems, costs = [], {}
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COST_FIELDS:
            return {}, [f"run-costs.csv columns are not {','.join(COST_FIELDS)}"]
        for r in reader:
            where = f"run-costs.csv {r['service']}"
            try:
                calls, cost, uncharged = int(r["calls"]), Decimal(r["cost_usd"]), int(r["uncharged_calls"])
            except (InvalidOperation, ValueError, TypeError):
                problems.append(f"{where}: calls, cost_usd or uncharged_calls is not a number")
                continue
            if r["service"] in costs:
                problems.append(f"{where}: listed twice")
            if not cost.is_finite() or cost < 0 or r["basis"] not in COST_BASES or not 0 <= uncharged <= calls:
                problems.append(f"{where}: negative cost, unknown basis or uncharged_calls outside 0..calls")
            costs[r["service"]] = (calls, cost, r["basis"])
    called = Counter(r["service"] for r in rows)
    problems += [f"run-costs.csv has no row for {s}" for s in called if s not in costs]
    problems += [f"run-costs.csv {s} is not in observations.csv" for s in costs if s not in called]
    problems += [
        f"run-costs.csv {s}: {costs[s][0]} calls, observations.csv has {n}"
        for s, n in called.items() if s in costs and costs[s][0] != n
    ]
    return costs, problems


def read_outputs(folder):
    path = folder / "outputs.json"
    if not path.exists():
        return None, [f"{path} is missing"]
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        return None, ["outputs.json is not a JSON array"]
    problems, outputs = [], {}
    for n, entry in enumerate(data):
        if not isinstance(entry, dict) or set(entry) != {"service", "input_id", "output"}:
            problems.append(f"entry {n} does not have exactly service, input_id and output")
            continue
        if not isinstance(entry["output"], dict):
            problems.append(f"entry {n} output is not an object")
            continue
        key = (entry["service"], entry["input_id"])
        if key in outputs:
            problems.append(f"two entries share {key}")
        outputs.setdefault(key, entry["output"])
    return outputs, problems


def check_coverage(slug, rows, outputs):
    """Every service called each of its inputs once, and outputs.json pairs with observations.csv."""
    problems, seen = [], {}
    for r in rows:
        key = (r["service"], r["input_id"])
        seen[key] = seen.get(key, 0) + 1
    problems += [f"{s} called {i!r} {n} times" for (s, i), n in seen.items() if n > 1]
    inputs = {r["input_id"] for r in rows}
    if slug in STUDY_INPUTS:
        problems += [f"no service called {i!r}" for i in sorted(STUDY_INPUTS[slug] - inputs)]
        problems += [f"{i!r} is not one of the study's inputs" for i in sorted(inputs - STUDY_INPUTS[slug])]
        inputs = STUDY_INPUTS[slug]
    partial = PARTIAL.get(slug, {})
    problems += [f"{s} has no calls" for s in sorted(set(partial) - {r["service"] for r in rows})]
    for service in sorted({r["service"] for r in rows}):
        called = {i for s, i in seen if s == service}
        expected = partial.get(service, inputs)
        problems += [f"{service} has no call for {i!r}" for i in sorted(expected - called)]
        problems += [f"{service} called {i!r}, outside its stated inputs" for i in sorted(called - expected)]
    problems += [f"no output for {k}" for k in sorted(set(seen) - set(outputs))]
    problems += [f"output {k} has no observation" for k in sorted(set(outputs) - set(seen))]
    return problems


def expect_maps(row, o):
    places = o.get("places") or []
    if len(places) != o.get("returned_count", len(places)):
        return None, "returned_count differs from places listed"
    ranks = [n + 1 for n, p in enumerate(places) if p.get("place_id") == row["input_id"]]
    if "expected_place_rank" in o and o["expected_place_rank"] != (ranks[0] if ranks else None):
        return None, "expected_place_rank differs from the place's position"
    return (int(ranks[:1] == [1]), 1), None


def expect_reviews(row, o):
    if "error" in o:
        return ("", ""), None
    returned, with_id, distinct = o["returned_count"], o["with_review_id"], o["distinct_review_ids"]
    if "reviews" in o and len(o["reviews"]) != returned:
        return None, "returned_count differs from reviews listed"
    if not distinct <= with_id <= returned:
        return None, "review ID counts exceed reviews returned"
    # Reviews returned without IDs record no count: unknown, which scores as a miss.
    return ("" if returned and not with_id else str(distinct), ""), None


def expect_instagram(row, o):
    handle = o.get("returned_handle")
    hit = handle is not None and handle.lower() == row["input_id"].lower()
    if handle is not None and o.get("handle_matches") != hit:
        return None, "handle_matches disagrees with returned_handle"
    return (int(hit), 1), None


def expect_youtube(row, o):
    matched = o.get("spoken_phrases_matched", 0)
    if not 0 <= matched <= SPOKEN_PHRASES:
        return None, "spoken_phrases_matched out of range"
    return (int(matched == SPOKEN_PHRASES), 1), None


def ebay_test_set(o):
    """CompsAPI rows with a confirmed accepted offer, one unit, and an asking price it differs from."""
    expected = {
        l["listing_id"]
        for l in o["listings"]
        if l["best_offer_confidence"] == "confirmed" and l["units_sold"] == 1
        and l["asking_price"] is not None and l["price"] != l["asking_price"]
    }
    items = {t["listing_id"]: t for t in o["test_items"]}
    listings = {l["listing_id"]: l for l in o["listings"]}
    problems = []
    if set(items) != expected:
        problems.append("test_items differ from confirmed single-unit rows with a changed price")
    for lid, t in items.items():
        l = listings.get(lid, {})
        if (l.get("price"), l.get("asking_price")) != (t["accepted_price"], t["asking_price"]):
            problems.append(f"test item {lid} prices differ from its listing")
    confirmed = sum(l["best_offer_confidence"] == "confirmed" for l in o["listings"])
    if confirmed != o["confirmed_best_offer_rows"] or len(items) != o["reference_test_items"]:
        problems.append("reference counters differ from its listings")
    return items, problems


def expect_ebay(row, o, tests):
    listings = o["listings"]
    ids = [l["listing_id"] for l in listings]
    if len(ids) != len(set(ids)) or len(ids) != o["returned_count"]:
        return None, "listing IDs repeat or differ from returned_count"
    if any(l["in_reference_test_set"] != (l["listing_id"] in tests) for l in listings):
        return None, "in_reference_test_set disagrees with the reference"
    matched = [l for l in listings if l["listing_id"] in tests]
    items = {m["listing_id"]: m for m in o["matched_items"]}
    if set(items) != {l["listing_id"] for l in matched}:
        return None, "matched_items differ from listings in the test set"
    hits = 0
    for l in matched:
        ref, m = tests[l["listing_id"]], items[l["listing_id"]]
        if (m["reference_asking_price"], m["reference_accepted_price"]) != (ref["asking_price"], ref["accepted_price"]):
            return None, f"{l['listing_id']} reference prices differ from CompsAPI"
        if m["price"] != l["price"] or m.get("accepted_price") != l.get("accepted_price"):
            return None, f"{l['listing_id']} matched item differs from its listing"
        # Pending, missing or null accepted prices are not shown, so they are misses.
        hits += ref["accepted_price"] in (l["price"], l.get("accepted_price"))
    if (o["matched_test_items"], o["accepted_price_shown"]) != (len(matched), hits):
        return None, "output counters differ from its listings"
    return (hits, len(matched)), None


EXPECT = {
    "google-maps-api-pricing": expect_maps,
    "google-reviews-api": expect_reviews,
    "instagram-api": expect_instagram,
    "youtube-transcript-api": expect_youtube,
}


def verify(slug, rows, outputs):
    """Each recorded hits and total follows from its output; failed calls carry an error and no hit."""
    problems, tests = [], {}
    if slug == "ebay-api":
        for r in rows:
            if r["role"] == "reference" and (r["service"], r["input_id"]) in outputs:
                tests[r["input_id"]], found = ebay_test_set(outputs[(r["service"], r["input_id"])])
                problems += [f"{r['service']} {r['input_id']!r}: {p}" for p in found]
                if stated_test_items(r) != len(tests[r["input_id"]]):
                    problems.append(f"{r['service']} {r['input_id']!r}: detail test item count differs")
    for r in rows:
        key = (r["service"], r["input_id"])
        o = outputs.get(key)
        if o is None or r["role"] == "reference":
            continue
        where = f"{r['service']} {r['input_id']!r}"
        if is_error(r) and "error" not in o:
            problems.append(f"{where}: failed call has no error in its output")
        if "error" in o:
            expected, why = (("", "") if slug == "google-reviews-api" else (0, 1)), None
        elif slug == "ebay-api":
            expected, why = expect_ebay(r, o, tests.get(r["input_id"], {}))
        else:
            expected, why = EXPECT[slug](r, o)
        if why:
            problems.append(f"{where}: {why}")
        elif (r["hits"].strip(), r["total"].strip()) != tuple(str(v) for v in expected):
            problems.append(f"{where}: recorded {r['hits']!r}/{r['total']!r}, output gives {expected[0]!r}/{expected[1]!r}")
    return problems


def score(slug, rows):
    """One line per service, in the order services first appear in the file."""
    results = []
    for service in dict.fromkeys(r["service"] for r in rows):
        calls = [r for r in rows if r["service"] == service]
        errors = sum(is_error(r) for r in calls)
        if all(r["role"] == "reference" for r in calls):
            items = sum(stated_test_items(r) or 0 for r in calls)
            results.append((service, "reference", len(calls), errors, None, None, items))
            continue
        if slug == "google-reviews-api":
            hits = sum(1 for r in calls if not is_error(r) and count(r["hits"]) > 0)
            total = len(calls)
        else:
            hits = sum(0 if is_error(r) else count(r["hits"]) for r in calls)
            total = sum(count(r["total"]) for r in calls)
        results.append((service, calls[0]["role"], len(calls), errors, hits, total, None))
    return results


def report(slug, results, costs):
    print(f"\n{slug}  ({METRIC[slug]})")
    print(f"  {'service':<50} {'role':<11} {'calls':>5} {'failed':>6} {'hits/total':>11} {'fraction':>8} {'cost_usd':>10} basis")
    for service, role, calls, errors, hits, total, items in results:
        if items is not None:
            result, fraction = f"{items} test items", ""
        else:
            result = f"{hits}/{total}"
            fraction = f"{hits / total:.3f}" if total else "n/a"
        cost, basis = costs[service][1:] if service in costs else ("", "")
        print(f"  {service:<50} {role:<11} {calls:>5} {errors:>6} {result:>11} {fraction:>8} {cost!s:>10} {basis}")
    total = sum((c for _, c, _ in costs.values()), Decimal(0))
    print(f"  estimated study cost, all bases and the reference included: ${total}")
    return total


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "2026-12-18"
    failed, run_cost = [], Decimal(0)
    for slug in SLUGS:
        folder = root / slug
        rows = read_observations(folder)
        outputs, problems = read_outputs(folder)
        costs, cost_problems = read_costs(folder, rows)
        problems += cost_problems
        if outputs is not None:
            problems += check_coverage(slug, rows, outputs) + verify(slug, rows, outputs)
        failed += [f"{slug}: {p}" for p in problems]
        run_cost += report(slug, score(slug, rows), costs)
    print(f"\nEstimated cost of the whole run, all bases and the reference included: ${run_cost}")
    for problem in failed:
        print(f"CHECK FAILED {problem}")
    if failed:
        return 1
    print("All checks passed. Every service called each of its inputs once, every recorded hits and total matches outputs.json, and run-costs.csv matches each service's calls.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
