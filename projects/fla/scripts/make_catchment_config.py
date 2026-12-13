#!/usr/bin/env python3
"""Make an isolated one-day ED2 pilot namelist for the synthetic 100 ha catchment."""
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parents[1]
source = PROJECT / "config/ED2IN-fla-initial-conditions-example"
target = PROJECT / "config/ED2IN-fla-catchment-100ha-pilot"
text = source.read_text()
replacements = {
    "NL%N_ED_REGION   =  1": "NL%N_ED_REGION   =  0",
    "NL%N_POI    =    0": "NL%N_POI    =    1",
    "NL%POI_LAT  =  64.09": "NL%POI_LAT  =  64.1667",
    "NL%POI_LON  =  19.70": "NL%POI_LON  =  19.75",
    "NL%IYEARZ   = 1995": "NL%IYEARZ   = 1991",
    "../outputs/initial-conditions-region-4x4/analysis": "../outputs/catchment-100ha-pilot/analysis",
    "../outputs/initial-conditions-region-4x4/history": "../outputs/catchment-100ha-pilot/history",
    "NL%SFILIN   = '../data/inputs/initial_conditions_1991/regional_4x4/inits/fla_1991_region.'": f"NL%SFILIN   = '{ROOT / 'projects/fla/scratch/inputs/catchment_100ha/inits/demo100.'}'",
    "NL%INCLUDE_THESE_PFT = 8": "NL%INCLUDE_THESE_PFT = 6,8,9",
    "NL%MAXSITE        =     1": "NL%MAXSITE        =     4",
}
for before, after in replacements.items():
    if text.count(before) != 1:
        raise SystemExit(f"Expected exactly one occurrence of {before!r}, found {text.count(before)}")
    text = text.replace(before, after)
if target.exists():
    if target.read_text() != text:
        raise SystemExit(f"Refusing to overwrite changed {target}")
else:
    target.write_text(text)
print(target)

# ED2's old_fuse_cohorts returns immediately only when MAXCOHORT=0.  IFUSION=0
# chooses the old algorithm; it does not disable cohort fusion.
no_fusion = text
before = "NL%MAXCOHORT      =    20"
if no_fusion.count(before) != 1:
    raise SystemExit("Cannot find unique MAXCOHORT setting")
no_fusion = no_fusion.replace(before, "NL%MAXCOHORT      =     0")
no_fusion = no_fusion.replace("../outputs/catchment-100ha-pilot/", "../outputs/catchment-100ha-nofusion/")
no_fusion_target = PROJECT / "config/ED2IN-fla-catchment-100ha-nofusion"
if no_fusion_target.exists():
    if no_fusion_target.read_text() != no_fusion:
        raise SystemExit(f"Refusing to overwrite changed {no_fusion_target}")
else:
    no_fusion_target.write_text(no_fusion)
print(no_fusion_target)

# Separate full-year experiment for seasonal carbon and water diagnostics.
annual = no_fusion
annual = annual.replace("NL%IYEARZ   = 1991", "NL%IYEARZ   = 1992")
annual = annual.replace("NL%IDATEZ   = 02", "NL%IDATEZ   = 01")
annual = annual.replace("../outputs/catchment-100ha-nofusion/", "../outputs/catchment-100ha-1991/")
annual_target = PROJECT / "config/ED2IN-fla-catchment-100ha-1991"
if annual_target.exists():
    if annual_target.read_text() != annual:
        raise SystemExit(f"Refusing to overwrite changed {annual_target}")
else:
    annual_target.write_text(annual)
print(annual_target)
