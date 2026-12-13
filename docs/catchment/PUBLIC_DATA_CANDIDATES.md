# Public data candidates, checked 2026-12-13

No public observations were downloaded or used in the pilot. These are potential sources for later real-data ingestion, subject to spatial and temporal matching.

| Source | Available material | Use limitation |
|---|---|---|
| [Official ED2 repository](https://github.com/EDmodel/ED2) | Upstream source, examples, and tests | Compare exact source revision and file formats before reuse. Local installed source remains authoritative for the pilot. |
| [ICOS Sweden: Svartberget](https://www.icos-sweden.se/Svartberget) | Links to Level 2 flux, meteorology, soil and ancillary data; published nearby forest inventory summary | Tower is at 64°15′ N, 19°46′ E, so do not equate its footprint with the 100 ha synthetic domain or the user's full catchment. Check each portal object's licence and measurement period. |
| [SLU: Krycklan Data](https://www.slu.se/en/about-slu/organisation/departments/forest-ecology-management/research/disciplines/forest-landscape-biogeochemistry/research/krycklan-catchment-study/data/) | Long-term water, climate, groundwater, soil and landscape observations across a 68 km2 catchment | Choose the actual subcatchment and outlet; do not use whole-catchment discharge as a 100 ha observation. Check the linked SITES dataset metadata and licence. |

The synthetic pilot uses only local meteorological forcing and generated vegetation/soil records. Public datasets can inform parameter ranges after documented selection, but they are not calibration observations for the demonstration unless locations, periods, units, quality flags, licences, and catchment area are matched.
