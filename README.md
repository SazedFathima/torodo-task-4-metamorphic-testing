# Task 4: Metamorphic Testing of Trip Search

## 1. Five Metamorphic Rules (from `SEARCH-SPEC.md`)
1. **Price cap subset (MR-PRICE, §4.3):** Adding `--max-price P` must return a subset of unfiltered results and every item must have `price <= P`.
2. **Seat floor subset (MR-SEATS, §4.4):** Increasing `--min-seats K` must return a subset of results with `seats_left >= K`.
3. **Bus-type filter subset (MR-BUSTYPE, §4.1):** Filtering by `--bus-type T` must only return results whose legs use `T`, and `total` cannot exceed unfiltered `total`.
4. **Direct-result preservation (MR-CHANGE, §3.5):** Enabling `--allow-change` must never remove or alter any direct result from the base search.
5. **Paging completeness (MR-PAGES, §5.3):** Concatenating all pages (`1..pages`) must equal the full result set with no duplicates or omissions.

## 2. Automated Metamorphic Test Suite (`tests/test_metamorphic.py`)
Create `tests/test_metamorphic.py` (see below). Each test runs at least **20** searches from `timetable/` using `--json` (or `search()` with the same JSON contract) and prints the failing input on mismatch.

## 3. Defect Reports (up to 2)
* **DEF-1 (Overnight change arrival / negative duration, §3.4–3.5):**
  * Command: `python -m sahyatri_search Kochi Madurai 2027-01-12 --allow-change --json`
  * Expected: Overnight second leg (`00:15` after `22:55`) arrives on `2027-01-13T04:50` with positive `duration_min`.
  * Actual: `arrives_at` is `2027-01-12T04:50` and `duration_min` is `-850`.
* **DEF-2 (Check `max_price` / `allow_change` failures from your test run):**
  * Command: `python -m unittest discover -s tests -t .`
  * Record the smallest failing search pair and expected vs. actual JSON output.

## 4. Release Decision (Go / No-Go)
**No-Go for Sankranti peak (13–15 Jan 2027).** A negative trip duration (`-850 min`) and wrong arrival date on connecting buses break passenger planning and sorting. Metamorphic testing does not catch missing trips across the whole timetable, silent data-row drops, or wrong fares when both source and follow-up share the same bug.
