<!-- trimmed copy of 25-021_Morning-Vista_SMS_Lehi_UT/WA17/REVISION_PLAN_round2.md (cells cut to 90 chars) for tools/tests/test_plan_table.py -->
# 25-021 Morning Vista - WA-17 round 2 - REVISION PLAN (run 20261211-WA17)

## 1. Summary table

| Req | Task | Exact change | Sheet / view / grid | Agent chain | Depends on | Order |
| --- | --- | --- | --- | --- | --- | --- |
| R3 | MVL-WA17R3-T1 | New D-100 2" CW stub + 2" WSM (copy of 2872100 branch by (-0.88,+14.27)), tee on 3" main 2 | P2.02.D / view 1520717 / D-100 near D5 | scripter -> revit-writer -> verifier (+visual) | - (water pilot) | Rv1 |
| R2 | MVL-WA17R2-T1 | New D-130 2" CW stub + WSM (copy of 2872100 branch by (+7.27,-119.1)), tee on 2-1/2" main  | P2.02.D / 1520717 / F-G | scripter -> revit-writer -> verifier | R3-T1 pass | Rv2 |
| R3 | MVL-WA17R3-T2 | Move D-100 FCO pair +6.0 ft along y' (vector (-0.37,+5.99)) with risers, laterals, main te | P2.02.D / 1947471 / D5 | scripter -> revit-writer -> verifier | Rv2 | Rv3 |
| R1 | MVL-WA17R1-T1 | New D-105 SAN + GSAN FCO pair (copy D-110 pair by (-1.51,+24.45)), tees on 1972296 / 19724 | P2.02.D / both views / D4-D5 | scripter -> revit-writer -> verifier | Rv3 | Rv4 |
| R2 | MVL-WA17R2-T2 | New D-130 SAN + GSAN FCO pair (copy D-110 pair by (+5.63,-91.2)), tees on 1972250 / 197236 | P2.02.D / 1947471 / F-G | scripter -> revit-writer -> verifier | Rv4 | Rv5 |
| R3 | MVL-WA17R3-T3 | Delete D-SPARE: water branch of meter 2872156 (+ main tail beyond D-150 tee), SAN 1972200  | P2.02.D / both views / D-150 south end | scripter -> revit-writer (delete stage) -> verifier | Rv5; Q3 not vetoed | Rv6 |
| R4 | MVL-WA17R4-T1 | D-105 gas stage A: delete roof pipe 2907562; replace tee 2907561 by elbow (2907245 -> 2907 | P3.02.D, P4.03.D / roof | scripter -> revit-writer (delete) -> verifier | Rv6 | Rv7 (gas pilot A) |
| R4 | MVL-WA17R4-T2 | D-105 gas stage B: meter 2890385 retyped D-105; new D-100 meter + riser at east header nor | P2.02.D, P3.02.D, P4.03.D | scripter -> revit-writer -> verifier + visual -> **Jeremy looks** | Rv7 | Rv8 (gas pilot B) |
| R4 | MVL-WA17R4-T3 | D-130 gas stage A: delete roof pipe 2907998; replace tee 2907997 by elbow (2908086 -> 2906 | P3.02.D | scripter -> revit-writer (delete) -> verifier | Jeremy OK on pilot | Rv9 |
| R4 | MVL-WA17R4-T4 | D-130 gas stage B: new D-130 meter + riser at west header north slot; roof run to elbow at | P2.02.D, P3.02.D, P4.03.D | scripter -> revit-writer -> verifier + visual | Rv9 | Rv10 |
| R6 | MVL-WA17R6-T1 | Move 3 RTU drop assemblies along their drop axis (2907041 +4.1 N; 2888898 -4.9 S; 2888936  | P3.02.D, P4.03.D | scripter -> revit-writer -> verifier + visual | Rv10 | Rv11 |
| R7 | MVL-WA17R7-T1 | Keynote 27 heat trace: 7 instances in D roof view 1520759 + 7 in C roof view 1520749 at th | P3.02.C, P3.02.D (+legend on P2.02.C/D) | scripter -> revit-writer -> verifier + visual | Rv11 | Rv12 |
| R5 | (calc) MVL-WA17R5-C1 | Offline: new WSFU 360 -> GPM, 2" meter + 2" RPBP losses, allowable psi/100 ft; confirm siz | none (offline) | calc (scripter offline) | - | parallel now |
| R5 | MVL-WA17R5-T2 | Table 2871465: rows -> D-100, D-105, D-110, D-115, D-120, D-130, D-135, D-140, D-145, D-15 | P4.02.D | scripter -> revit-writer -> verifier + visual | Rv12, R3-T3 | Rv13 |
| R5 | MVL-WA17R5-T3 | PRESSURE LOSS CALC (D) values per R5-C1 (TOTAL WSFU 324 -> 360, GPM, meter/RPBP/derived);  | P4.02.D / view 2971314 | scripter -> revit-writer -> verifier | R5-C1, Rv13 | Rv14 |
| R9 | MVL-WA17R9-T1 | TextNote 2971687 -> '...- BLDG D'; 2971568 -> '...- BLDG C'; clouds | P4.02.D, P4.02.C | scripter -> revit-writer -> verifier | Rv13 (viewport moved) | Rv15 |
| R11 | MVL-WA17R11-T1 | P4.03.C west iso cloud 2972854 reshaped (enclose C-110..C-125 tags + load text, clear rev- | P4.03.C | scripter -> revit-writer -> visual | - | Rv16 |
| R11 | MVL-WA17R11-T2 | P4.02.C table delta 2972863 moved off text (left of cloud 2972862, top-aligned) | P4.02.C | scripter -> revit-writer -> visual | - | Rv17 |
| R5 | MVL-WA17R5-T4 | P4-04.dwg risers: 10 tenant branches, labels + segment WSFU/DFU, spare removed, delta 15 c | P4.02.D (linked P4-04.dwg) | acad scout read -> scripter -> acad-writer -> verifier | Q3 not vetoed | Ac2 |
| R11 | MVL-WA17R11-T3 | P4-04.dwg: D-150 water riser delta moved off text | P4.02.D (P4-04.dwg) | scripter -> acad-writer -> visual | Ac2 | Ac3 |
| R11 | MVL-WA17R11-T4 | P4-03.dwg: C-110 water riser delta moved off text | P4.02.C (P4-03.dwg embedded) | scripter -> acad-writer -> visual | - | Ac1 |
| R5 | MVL-WA17R5-T5 | Reload linked P4-04.dwg (ImportInstance 2905841) | P4.02.D | revit-writer -> verifier + visual | Ac3 saved | Rv18 |
| R11 | MVL-WA17R11-T5 | Re-embed P4-03 import 2961931 on P4.02.C (method of MVL-WA17-T4) | P4.02.C | revit-writer -> verifier + visual | Ac1 saved | Rv19 |
| R8 | (gated, no manifest) | kn22 + kn25 text 'M3.01' -> per Q1 | P3.02.D legend (+all legends) | scripter -> revit-writer | **Q1** | after Rv19 |
| R10 | (gated, no manifest) | P001 general note 1 'WHOLE FOODS TENANT SPACE' -> 'TENANT SPACE' per Q4 | P0.01.D (+C) | acad-writer (+ revit relink if copy) | **Q4** | after Ac3 |
| R1/R2 | (gated, no manifest) | 4" V + 4" GV UP and VTRs for D-105 / D-130 | P2.02.D, P3.02.D | scripter -> revit-writer | **Q2** | after Rv12 |
| R12 | (offline, no manifest) | Narrative of changes, date 12/14/2026, from verified manifests | narrative | scripter offline (build_narrative_wa17.py) | all verified + PDF export | last |

