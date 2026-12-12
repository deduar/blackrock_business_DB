# Blackrock Business Database (BBDB)
## 01 - Discovery & Definition

| | |
|---|---|
| **Status** | Approved for Phase 1 |
| **Version** | 0.2 |
| **Date** | 12 December 2026 |
| **Method** | Double Diamond - first cycle: Discover and Define (reviewed) |
| **Owner** | You |
| **Prepared by** | OpenCode agent |
| **Decisions** | D1-D5 confirmed with the recommended defaults on 12 December 2026 |

> **One-sentence brief:** Build a traceable, de-duplicated, searchable database of businesses trading in Blackrock, Co. Dublin, gathered and cross-checked from multiple reliable sources, with a repeatable pipeline that can later be pointed at other Irish towns.

---

## 1. Executive summary

The request is not "make a list of shops". It is a small **data-engineering and data-quality project**:

1. **Collect** business records from several independent sources.
2. **Keep the raw evidence** - every value must be traceable to the source and URL it came from.
3. **Match and merge** records that describe the same business.
4. **Resolve conflicts** (different phone numbers, old addresses, closed businesses) using explicit rules.
5. **Publish** a clean master database plus a source-level database, searchable by trade/service type.
6. **Make it repeatable** - same pipeline, different town configuration, future refreshes.

The recommended approach is a **local-first Python pipeline** storing data in **SQLite** (or DuckDB), exporting to **Excel, CSV and SQLite**. Google Sheets can be added as a sharing layer. A full Blackrock run is expected to be a few hundred to low thousands of records before de-duplication - the exact size is confirmed in Phase 1.

**The project has completed Define.** The scoping decisions in section 14 are confirmed, so Phase 1 (source access and a 20-business sample) can start.

---

## 2. The request, decoded

| What you said | What it means as a requirement |
|---|---|
| "Comprehensive, accurate database of all businesses trading in Blackrock" | A defined geographic boundary, a defined definition of "business", and a stated coverage target - not an unbounded scrape. |
| "Gathered and cross-checked using multiple reliable sources" | At least two independent sources per important field where possible; source reliability is explicit. |
| "Identify the most accurate details" | Field-level provenance, confidence scoring and a review queue for conflicts. |
| "Use the data for future outreach and searching by trade" | Contact fields are first-class; categories must be normalised and filterable; opt-out handling is required. |
| "Capture all available details" | Name, description, address, phone, email, website, social profiles, opening hours - plus status, coordinates and metadata. |
| "Two clear outputs: source-level database and cleaned master database" | Two linked data products, not two unrelated spreadsheets. Every master value points back to its source observation. |
| "Duplicate, outdated or conflicting details reviewed" | Entity resolution + conflict detection + human review, with history retained. |
| "Easy to search and filter by business type" | A controlled category taxonomy (plumbers, roofers, phone repair, shoe repair, restaurants, retailers...). |
| "Excel or Google Sheets, consistent fields, clear source references" | A fixed schema and a multi-sheet workbook; optional Google Sheets sync. |
| "Accuracy is essential" | Acceptance criteria, QA metrics and a sample audit before delivery. |
| "Suitable for future updates and repeatable for other towns" | Town configuration files, idempotent runs, raw snapshots, changelog, and no hard-coded Blackrock logic. |

---

## 3. Goals and non-goals

### 3.1 Goals

| ID | Goal | Measure of success |
|---|---|---|
| G1 | **Coverage** | All identifiable active businesses in scope are captured, from all enabled sources. |
| G2 | **Traceability** | 100% of non-empty master fields can be traced to a source observation (source, URL, retrieval date). |
| G3 | **Accuracy** | A manual audit sample reaches the precision target in section 9. |
| G4 | **Deduplication** | One master record per business location; chains keep separate branches. |
| G5 | **Searchability** | Filter by category, town, status, contact availability and text search. |
| G6 | **Repeatability** | A new town can be onboarded by configuration + source access, without rewriting the pipeline. |
| G7 | **Maintainability** | A refresh run produces a changelog and never destroys prior evidence. |
| G8 | **Legal & ethical use** | Public business data only; source terms respected; opt-out list supported from day one. |

### 3.2 Non-goals (for this project)

- Not a CRM, outreach automation tool or email-sending platform - it produces the data those tools would use.
- Not a consumer review site or a public web directory (a search UI can be added later).
- Not real-time: it is a versioned snapshot with a refresh process.
- Not a collection of personal consumer data - only business contact information that is publicly published.
- Not a bypass of paywalls, logins, CAPTCHAs or source terms of service.
- Not an attempt to include every dormant company ever registered in the area - the focus is **trading** businesses, with closed ones kept only as history/flags.

---

## 4. Definitions (the "Define" part)

Ambiguous words cause bad databases. These definitions are proposed and must be confirmed.

### 4.1 What is "Blackrock"?

Blackrock is a suburb of Dublin in Dún Laoghaire-Rathdown. Different boundaries give different answers:

| Option | Meaning | Pros | Cons |
|---|---|---|---|
| **A. CSO Electoral Division / official town boundary** *(recommended as primary)* | A polygon from official boundary data | Defensible, repeatable, comparable | May not match how locals see the village |
| **B. Eircode routing key(s)** | Postal area (A94 as a starting point - verify coverage) | How addresses are written; easy to query | Postal areas cross town boundaries; may include neighbouring areas |
| **C. Village centre + radius** | E.g. 1.5 km around Blackrock village centre | Best match for local outreach | Arbitrary radius; boundary edge cases |
| **D. Custom polygon** | You draw or supply the area | Exactly what you want | Needs maintenance; must be stored as GeoJSON |

**Recommendation:** use an official polygon (A) as the stored boundary, record the Eircode (B) and `distance_to_centre_m` for every location, and add the radius flag (C) as an optional "core outreach area". That gives one answer but several useful views. A business outside the polygon but inside the radius can be kept with `in_scope = borderline` instead of discarded.

### 4.2 What counts as a business?

| Include | Exclude | Notes |
|---|---|---|
| Shops, cafés, pubs, restaurants, takeaways | Vacant units | Vacant units may be recorded separately for future use |
| Professional offices (solicitors, accountants, dentists, GPs) | Places of worship | Unless they are also trading entities |
| Trades: plumbers, roofers, electricians, builders | Public-sector offices | e.g. council offices, Garda stations |
| Personal services: hairdressers, phone repair, shoe repair, dry cleaners | Public schools | Private crèches/Montessori are included |
| Hotels, guesthouses, cinemas, gyms | Social clubs | Unless they trade commercially |
| Banks, estate agents, insurance brokers | Residential landlords | |
| Chain branches | Online-only businesses with no Blackrock presence | Each branch is a separate location record |
| Market stalls / temporary traders | Closed/dormant businesses | Kept in history, excluded from master |
| Home-based or mobile service businesses that serve Blackrock | | Included with `premises_type = home_based` or `mobile`, flagged |

**Recommendation:** include physical premises **and** service-area businesses (your plumber/roofer examples often have no shopfront), but flag the premises type so you can filter them in or out. Exclude closed businesses from the master; keep them in a history table with a status flag.

### 4.3 Other definitions

| Term | Proposed definition |
|---|---|
| **Trading / active** | Evidence of activity within the last 12 months: working website/phone, recent Google or social activity, active CRO/statutory registration, recent review. Status values: `active`, `likely_active`, `closed`, `unknown`. |
| **Business entity** | The legal or trading entity (e.g. "Murphy Plumbing Ltd"). |
| **Location / branch** | A physical or service-area operating point. A chain has one entity but many locations. The master is **one row per business-location**. |
| **Duplicate** | Two records describing the same business at the same location (or the same mobile-service business), not two branches of the same brand. |
| **Source observation** | One value for one field, from one source, at one time, with URL and retrieval timestamp. |
| **Master / golden record** | The chosen best value per field, derived from observations by rules + review. It is a *view*, never a destructive overwrite. |
| **Conflict** | Two or more credible observations disagree on a field (e.g. two different phone numbers). |
| **Source-level database** | A long-format table of observations and their provenance - not merely a list of websites. |
| **Accuracy** | Correctness of the master value against reality, tested by sample audit. |
| **Completeness** | Percentage of in-scope records with a value for a field. |
| **Confidence** | A computed score (`high`/`medium`/`low`) based on source reliability, recency and corroboration. |

---

## 5. Users and use cases

| User | Need | Example |
|---|---|---|
| You (primary) | Find businesses by trade and contact them | "Give me all roofers with a phone number" |
| You | Check why a record says what it says | "Where did this email come from?" |
| You | Refresh the database | "Re-run Blackrock for Q2 2027" |
| Future analyst | Repeat in another town | "Onboard Dún Laoghaire with a new config" |
| Future outreach tool | Import clean contacts | CSV/Excel export with consent/status flags |

---

## 6. Requirements

### 6.1 Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-01 | Ingest from at least 4 source types, storing immutable raw snapshots | Must |
| FR-02 | Record field-level provenance (source, URL, timestamp, raw value, confidence) | Must |
| FR-03 | Normalise names, phones, emails, websites, addresses, Eircodes, categories and hours | Must |
| FR-04 | Match/deduplicate records with a review queue for uncertain matches | Must |
| FR-05 | Detect and resolve conflicts with explicit rules and manual override | Must |
| FR-06 | Export master + source-level data to Excel (multi-sheet), CSV and SQLite | Must |
| FR-07 | Search/filter by category, town, status, premises type and text | Must |
| FR-08 | Configure a new town without code changes | Must |
| FR-09 | Incremental refresh with changelog (new / changed / closed) | Should |
| FR-10 | QA report with coverage, duplicate, validity and stale-data metrics | Must |
| FR-11 | Suppression/opt-out list respected by exports | Must |
| FR-12 | Documentation for running, reviewing and extending | Must |
| FR-13 | Optional Google Sheets sync | Could |
| FR-14 | Optional review UI (e.g. Streamlit) | Could |

### 6.2 Data fields

**Required (master):** `business_id`, `name`, `category_primary`, `address`, `town`, `county`, `status`, `confidence`, `first_seen`, `last_seen`.

**Core (best effort):** trading name, legal name, brand, description, Eircode, latitude/longitude, phone(s), email(s), website, social profiles, opening hours, premises type.

**Metadata:** source references per field, chain flag, in-scope flag, distance to centre, verification date, notes, changelog.

The full field dictionary is in Appendix A.

### 6.3 Non-functional requirements

- **Traceable** - no value in the master without an observation behind it.
- **Repeatable** - same inputs produce the same outputs; randomness seeded; runs versioned.
- **Non-destructive** - raw data is append-only; master can be rebuilt.
- **Portable** - runs on a normal laptop; no cloud dependency for the MVP.
- **Configurable** - town boundary, sources, thresholds and output formats live in config.
- **Private by design** - API keys in `.env`, never committed; suppression list separate from the shareable database.
- **Documented** - a short runbook and a data dictionary.

### 6.4 Acceptance criteria (draft)

1. Every master row has at least one source; every non-empty field has provenance.
2. ≥95% of in-scope records have name, address, category and at least one contact channel.
3. Manual audit of 30 random records: ≥90% correct identity, ≥85% correct primary contact.
4. No duplicate pairs in the audit sample.
5. ≥95% of records geocode inside the configured boundary (or are flagged `borderline`).
6. A second town config can be validated and run without code changes.
7. Invalid phone/email rate < 5% before export.
8. Suppression list is applied to every contact export.

---

## 7. Source strategy

### 7.1 Source tiers

Reliability is **field-dependent**; these tiers describe the source overall.

| Tier | Type | Examples | Strength | Weakness |
|---|---|---|---|---|
| **1** | Statutory / regulatory registers | CRO, FSAI, PSI, professional councils, PSRA | Legal existence, licensed categories | Often no trading contact details; registered office may differ from shop |
| **2** | Authoritative address/geodata | Eircode/Geodirectory, CSO boundaries, OSM | Addresses, coordinates, boundaries | Not a business list by itself |
| **3** | First-party business sources | Business website, Google Business Profile, Facebook/Instagram, booking pages | Current contact, hours, services | Stale sites; JS-heavy pages; no email sometimes |
| **4** | Major POI/maps/directories | Google Maps/Places, OpenStreetMap, Foursquare, Golden Pages, Yelp, TripAdvisor | Discovery, phones, hours, categories | Duplicates, closed entries, uneven coverage, licence limits |
| **5** | Aggregators / scraped listings | Trade marketplaces, directory scrapers | Fills gaps | Lowest trust; corroboration only |

### 7.2 Candidate source catalogue

| Source | What it gives | Access | Cost | Reliability | Notes |
|---|---|---|---|---|---|
| **CRO** (Companies Registration Office) | Company names/numbers, business names, status, registered address | Public search / bulk data | Free-ish | 1 | Registered office ≠ trading address; filter by town/address |
| **FSAI** food business register | Food businesses: restaurants, cafés, pubs serving food, takeaways, producers | Public register / bulk data | Free | 1 | Strong for food categories; no full contact data |
| **PSI** pharmacy register | Pharmacies | Public register | Free | 1 | Small but precise |
| **Law Society / Dental Council / Medical Council / Veterinary Council / PSRA** | Solicitors, dentists, doctors, vets, estate agents | Public registers/directories | Free | 1 | Category-specific |
| **Dún Laoghaire-Rathdown County Council** | Planning, licences, casual trading, rates context | Public records / FOI where needed | Free | 2 | Not a business list; useful validation |
| **Eircode / Geodirectory** | Address points, Eircodes, coordinates | Licensed product | Paid licence | 2 | Best address source; check licence terms |
| **CSO** | Electoral division and census boundaries | Open data | Free | 2 | Defines the boundary polygon |
| **OpenStreetMap** | POIs, names, addresses, opening hours, tags | Overpass API / exports | Free (ODbL) | 4 | Open licence; variable completeness; requires attribution |
| **Google Maps / Places** | Names, phones, websites, hours, categories, status | Places API | Paid per request (credits available) | 4 | Excellent coverage; strict caching/storage terms - see section 10 |
| **Foursquare / HERE / TomTom** | POI data | Commercial API | Paid | 4 | Alternative to Google; check licence |
| **Golden Pages** | Irish business directory listings | Website | Free | 4 | Useful for trades and traditional businesses |
| **Yelp / TripAdvisor** | Hospitality and services reviews | API / website | Free-ish | 4 | Good for restaurants/hotels; patchy elsewhere |
| **Facebook / Instagram / LinkedIn** | First-party contact, hours, posts | Public pages / limited APIs | Free | 3 | Manual/JS scraping; respect terms |
| **Business websites** | Everything, especially email | Crawl | Free | 3 | Most authoritative for contacts, often stale |
| **Local business associations / chamber / village websites / market operator** | Member lists, events | Website/contact | Free | 3-4 | Good discovery seed for local independents |
| **Trade marketplaces** (e.g. Tradesmen.ie, MyBuilder, Onlinetradesmen) | Trades and service businesses | Website | Free-ish | 5 | Corroboration only; verify on first-party |

### 7.3 Cross-checking rules

Proposed field-level precedence (highest first):

| Field | 1st | 2nd | 3rd | Rule |
|---|---|---|---|---|
| Legal name | CRO/statutory | First-party | Directory | Trading name may differ |
| Trading name | First-party signage/website | Google | OSM | Keep legal name separately |
| Address | Eircode/Geodirectory | Statutory register | First-party | Store Eircode + coordinates |
| Phone | First-party website | Google | OSM/directory | Normalise to E.164 |
| Email | First-party website | Social page | Directory | Only publicly published emails |
| Website | First-party/Google | OSM | Directory | Verify domain resolves |
| Opening hours | First-party | Google | Social | Store retrieval date; flag conflicts |
| Category | Regulator | Manual review | Google types | Map to the controlled taxonomy |
| Status | Recent first-party activity | CRO status | Google "closed" flag | Never close on one weak signal |

**Corroboration rule (draft):**

- Identity/address/category: at least **2 independent sources**, or 1 statutory + 1 other.
- Phone/website: first-party **or** 2 independent directories.
- Email/social: first-party only, or a directory with a captured source URL.
- Single-source values are allowed but flagged `confidence = medium/low` and can be exported with a filter.

---

## 8. Data model

### 8.1 Conceptual flow

```
Source registry
      │
      ▼
Raw records (immutable snapshots) ──► Observations (field-level values)
                                             │
                                             ▼
                                   Entity matching / clustering
                                             │
                                             ▼
                        Business + Location + Contact + Hours + Category
                                             │
                              ┌──────────────┴──────────────┐
                              ▼                             ▼
                     Field provenance               Conflicts / review queue
                              │                             │
                              └──────────────┬──────────────┘
                                             ▼
                                   Master (golden) record
                                             │
                                             ▼
                                Excel / CSV / SQLite exports
```

### 8.2 Tables

| Table | Purpose | Key fields |
|---|---|---|
| `source_registry` | One row per source | source_id, name, type, url, licence, tier, access, refresh cadence |
| `ingest_run` | One row per execution | run_id, source_id, started_at, finished_at, status, params, raw_path |
| `raw_record` | Raw payload, never edited | raw_id, run_id, source_key, url, fetched_at, payload, checksum |
| `observation` | Normalised candidate value for a field | observation_id, raw_id, entity_id, field, raw_value, norm_value, observed_at |
| `business` | Entity-level identity | business_id, canonical_name, legal_name, brand, status, primary_category, confidence |
| `location` | Branch/premises | location_id, business_id, address lines, eircode, lat, lon, premises_type, in_boundary, distance_m |
| `contact` | Phones, emails, web, social | contact_id, business_id, type, value, normalised, label, is_primary, verified_at |
| `opening_hours` | Structured hours per day | hours_id, location_id, day, opens, closes, closed, observation_id |
| `category` | Taxonomy assignments | business_id, code, label, taxonomy, is_primary |
| `match_candidate` | Possible duplicate pairs | a_id, b_id, score, match_keys, status, reviewer |
| `conflict` | Field disagreements | conflict_id, entity_id, field, observation_ids, severity, status, resolution |
| `field_provenance` | Decision record per master field | entity_id, field, chosen_observation_id, alternatives, confidence, decided_by, decided_at |
| `review_queue` | Human work items | item_id, entity_id, reason, priority, status, assignee |
| `changelog` | What changed between runs | change_id, entity_id, field, old, new, source, changed_at |
| `suppression_list` | Opt-outs, kept out of shared exports | type, value, reason, added_at |

### 8.3 Field-level provenance example

A phone number in the master would have a trail like:

| field | chosen value | source | source_url | retrieved_at | confidence | alternatives |
|---|---|---|---|---|---|---|
| phone_primary | +353 1 555 1234 | Business website | https://example.ie/contact | 2026-12-01 | high | Google: +353 1 555 9999 (older, 2024) |

### 8.4 Matching / deduplication

**Normalisation first:** lowercase, strip punctuation, remove legal suffixes (`Ltd`, `Limited`, `T/A`), normalise phones to E.164 (`+353...`), reduce domains (`www.` removed, lowercase), parse addresses, extract Eircode.

**Blocking keys** (only compare records that share at least one):

- Same Eircode or same street + house number.
- Same normalised phone.
- Same website domain.
- Name similarity ≥ threshold **and** distance ≤ 150 m.

**Scoring:** weighted combination of name similarity (RapidFuzz token-set/Jaro-Winkler), phone match, domain match, address similarity, geo distance, category overlap.

**Decision bands (proposed):**

| Score | Action |
|---|---|
| ≥ 0.90 | Auto-match (still logged) |
| 0.70 - 0.90 | Human review |
| < 0.70 | Separate records |

**Guardrails:**

- Never merge two branches of a chain on name alone (same brand, different location).
- Never merge on a shared phone if it is a head-office number unless address/name also agree.
- A merge must be reversible; store the match decision.
- A business may have multiple locations; location is always part of the cluster key for premises-based businesses.

### 8.5 Conflict resolution

For each field, rank candidate observations:

```
score = source_weight(field, source)
      × recency_decay(observed_at)
      × corroboration_bonus(independent sources agreeing)
      × completeness_penalty(missing context)
```

Rules:

1. A statutory source wins on legal identity; first-party wins on contact details.
2. Newer beats older when the source tiers are equal.
3. Two independent sources agreeing beat one higher-tier source, except for statutory identity fields.
4. If the top two candidates are within 0.10, send to review.
5. High-stakes conflicts (phone, address, open/closed) always get a review item.
6. Never delete the losing observation; it remains in provenance with status `rejected` or `superseded`.

---

## 9. Quality assurance

| Metric | Target | How measured |
|---|---|---|
| Provenance completeness | 100% | Every non-empty master field has an observation |
| Core-field completeness | ≥95% | Name, address, category, one contact |
| Duplicate rate | <2% | Manual audit of a random sample |
| Identity precision | ≥90% | 30-record audit against website/phone |
| Contact precision | ≥85% | Same audit |
| Geocode in boundary | ≥95% | Point-in-polygon test |
| Phone validity | ≥95% | E.164 + Irish format check |
| Email validity | ≥90% | Syntax + domain MX (where applicable) |
| Stale records (>12 months) | Reported, not hidden | `last_verified` field |
| Conflict backlog | Reviewed weekly | Review queue counts |

**Audit method:** random sample, stratified by category (e.g. 30 records for the first run), checked by visiting the website or calling the business. Record the result in an audit sheet so accuracy claims are reproducible.

---

## 10. Privacy, legal and ethical constraints

This section is not legal advice; it flags what must be decided with a professional.

### 10.1 GDPR

- Business contact data can still be **personal data** when it identifies a sole trader or an individual (e.g. `john@...`).
- Use a documented **legitimate interest** basis for B2B data collection, or another lawful basis.
- Keep a record of processing, a privacy notice, and a retention period.
- Honor access, correction and deletion requests.
- Minimise: collect only what is needed for outreach/search.
- Home-based businesses: store a home address only if it is publicly advertised; otherwise keep an area or service radius, never a private home address.

### 10.2 Electronic marketing (Ireland)

- The ePrivacy Regulations (S.I. 336/2011, as amended) and GDPR govern marketing by email/phone.
- Rules differ for **corporate subscribers** vs **individuals/sole traders**; consent or the "soft opt-in" may apply.
- Always include an opt-out and maintain a **suppression list**.
- Do not use the database for mass unsolicited email without legal review.
- Phone numbers on the National Directory Database (NDD) opt-out register must be respected for marketing calls.

### 10.3 Source terms

| Source | Constraint to respect |
|---|---|
| Google Maps/Places | Terms restrict caching/storing of content beyond place IDs; verify current terms before building a durable copy. Prefer live verification or place_id-only storage. |
| OpenStreetMap | ODbL 1.0: attribution ("© OpenStreetMap contributors") and share-alike obligations for derived data. |
| Foursquare / commercial POIs | Licence-specific; do not redistribute beyond the licence. |
| Business websites | Respect robots.txt, rate limits and copyright; store facts, not wholesale page copies. |
| Directories (Golden Pages, Yelp, TripAdvisor) | Terms of use may prohibit scraping/redistribution; check each one. |
| Facebook/Instagram/LinkedIn | Platform terms apply; no bypassing logins or protections. |

**Policy:** if a source's terms conflict with the project's storage needs, use it for discovery/verification only, or replace it with an open alternative. Document the decision.

### 10.4 Retention

Raw snapshots may be kept for reproducibility; the shareable master should carry only current business data, with a retention policy for closed/out-of-scope records.

---

## 11. Architecture & deployment

### 11.1 Pipeline stages

1. **Configure** - town YAML, boundary, taxonomy, source settings.
2. **Ingest** - API/file/scrape per source → raw snapshot + run metadata.
3. **Normalise** - parse fields, standardise phones/emails/addresses/categories/hours.
4. **Match** - blocking → scoring → clusters → review queue.
5. **Resolve** - choose master values, detect conflicts, apply manual decisions.
6. **QA** - validation rules + metrics report.
7. **Export** - Excel, CSV, SQLite, optional Google Sheets.
8. **Refresh** - incremental run, changelog, close detection.

### 11.2 Recommended stack

| Purpose | Choice | Why | Alternative |
|---|---|---|---|
| Language | Python 3.11+ | Ecosystem for data, matching, scraping | - |
| Env/deps | `uv` (or Poetry) | Fast, reproducible | pip + requirements.txt |
| Database | SQLite | Zero-admin, portable, FTS5 search | DuckDB, PostgreSQL |
| Dataframes | pandas or Polars | Familiar, good Excel support | - |
| Fuzzy matching | RapidFuzz | Fast, well-tested | dedupe, Splink |
| Validation | pydantic + pandera | Typed schemas, data checks | Great Expectations |
| HTTP | httpx/requests | Simple APIs | - |
| Browser (JS pages) | Playwright | Only where necessary and allowed | Selenium |
| Excel | openpyxl / xlsxwriter | Multi-sheet output | - |
| Google Sheets (optional) | gspread | Sharing layer | - |
| Review UI (optional) | Streamlit | Fast internal tool | Excel review sheet |
| Scheduling | cron / GitHub Actions | Repeatable refresh | Manual |

### 11.3 Proposed repository layout

```
blackrock_business_DB/
├── README.md
├── pyproject.toml
├── .env.example
├── config/
│   ├── towns/blackrock.yaml
│   ├── boundaries/blackrock.geojson
│   └── taxonomy.yaml
├── data/
│   ├── raw/<source>/<run_id>/
│   ├── interim/
│   └── bbdb.sqlite
├── src/bbdb/
│   ├── ingest/
│   ├── normalize/
│   ├── match/
│   ├── resolve/
│   ├── qa/
│   └── export/
├── tests/
├── docs/
└── output/<date>/
```

### 11.4 Town configuration (repeatability)

```yaml
# config/towns/blackrock.yaml
town:
  id: blackrock
  name: Blackrock
  county: Dublin
  country: IE
  centre: { lat: null, lon: null }      # filled from OSM/CSO in Phase 1
  boundary:
    method: polygon                    # polygon | eircode | radius
    path: config/boundaries/blackrock.geojson
  eircode_prefixes: ["A94"]            # verify coverage in Phase 1
  core_radius_m: 1500                  # optional outreach view

sources:
  osm:            { enabled: true, radius_m: 2500 }
  google_places:  { enabled: true }
  fsai:           { enabled: true }
  cro:            { enabled: true }
  psi:            { enabled: true }
  first_party:    { enabled: true, max_pages: 5 }
  golden_pages:   { enabled: false }

matching:
  auto_threshold: 0.90
  review_threshold: 0.70
  max_distance_m: 150

output:
  formats: [xlsx, csv, sqlite]
  dir: output/{{date}}
```

A new town = new YAML + boundary file + enabled sources. National sources (CRO, FSAI) are filtered by the town polygon/address.

### 11.5 Command-line interface (proposed)

```bash
bbdb towns validate blackrock
bbdb ingest --town blackrock --source osm --source fsai
bbdb normalize --town blackrock
bbdb match --town blackrock
bbdb resolve --town blackrock --auto
bbdb review export --town blackrock        # Excel review queue
bbdb review import --town blackrock
bbdb export --town blackrock --format xlsx,sqlite
bbdb qa --town blackrock
bbdb refresh --town blackrock
```

### 11.6 Output workbook

`blackrock_businesses_YYYY-MM-DD.xlsx`:

| Sheet | Contents |
|---|---|
| `README` | Definitions, date, counts, confidence legend |
| `Master` | One row per business-location, flattened, filterable |
| `Field_Provenance` | Long format: business, field, value, source, URL, date, confidence |
| `Sources` | Source registry with licence/reliability |
| `Conflicts` | Resolved and pending conflicts |
| `Review_Queue` | Items needing a human decision |
| `Opening_Hours` | Long format per day |
| `Categories` | Taxonomy mapping |
| `Changelog` | Changes since the previous run |

`master.csv`, `provenance.csv`, `sources.csv` and `bbdb.sqlite` are exported alongside for search and reuse. SQLite includes FTS5 text search and category indexes.

### 11.7 Deployment options

| Option | What it means | When to use |
|---|---|---|
| **A. Local laptop** *(recommended for MVP)* | Run the CLI, store SQLite + raw snapshots, open the Excel output | Fastest, cheapest, fully private |
| **B. Scheduled job** | cron/GitHub Actions runs `bbdb refresh` quarterly | You want updates without remembering |
| **C. Shared output** | Google Sheets sync or a shared drive folder | Others need to view/filter |
| **D. Review app** | Streamlit UI for match/conflict review | Manual volume becomes large |
| **E. Server/database** | PostgreSQL/Supabase if multi-user or thousands of towns | Only when scale demands it |

The project is designed so A works first and B-E can be added without changing the data model.

---

## 12. Delivery plan

| Phase | Deliverable | Exit criteria | Estimate |
|---|---|---|---|
| **P0 Discovery** | This document | Scope decisions confirmed | Done (v0.2) |
| **P1 Source access & sample** | 20-business sample from 3 sources, licences checked, data dictionary | Sample exported with provenance; source access proven | 2-3 days |
| **P2 Ingestion MVP** | OSM + one statutory source + first-party/Google | Raw snapshots reproducible; normalisation tests pass | 4-6 days |
| **P3 Matching & master** | Entity resolution, provenance, conflict rules | Sample clusters reviewed; master built from observations | 3-5 days |
| **P4 Review & QA** | Excel review queue, QA report, audit | Acceptance criteria met on the sample | 3-5 days |
| **P5 Blackrock full run** | Complete master + source database + docs | Audit targets met; workbook delivered | 3-5 days + manual review |
| **P6 Refresh** | Incremental update runbook | A second run produces a changelog | 1-2 days |
| **P7 Second-town pilot** | Config for another town (e.g. Dún Laoghaire) | Runs with no code changes | 1-2 days |

These are planning estimates, not commitments; manual verification of a few hundred businesses is the largest variable.

---

## 13. Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Source terms block storing data (Google) | Medium | High | Use open/statutory sources as the backbone; store place IDs only; verify live |
| Address/registered office ≠ trading address | High | Medium | Eircode/Geodirectory + first-party cross-check |
| Duplicates and chain branches | High | Medium | Blocking keys + location-aware matching + review |
| Stale hours/contacts | High | Medium | Record retrieval date; re-verify at export |
| Email addresses rarely published | High | Medium | Website crawl; contact form as fallback; never guess emails |
| Manual review bottleneck | Medium | High | Prioritised queue; auto-accept high-confidence; Excel workflow |
| Boundary disputes | Medium | Medium | Store polygon + flags; keep borderline records |
| Scraping blocks/rate limits | Medium | Medium | Polite rate limits, caching, Playwright only when allowed |
| GDPR/marketing misuse | Low | High | Suppression list, legal review, documented basis |
| Scope creep (every field for every business) | High | Medium | "Best available", not "perfect"; confidence flags |

---

## 14. Decisions (confirmed)

The five scoping decisions were confirmed on 12 December 2026 using the recommended defaults.

| ID | Decision | Chosen option |
|---|---|---|
| D1 | Boundary | Official polygon, plus Eircode and distance-to-centre flags on every record |
| D2 | Business scope | Premises + service trades, flagged by premises type |
| D3 | Source budget | Free/open sources first; a paid API only if it clearly adds coverage |
| D4 | Output format | Excel + CSV + SQLite (Google Sheets optional later) |
| D5 | Update cadence | Pipeline built for quarterly refresh; the first Blackrock run is a snapshot |
| D6 | Review workflow | Excel review queue for the MVP (revisit if volume grows) |
| D7 | Contact policy | Opt-out-first with a suppression list |
| D8 | API keys | Confirm which keys are available during Phase 1 |

None of these locks the architecture: each is a configuration value or an export option, so later changes are cheap.

---

## 15. Cycle-1 review

### What holds up

- The request is framed as a data-quality project, not a one-off scrape.
- Both outputs are modelled: field-level observations (the source database) and a derived, reversible master.
- Provenance, matching and conflict rules are defined before any code is written.
- Repeatability is designed in from the start through town configuration.
- Legal constraints (source terms, GDPR, ePrivacy) are visible early rather than after the build.

### Assumptions to validate in Phase 1

| Assumption | Why it matters | How to validate |
|---|---|---|
| An official Blackrock polygon is available and usable | Defines scope | Download the CSO/local boundary and run a point-in-polygon test |
| A94 is the relevant Eircode prefix | Address cross-check | Sample known Blackrock addresses against Eircode |
| The business count is manageable | Sizes manual review | Count from OSM, Google, and statutory registers |
| Google Places terms allow the intended storage | Legal risk | Read the current terms; prefer place IDs |
| Emails and hours are actually published | Completeness targets | Check 20 sample businesses |
| Planned sources are accessible and affordable | Coverage | Test each API/register in Phase 1 |
| Someone has capacity to review matches/conflicts | Delivery time | Agree reviewer and weekly effort |

### Findings applied in v0.2

- **Home-based businesses:** private home addresses should not be stored unless publicly advertised; use an area/service radius instead (privacy note added to section 10.1).
- **OpenStreetMap share-alike:** keep OSM-derived layers identifiable so the exported database can meet ODbL obligations (already flagged; now a Phase 1 check).
- **Decisions:** D1-D5 confirmed with the recommended defaults; D6-D8 set to defaults pending Phase 1.

### Exit criteria for Phase 1

1. Boundary file loads and the point-in-polygon test works.
2. A 20-business sample exists with full field-level provenance.
3. Every planned source has an access decision: enabled/disabled, with a licence note.
4. The data dictionary and Excel review template are signed off.
5. The business count and manual-review effort are re-estimated with real data.

---

## Appendix A - Master field dictionary (draft)

| Field | Type | Description |
|---|---|---|
| `business_id` | string | Stable internal ID (`bbdb-000123`) |
| `name` | string | Primary display/trading name |
| `trading_name` | string | Signage/marketing name if different |
| `legal_name` | string | Registered company/business name |
| `brand` | string | Chain brand, if any |
| `category_primary` | code | Taxonomy code, e.g. `TRADES.PLUMBER` |
| `category_secondary` | code[] | Additional services |
| `description` | text | Short human description |
| `tags` | string[] | Free tags for search |
| `address_1..4` | string | Address lines |
| `town` / `county` / `eircode` | string | Location fields |
| `latitude` / `longitude` | float | Coordinates |
| `geocode_quality` | enum | `rooftop`, `street`, `postcode`, `approximate` |
| `in_scope` | enum | `yes`, `borderline`, `no` |
| `distance_to_centre_m` | int | Distance to configured centre |
| `phone_primary` / `phone_alt` | string | E.164 where possible |
| `email_primary` / `email_alt` | string | Publicly published only |
| `website` | url | Primary site |
| `facebook`, `instagram`, `linkedin`, `x`, `tiktok`, `youtube` | url | Social profiles |
| `opening_hours_summary` | text | Human-readable |
| `hours_json` | JSON | Structured per day |
| `status` | enum | `active`, `likely_active`, `closed`, `unknown` |
| `status_evidence` | text | Why the status was chosen |
| `premises_type` | enum | `shopfront`, `office`, `home_based`, `mobile`, `market`, `online_only` |
| `chain_flag` | bool | Part of a chain |
| `is_verified` | bool | Manually verified |
| `confidence` | enum | `high`, `medium`, `low` |
| `first_seen` / `last_seen` / `last_verified` | date | Lifecycle dates |
| `notes` | text | Reviewer notes |

## Appendix B - Seed category taxonomy

Two-level codes, extensible via `config/taxonomy.yaml`:

| Group | Examples |
|---|---|
| `FOOD` | restaurant, cafe, pub, takeaway, bakery, butcher, greengrocer, deli, off_licence |
| `RETAIL` | clothing, shoes, pharmacy, hardware, homeware, gifts, books, florist, jeweller, pet, supermarket, convenience |
| `PERSONAL` | hairdresser, barber, beauty, nails, tailor, dry_cleaning, shoe_repair, phone_repair, locksmith, laundry |
| `TRADES` | plumber, electrician, roofer, builder, painter, carpenter, gardener, cleaner, heating, glazing, tiler |
| `PROFESSIONAL` | solicitor, accountant, insurance, estate_agent, architect, engineer, financial |
| `HEALTH` | gp, dentist, physio, chiropractor, vet, optician, counsellor, gym, yoga, massage |
| `EDUCATION` | creche, montessori, grinds, music, language |
| `HOSPITALITY` | hotel, guesthouse, bnb |
| `AUTOMOTIVE` | garage, tyres, car_wash, driving_school |
| `OTHER` | charity_shop, cinema, bank, other |

Google types and OSM tags are mapped into this taxonomy; unmapped types go to a review queue rather than `OTHER` by default.

## Appendix C - Glossary

- **Observation** - one field value from one source at one time.
- **Golden record** - the best chosen values for a business, derived and reversible.
- **Blocking** - narrowing candidate pairs before fuzzy comparison.
- **Provenance** - the record of where a value came from.
- **ODbL** - Open Database Licence used by OpenStreetMap.
- **E.164** - international phone number format (`+353...`).
- **Eircode** - Irish postcode (e.g. `A94 X1Y2`).
- **PECR / ePrivacy** - rules on electronic marketing and privacy.
- **Suppression list** - contacts who opted out and must not be exported for outreach.

---

## Next step

Phase 1: prove the approach on a small slice.

1. Load the Blackrock boundary and validate the point-in-polygon test.
2. Test access to each planned source and record licence decisions.
3. Build a 20-business sample with full provenance.
4. Finalise the data dictionary and the Excel review template.
5. Re-estimate the business count and the manual-review effort.

Only then start the ingestion pipeline (Phase 2).
