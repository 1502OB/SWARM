<!-- trimmed copy of 26001_amarabaylot2_chulavista-ca_p214/REVISION_PLAN.md (cells cut to 90 chars) for tools/tests/test_plan_table.py -->
# Pool deck storm design plan - Amara Bay 26001 (run 20261202-PSD, rev 2)

## Summary table

| task | change | sheets / view | agent | depends on | order |
| --- | --- | --- | --- | --- | --- |
| S1 | Read-only chain map, including the 16 unmatched drains, the S/WS zones and the stm_OD on 3 | - | scout | - | 0 |
| T1 | C zone: delete the old chains of 3668423-32 and the non-kept leaders | P3.04A/B, 3056867 | revit-writer | S1 | 1 pilot |
| T2 | C zone drains: move 8, nudge 2, add 6 | P3.04A/B | revit-writer | T1 | 2 pilot |
| T3 | C zone primary + overflow arms to CWN/CEN/CWS/CES (4 in: CWN-1, CEN-1) | P3.04A/B | revit-writer | T2 | 3 pilot |
| T16 | Delete the 16 unmatched drains with their chains | P3.04A/B, P3.01A/B | revit-writer | S1, pilot look | 4 |
| T4/T5/T6 | N+WN zone: delete, drains, arms (4 in: NW-1, NW-2) | P3.04A/B | revit-writer | T16 | 5-7 |
| T7/T8/T9 | E+SE zone: delete, drains (add A1), arms (all 3 in) | P3.04A/B | revit-writer | T6 | 8-10 |
| T13a/b/c | S zone: delete, drains (add A23), arms in the unit 201-204 ceilings | P3.04A/B | revit-writer | T9 | 11-13 |
| T14a/b/c | WS zone: delete (and the stm_OD pieces), drains, arms | P3.04A/B | revit-writer | T13c | 14-16 |
| T20 | Pool/spa emergency drains: system type, 2 bodies, indirect piping to L2 air-gap ends | P3.04A/B | revit-writer | T14c | 17 |
| T21 | UG delete: spine, POC run, upsized branches and laterals | P3.01A/B, P3.00 | revit-writer | T20 | 18 |
| T22 | UG spine recreate: 12 in / 15 in on the new profile, with tees | P3.01A/B, P3.00 | revit-writer | T21 | 19 |
| T23 | UG branches and laterals recreated upsized | P3.01A/B, P3.00 | revit-writer | T22 | 20 |
| T10 | P3.04A: drain tags, arm size tags, storm note and pool drain note (no "OD") | P3.04A / 3056867 | revit-writer | T23 | 21 |
| T11 | P3.04B: tags and note | P3.04B | revit-writer | T10 | 22 |
| T12 | 14 leader notes | P3.01A/B | revit-writer | T11 | 23 |
| T19 | P3.00 discharge point and tributary exhibit for civil | - | held (not requested) | - | - |

