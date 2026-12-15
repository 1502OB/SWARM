<!-- trimmed copy of 24-054_Oak-Valley-Village_CA_Nadel/REVISION_PLAN.md (cells cut to 90 chars) for tools/tests/test_plan_table.py -->
# 24-054 Oak Valley Village - RFI 78 Shops 1 water tie-in - REVISION PLAN

## Tasks (all on P130, one DWG, AutoCAD lane serial)
| id | change | writer | depends |
| --- | --- | --- | --- |
| OVV-R78-T1 | **Split the main at grid 2**: remove the main across the demising wall and CAP each side ( | acad-writer | PUB0, Q1 |
| OVV-R78-T2 | **New Shops 1 service**: 2-1/2"CW (N_P_COLD-UG) from the civil stub at the Shops 1 south w | acad-writer | T1 |
| OVV-R78-T3 | **Relabel WSFU** for the new flow: Shops 1 from the west 300 / 150 / 100 / 50 (segments 74 | acad-writer | T1, T2 |
| OVV-R78-T4 | **Delta 2 clouds + tags**: new layer N_P_REV-D2 (color 1, continuous, like N_P_REV3); cloc | acad-writer | T1-T3 |
| OVV-R78-T5 | Test plot P130 -> visual-verifier -> verifier | acad-writer / checks | T4 |
| OVV-R78-NAR | Narrative (Nadel format, per Owner's request) + P130 PDF in output/; transmittal email **d | main session | PUB1 pass |
| save | acad-ops saves the DWG in place after verify + visual PASS | acad-ops | PUB1 pass |

