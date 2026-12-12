# New England statewide crash datasets

Public police-report crash microdata for extending ForeRoute beyond Boston.
Boston Vision Zero remains the production training source (`ml/data/boston_crashes.csv`);
nothing here retrains or replaces that model.

These layers are **police crash reports**, not 911 dispatch records. Keep the
`source` column when mixing with Boston data.

## Layout

```
ml/data/new_england/
├── README.md                 # this file
├── raw/                      # all source fields + _geom_x/_geom_y (EPSG:4326)
│   └── {me,ma,ct,vt,ri}_crashes.parquet
├── normalized/               # common schema (see below)
│   └── {me,ma,ct,vt,ri}_crashes.parquet
└── meta/
    ├── download_summary.json
    ├── validation_report.json
    └── {state}_download.json
```

Files are **Zstd-compressed Parquet** tracked with Git LFS (raw totals are ~2.7M rows).

### Normalized schema

| column | meaning |
|---|---|
| `source` | Publisher / reporting system (police reports) |
| `state` | USPS code |
| `crash_id` | Best stable id from the source |
| `lat`, `lon` | WGS84; geometry used when attribute coords are missing/0,0 |
| `crash_ts` | True UTC timestamp |
| `crash_ts_local` | Same instant in `America/New_York` (DST-aware) |
| `severity_kabco` | `K`/`A`/`B`/`C`/`O` when mappable; null for VT “Injury” |
| `mode` | Boston most-vulnerable rule: pedestrian > cyclist > vehicle |
| `wildlife` | Wild-animal involvement from first harmful event / crash type when the source exposes it; **null for RI** (no animal field) |
| `in_state_bbox` | Point inside a rough state envelope (see validation) |

## Reproduce

```bash
cd ml
python3 download_new_england_crashes.py            # ME,MA,CT,VT,RI
python3 validate_new_england_crashes.py
```

Shared paginator: `ml/download_new_england_crashes.py`  
Per-state field maps: `ml/new_england_sources.py`  
Pagination respects each layer’s `maxRecordCount` (2000 on most services; **1000 on MassDOT OPEN_2021**). Requests use `outSR=4326`.

## Downloaded row counts

Validated against each service’s live `returnCountOnly` after download:

| State | Rows | Null lat/lon | Outside state bbox | Notes |
|---|---:|---:|---:|---|
| ME | 362,452 | 0 | 0 | |
| MA | 771,884 | 31,363 | 3 | 2021–2026; provisional 2023+ |
| CT | 1,227,614 | 0 | 1 | |
| VT | 183,115 | 2,896 | 0 | |
| RI | 148,459 | 0 | 1,952 | geometry used when attribute coords are 0,0 |
| **Total** | **2,693,524** | | | |
| NH | — | — | — | not fetched (no public microdata) |

See `meta/validation_report.json` for severity/mode/wildlife breakdowns and timestamp ranges.

## Sources

### Maine (ME)

| | |
|---|---|
| Service | [Crashes_Attributes_10_Year_and_Current_Year_Test_View / 44](https://services1.arcgis.com/RbMX0mRVOFNTdLzd/arcgis/rest/services/Crashes_Attributes_10_Year_and_Current_Year_Test_View/FeatureServer/44) |
| Hub | [MaineDOT Crash Locations – 10 Years Complete](https://maine.hub.arcgis.com/maps/b8dd5e49520d4b7495ad8aa3e547b255) |
| Years | ~2016–present (weekly Sunday refresh) |
| Key fields | `LATITUDE`/`LONGITUDE`, `ACCIDENT_DATE_TIME`, `INJURY_LEVEL` (K/A/B/C/PD→O), `PED_YN`, `BICYCLE_YN`, `TYPE_OF_CRASH_DESCR` (wildlife) |
| License / disclaimer | Maine GIS / MEGIS usability disclaimer (not PDDL). Use subject to MEGIS terms. |

### Massachusetts statewide (MA)

| | |
|---|---|
| Services | `https://gis.crashdata.dot.mass.gov/arcgis/rest/services/MassDOT/MASSDOT_ODP_OPEN_{year}/FeatureServer/0` for 2021, 2022, **2023v**, 2024, 2025, 2026 |
| Portal | [MassDOT IMPACT](https://apps.impact.dot.state.ma.us/cdp/home) · [Open Data Hub](https://massdot-impact-crashes-vhb.opendata.arcgis.com/) |
| Years | 2021–2026 (2026 partial year) |
| Key fields | `LAT`/`LON`, `CRASH_DATETIME` (local wall → UTC), `MAX_INJR_SVRTY_CL` (KABCO), `NON_MTRST_TYPE_CL` / harmful-event fields for ped/bike; wildlife from `FIRST_HRMF_EVENT_DESCR` only |
| License / disclaimer | MassDOT accuracy/liability disclaimer; 23 U.S.C. § 409 discovery protection cited on the hub. |
| Caveat | MassDOT treats **2023 and later as open/provisional** years — subject to change, not complete for final analysis. The 2023 FeatureServer is published as `MASSDOT_ODP_OPEN_2023v` (not `_2023`). Native CRS is EPSG:26986; we request `outSR=4326` and also keep attribute `LAT`/`LON`. |

### Connecticut (CT)

| | |
|---|---|
| Service | [ConnecticutCrash / 0](https://gis.cti.uconn.edu/arcgis/rest/services/Crash_Dashboards/ConnecticutCrash/FeatureServer/0) |
| Portal | [CTCDR](https://www.ctcrash.uconn.edu/) |
| Years | 2015–present |
| Key fields | Geometry (WGS84), `CrashDate`, `MostSevereInjury` (KABCO), `CrashSeverity` (PDO/Injury/Fatal), `FirstHarmfulEvent` (ped/bike/animal; no dedicated ped/bike flags) |
| License / disclaimer | Copyright CTDOT / UConn / CTSRC; 23 U.S.C. § 409 stated on CTCDR. No named open license found on the service. |
| Caveat | Nightly updates, but **PDO backlog ~3 months** and fatal reports delayed 3–6 months. |

### Vermont (VT)

| | |
|---|---|
| Service | [CrashPQT / 0](https://services1.arcgis.com/NXmBVyW5TaiCXqFs/arcgis/rest/services/CrashPQT/FeatureServer/0) |
| Tool | [VTrans Public Crash Data Query Tool](https://apps.vtrans.vermont.gov/CrashPublicQueryTool/) |
| Years | 2010–present |
| Key fields | `LATITUDE`/`LONGITUDE`, `ACCIDENTDATE` (local wall → UTC), `InjuryType` (PDO / Injury / Fatal only), `Involving` (ped/bike), `Animal` (wildlife = Deer/Wild/Moose only) |
| License / disclaimer | 23 U.S.C. § 409 disclaimer on the tool; ArcGIS item `licenseInfo` is empty. |
| Caveat | **Not full five-level KABCO** — “Injury” does not map to A/B/C (`severity_kabco` left null). |

### Rhode Island (RI)

| | |
|---|---|
| Service | [RIDOT_KABCO_Crashes / 0](https://services1.arcgis.com/9lDFdeC4JIBgML6L/arcgis/rest/services/RIDOT_KABCO_Crashes/FeatureServer/0) |
| Viewer | [RIDOT Public Crash Viewer](https://experience.arcgis.com/experience/322abe331f974f7eaf92bca87d831e6b) |
| Years | 2021–2025 (no 2026 in layer) |
| Key fields | Geometry + `Latitude`/`Longitude`, `CrashDate`/`CrashTime`, `Crash_Type` (KABCO letter), `Crash_Severity`, ped/bike flags |
| License / disclaimer | Published by VHB for RIDOT; item says “intended for public use”; no named license on the item. |
| Caveats | Attribute lat/lon are sometimes 0,0 while geometry is usable; after geometry fallback, **~1.95k points still fall outside a RI envelope** (`in_state_bbox=false`; ~6.7k if using attributes alone). **`CrashTime` formats are inconsistent.** Completeness for 2025 is uncertain vs press figures. **No animal/wildlife field → `wildlife` is null** (not false). |

### New Hampshire (NH) — gap

**No public statewide crash-level GIS layer** was found. RSA 21-L:12-e authorizes publication of aggregate stats but restricts further dissemination of microdata shared with planning agencies. NHDOT GRANIT quarterly snapshots do not include a crash layer.

**Fallback:** NHTSA FARS fatal-only extracts with `STATE=33`. Nothing was fetched for NH in this ingest.

## Shared caveats

- **Timezones:** ME and CT ArcGIS epochs are already true UTC. MA, VT, and RI store America/New_York wall times that were previously labeled UTC; normalizers localize those wall times (DST ambiguous → earlier/DST occurrence; nonexistent → shift forward) then convert to UTC. Every state also has `crash_ts_local` in `America/New_York`.
- **23 U.S.C. § 409** discovery protections are asserted by several DOT sources — fine for research/product safety context, not for litigation.
- Row counts in `meta/validation_report.json` are checked against each service’s `returnCountOnly` at validation time (live services can grow after download).
- **Wildlife** means wild animals from the first harmful event or crash type (ME crash type; MA `FIRST_HRMF_EVENT_DESCR` only; CT `FirstHarmfulEvent`; VT `Animal` ∈ Deer/Wild/Moose, excluding Domestic). RI has no animal field → `wildlife` is null.
