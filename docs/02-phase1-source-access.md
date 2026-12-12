# Phase 1 - Source access, boundary and sample

| | |
|---|---|
| **Status** | In progress - boundary, OSM sample and source access done; multi-source sample and review template pending |
| **Date** | 12 December 2026 |
| **Town** | Blackrock, Co. Dublin |
| **Related** | [Discovery & Definition](01-discovery-and-definition.md) |

This note records what was tested in Phase 1, what worked, what was blocked, and the decisions taken. It is evidence, not a plan.

---

## 1. Boundary - done

**Source:** CSO Electoral Divisions 2022 (Tailte Éireann / CSO), published on `data-osi.opendata.arcgis.com` under **CC BY 4.0**.

Blackrock is not one Electoral Division. It is ten:

| ED | ED ID |
|---|---|
| Blackrock-Booterstown | 267019 |
| Blackrock-Carysfort | 267020 |
| Blackrock-Central | 267021 |
| Blackrock-Glenomena | 267022 |
| Blackrock-Monkstown | 267017 |
| Blackrock-Newpark | 267023 |
| Blackrock-Seapoint | 267018 |
| Blackrock-Stradbrook | 267024 |
| Blackrock-Templehill | 267025 |
| Blackrock-Williamstown | 267026 |

- **Stored at:** `config/boundaries/blackrock.geojson` (FeatureCollection, 10 features, ~326 KB).
- **Town centre:** `53.3018639, -6.1788342` (OSM node 52255686 via Nominatim, retrieved 2026-12-12).
- **Config:** `config/towns/blackrock.yaml` - polygon boundary, `core_radius_m: 1500`, Eircode prefix `A94` (to verify).

**Validation:**

```text
$ bbdb towns validate blackrock
town: blackrock (Blackrock, Dublin)
centre: 53.301864, -6.178834
boundary: .../blackrock.geojson (10 features)
centre inside boundary: True
core radius: 1500 m
Eircode prefixes: A94
status: OK
```

**Decision:** keep all ten EDs as the official boundary, but store `distance_to_centre_m` and a core-radius flag. The union is broad (it reaches Booterstown, Monkstown and Seapoint), so outreach views can filter to the village core without losing records.

**Implementation:** point-in-polygon and distance are in `src/bbdb/geo.py`; config loading/validation is in `src/bbdb/towns.py`; both are covered by tests.

---

## 2. OSM sample - done

**Access:** the public Overpass instance returned a permanent-ban message at test time, and two mirrors were unavailable. The official OSM API map endpoint worked:

```bash
curl -A "bbdb-phase1/0.1 (research)" \
  "https://api.openstreetmap.org/api/0.6/map?bbox=-6.1879,53.2965,-6.1698,53.3073" \
  -o /tmp/opencode/osm_blackrock.xml
```

That bbox is ~600 m around the village centre (the API refuses larger areas above 50,000 nodes).

**What is in the 600 m area:**

- 302 named business-like OSM elements (`shop`, `amenity`, `office`, `craft`).
- 241 have at least one contact field.
- 183 phone, 183 website, 130 opening hours, 65 email.

**Sample:** 20 diverse records, selected round-robin by category group after excluding public/infrastructure entries (library, college, post office, EV charger, car sharing) and requiring a phone or website.

| Field | Present in sample |
|---|---|
| phone | 20 / 20 |
| website | 18 / 20 |
| opening hours | 18 / 20 |
| email | 15 / 20 |
| address | 19 / 20 |

**Files:**

- `docs/examples/phase1_osm_sample.csv` - flat source-level sample.
- `docs/examples/phase1_osm_sample_raw.jsonl` - same rows with the full OSM tag payload.
- Generator: `scripts/phase1_osm_sample.py` (parses an OSM XML file, maps categories, checks the boundary, writes both files).

Every row carries `source`, `source_url`, `source_licence` (ODbL-1.0), `retrieved_at` and `confidence`.

**Findings:**

- OSM coverage in Blackrock is unusually good for phone/website/hours, but it is still one source - nothing is cross-checked yet.
- OSM contains non-businesses and infrastructure; filtering rules are needed before counting.
- Raw values contain errors (e.g. a website starting `htttps://`). This is exactly why the source-level table and the cleaned master must stay separate.
- 302 records within 600 m suggests several hundred to ~1,000 businesses across the full boundary. The exact count needs a bulk extract (Phase 2).

---

## 3. Source access matrix

HTTP checks were made on 2026-12-12 with a normal browser user-agent. "Blocked" means scripted access was refused, not that the source is useless manually.

| Source | Access test | Result | Decision | Notes |
|---|---|---|---|---|
| OpenStreetMap | official API | 200 | **Enabled** | ODbL-1.0; Overpass was unavailable at test time |
| First-party websites | robots.txt + homepage (3 sample sites) | 200 | **Enabled** | Respect robots.txt, rate limits and copyright |
| CSO / Tailte Éireann boundaries | ArcGIS open data | 200 | **Enabled** | CC BY 4.0 |
| PSI (pharmacies) | www.psi.ie | 200 | **Enabled** | Cross-check pharmacy records |
| Law Society (solicitors) | www.lawsociety.ie | 200 | **Enabled** | Professional register |
| Dental Council | www.dentalcouncil.ie | 200 | **Enabled** | Professional register |
| Medical Council | www.medicalcouncil.ie | 200 | **Enabled** | Professional register |
| PSRA (estate agents) | www.psra.ie | 200 | **Enabled** | Professional register |
| DLR County Council | www.dlrcoco.ie | 200 | **Enabled (context)** | Planning/licences, not a business list |
| CRO | www.cro.ie / core.cro.ie | 403 | **Manual / bulk only** | Bot protection; registered office may differ from trading address |
| FSAI | www.fsai.ie | 200 | **Disabled as discovery** | No comprehensive public register of food businesses; registration sits with HSE/DAFM. Enforcement lists are not a directory |
| Eircode / Geodirectory | www.eircode.ie / www.geodirectory.ie | 200 | **Disabled for now** | Address database is a licensed paid product |
| Google Places | API | no key | **Disabled** | Paid; storage/caching terms still need review |
| Golden Pages | www.goldenpages.ie | 202 (bot challenge) | **Disabled automated** | Manual use only unless terms allow |
| Yelp | www.yelp.ie | 403 | **Disabled** | Terms/API restrictions |
| TripAdvisor | www.tripadvisor.ie | 403 | **Disabled** | Terms/API restrictions |

**Decision:** the automated backbone is OSM + first-party websites + statutory registers that allow access. Google/Geodirectory are optional paid upgrades, not dependencies.

---

## 4. Licence and legal notes

- **OSM:** ODbL 1.0. Attribution required; share-alike applies to derived databases. Keep OSM-derived layers identifiable.
- **CSO boundary:** CC BY 4.0. Attribute "CSO / Tailte Éireann".
- **First-party sites:** facts may be collected, but do not copy page content wholesale; respect robots.txt.
- **Registers:** check each site's re-use terms before storing/redistributing.
- **Contact data:** see the GDPR/ePrivacy section of the discovery document. Suppression list from day one.

---

## 5. Count and effort estimate

| Item | Estimate | Basis |
|---|---|---|
| Businesses within 600 m | 302 named OSM elements | OSM API extract |
| Full boundary count | 600-1,000+ (to confirm) | Extrapolation from the 600 m area; bulk extract needed |
| Manual review, first full run | 10-20 hours (rough) | Depends on match/conflict volume; measure after Phase 2 |

These are planning numbers, not commitments.

---

## 6. Phase 1 exit criteria

| # | Criterion | Status |
|---|---|---|
| 1 | Boundary loads and point-in-polygon works | **Done** |
| 2 | 20-business sample with field-level provenance | **Done for OSM**; multi-source sample pending |
| 3 | Every planned source has an access decision | **Done** (matrix above) |
| 4 | Data dictionary and Excel review template signed off | **Pending** - dictionary draft is in the discovery doc, template not built |
| 5 | Business count and review effort re-estimated | **Preliminary** - exact count needs a bulk extract |

---

## 7. Next actions

1. Build the Excel review template (`Master`, `Field_Provenance`, `Conflicts`, `Review_Queue`, `Sources`).
2. Cross-check 5 sample businesses against a second source (their own website and/or a statutory register).
3. Count all businesses inside the boundary with a bulk OSM extract (Geofabrik) instead of the 50k-node API limit.
4. Confirm the A94 Eircode prefix against real Blackrock addresses.
5. Then start Phase 2 ingestion.
