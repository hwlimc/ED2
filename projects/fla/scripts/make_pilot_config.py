#!/usr/bin/env python3
"""Create a one-day, isolated copy of the existing synthetic 4x4 ED2IN."""

from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
source = PROJECT / "config/ED2IN-fla-initial-conditions-example"
target = PROJECT / "config/ED2IN-fla-spec-pilot"
original = source.read_text()
replacements = {
    "NL%IYEARZ   = 1995": "NL%IYEARZ   = 1991",
    "../outputs/initial-conditions-region-4x4/analysis": "../outputs/spec-demo-pilot/analysis",
    "../outputs/initial-conditions-region-4x4/history": "../outputs/spec-demo-pilot/history",
}
result = original
for old, new in replacements.items():
    count = result.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one occurrence of {old!r}, found {count}")
    result = result.replace(old, new)
if target.exists() and target.read_text() != result:
    raise SystemExit(f"Existing pilot config differs: {target}; review rather than overwrite")
target.write_text(result)
print(target)
