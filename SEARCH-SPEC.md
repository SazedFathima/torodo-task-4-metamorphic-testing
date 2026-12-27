# Sahyatri Coaches (fictional) · Trip search v2 · Functional specification

**Owner:** Search team · **Version:** 2.0 (for release 2.0.0rc1) · **Timetable:** 9 to 20 January 2027

This document says what trip search must do. When this document and the code disagree, **this document wins**. Section numbers (for example "3.4") are stable. Use them in your relation catalogue and defect reports.

## 1. Scope

Trip search answers one question: "Which buses can take me from city A to city B, leaving on date D?" It reads the timetable files, applies the passenger's filters, sorts the results and returns one page of them.

Out of scope for v2: seat maps, boarding points inside a city, return journeys, discounts and coupons, journeys with more than one change of bus.

## 2. The timetable files

The timetable is a folder of six CSV files (UTF-8, comma-separated, one header row). **The order of rows in any file has no meaning.** Trip ids are labels only: their order or numbers mean nothing.

### 2.1 `cities.csv`

`city_id, name, state, aliases`. `name` is the official name. `aliases` lists other accepted names, separated by `;` (it may be empty).

### 2.2 `trips.csv`

`trip_id, service_name, bus_type, runs_on, rating`.

- `bus_type` is one of `AC Sleeper`, `Non-AC Sleeper`, `AC Seater`, `Non-AC Seater`.
- `runs_on` is `daily` or a list of weekdays separated by `;` (for example `Fri;Sat`).
- `rating` is the passengers' average rating, 1.0 to 5.0.

### 2.3 `stops.csv`

`trip_id, seq, city_id, arrive, depart, day`. One row per stop, numbered 1, 2, 3, ... in travel order. A trip never visits the same city twice.

- `arrive` and `depart` are times `HH:MM` in India Standard Time. The first stop has no `arrive`; the last stop has no `depart`.
- `day` is the number of days after the **run date** (2.6) on which the bus is at that stop. Both `arrive` and `depart` of a stop fall on that day.

### 2.4 `leg_fares.csv`

`trip_id, from_seq, to_seq, base_fare`. A **leg** is the part of a trip between two neighbouring stops (`to_seq = from_seq + 1`). `base_fare` is in whole rupees, before any surcharge.

### 2.5 `seats.csv`

`trip_id, run_date, from_seq, seats_free`. Free seats on one leg of one run of a trip. Every run of every trip has one row per leg.

### 2.6 `calendar.csv` and run dates

`date, weekday, searchable, surcharge_pct, note`.

- The **run date** of a trip is the date on which it leaves its **first** stop. A trip runs on a date when that date is in `calendar.csv` and its weekday is allowed by `runs_on`.
- `searchable` = `yes` marks the dates a passenger may search for (11 to 17 January 2027).
- `surcharge_pct` is the price surcharge for rides that **depart** on that date (2.6 and 3.4). In this timetable: 10% on Fridays and Saturdays, 15% on 13, 14 and 15 January (Sankranti peak). The other dates have 0%.

## 3. What a search finds

### 3.1 City names

The origin and destination may be given by official name or by any alias. Matching ignores upper and lower case, spaces at the start and end, and repeated spaces between words. `" bangalore "`, `"BANGALORE"` and `"Bengaluru"` are the same city.

### 3.2 Direct rides

A **ride** is a trip taken from one of its stops (the boarding stop) to a later stop (the alighting stop). A ride matches a search from city A to city B on date D when:

1. the trip stops at A and, later, at B; and
2. the bus **departs A on date D** (local date). The run date of that trip is therefore D minus the `day` of the stop at A, and the trip must run on that run date (2.6).

Example: a trip with run date 10 January leaves its first stop at 21:15. Its third stop has `day` = 1 and `depart` = 00:20, so the bus leaves that stop at 00:20 on **11 January**. A search from the third stop's city on 11 January must list this ride. A search on 10 January must not.

### 3.3 One result per ride

Every matching ride is a separate result, even if two different trips leave the same stop at the same minute with the same bus type. Results are never merged.

### 3.4 Price, seats, times and duration of a ride

- `price` = the sum of the base fares of the legs between the boarding and alighting stop, plus the surcharge of the **date on which the ride departs** (2.6), rounded half up to whole rupees. Example: base Rs 330 on a 15% date gives 379.5, shown as Rs 380.
- `seats_left` = the **smallest** `seats_free` among those legs for that run (you can only sell a seat that is free on every leg you ride).
- `departs_at` = departure from the boarding stop; `arrives_at` = arrival at the alighting stop; both as `YYYY-MM-DDTHH:MM`.
- `duration_min` = minutes from `departs_at` to `arrives_at`.
- `rating` = the trip's rating.

### 3.5 Journeys with one change (only when `allow_change` is true)

A change journey is two rides on two **different** trips: ride 1 from A to a hub city H, then ride 2 from H to B, where H is neither A nor B. It is offered when:

1. ride 1 departs A on date D (as in 3.2);
2. ride 2 departs H **after** ride 1 arrives at H, and the wait (`layover_min`, in minutes) is **at least 45 and at most 240**. Ride 2 may depart on the same date as ride 1 arrives, or the next date;
3. each ride passes the bus type and seat filters (4.1, 4.4).

For a change journey: `price` = price of ride 1 + price of ride 2 (each priced by its own departure date); `seats_left` = the smaller of the two; `rating` = the lower of the two; `departs_at` = ride 1 departure; `arrives_at` = ride 2 arrival; `duration_min` covers the whole journey including the wait; `change_at` = H.

Direct rides are still listed when `allow_change` is true. Turning `allow_change` on never removes or changes a direct result.

## 4. Filters

All filters are optional. With no filters, every matching ride (and change journey, if allowed) with at least one free seat is listed.

### 4.1 `bus_types`

A list of bus types. If not empty, every ride in a result must have one of these bus types (for a change journey: both rides).

### 4.2 `windows`

A list of departure windows. A result is kept if its departure time (for a change journey: ride 1's departure) is inside **any** of the chosen windows.

| Window | From | To (inclusive) |
| --- | --- | --- |
| `early` | 00:00 | 05:59 |
| `morning` | 06:00 | 11:59 |
| `afternoon` | 12:00 | 17:59 |
| `evening` | 18:00 | 20:59 |
| `night` | 21:00 | 23:59 |

The five windows do not overlap and together cover the whole day.

### 4.3 `max_price`

Whole rupees. A result is kept only if its `price` (the price shown to the passenger, including the surcharge; for a change journey the total) is **at most** `max_price`.

### 4.4 `min_seats`

A whole number from 1 to 6 (default 1). A result is kept only if its `seats_left` is at least `min_seats`.

## 5. The response

### 5.1 Fields

`search(query)` returns a dict: `query` (the request after cleaning: official city names, ISO date, defaults filled in), `total` (number of results on all pages together), `page`, `page_size`, `pages`, and `items` (the results on this page).

Each item has `kind` (`direct` or `change`), `trip_ids` (one or two), `from`, `to`, `departs_at`, `arrives_at`, `duration_min`, `price`, `seats_left`, `rating`, `change_at` and `layover_min` (both `null` for direct rides), and `legs`: one entry per ride with `trip_id, service_name, bus_type, from, to, departs_at, arrives_at, price, seats_left`.

### 5.2 Sort orders

`sort` is one of the four orders below (default `departure`). Ties are broken by the next key, then the next.

| `sort` | First key | Then | Then |
| --- | --- | --- | --- |
| `departure` | `departs_at`, earliest first | `price`, lowest first | `trip_ids` joined with `+`, A to Z |
| `price` | `price`, lowest first | `departs_at`, earliest first | `trip_ids` joined with `+`, A to Z |
| `duration` | `duration_min`, shortest first | `departs_at`, earliest first | `trip_ids` joined with `+`, A to Z |
| `rating` | `rating`, highest first | `departs_at`, earliest first | `trip_ids` joined with `+`, A to Z |

### 5.3 Pages

`page_size` is 1 to 50 (default 10); `page` is 1 or more (default 1).

- `pages` = `total` ÷ `page_size`, rounded up (0 when there are no results).
- Page p holds results number (p − 1) × page_size + 1 to p × page_size of the sorted list (the last page may hold fewer).
- A page after the last one returns an empty `items` list. It is not an error.

So reading every page in turn gives the full sorted list exactly once, whatever the page size.

## 6. Refused searches

A refused search raises `SearchError` with a `code`. The checks run in this order and the first one that fails decides the code:

1. `BAD_REQUEST`: an unknown field; `origin`, `destination` or `date` missing; an empty city name; a date that is not `YYYY-MM-DD`; an unknown sort, bus type or window; `max_price` that is not a whole number of 0 or more; `min_seats` outside 1 to 6; `allow_change` not true/false; `page` below 1; `page_size` outside 1 to 50.
2. `UNKNOWN_CITY`: the origin, then the destination, does not match any city (3.1).
3. `SAME_CITY`: origin and destination are the same city.
4. `DATE_OUT_OF_RANGE`: the date is not marked `searchable` in `calendar.csv`.

A search that matches nothing is **not** refused: it returns `total` 0 and no items.

## 7. How to call it

Python (from the repository root):

```python
from sahyatri_search import search, load_timetable, SearchError

result = search({"origin": "Bengaluru", "destination": "Hubballi", "date": "2027-01-14",
                 "sort": "price", "bus_types": ["AC Sleeper"], "windows": ["night"],
                 "max_price": 1500, "min_seats": 2, "allow_change": False, "page": 1, "page_size": 10})

other = load_timetable("path/to/a/followup/timetable")   # same six files, your changes
result2 = search({"origin": "Bengaluru", "destination": "Hubballi", "date": "2027-01-14"}, timetable=other)
```

Command line: `python -m sahyatri_search Bengaluru Hubballi 2027-01-14 --sort price --json`. Run `python -m sahyatri_search --help` for every option.
