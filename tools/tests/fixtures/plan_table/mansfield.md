<!-- trimmed copy of 2018-930Mansfield/REVISION_PLAN.md (cells cut to 90 chars) for tools/tests/test_plan_table.py -->
# REVISION PLAN - 2018 930 S. Mansfield (AutoCAD set), Delta 4 "OWNER VE / SUPPLEMENTAL"

Planner: revision-planner, 2026-11-09, rev B (updated for Jeremy's answers in DECISIONS.md). Run id **M18-20261109**.
Inputs: manifests/requirements.json (R1-R6), DECISIONS.md, rev A of this plan, and read-only queries of the 7 open Mansfield DWGs

## 1. Summary table

| Task | Req | Exact change | Sheet / DWG / location | Agent chain | Depends on | Order |
| --- | --- | --- | --- | --- | --- | --- |
| M18-R1-T1 | R1 | Domestic water marks from copper to CPVC SDR11 + Sch 80. Header 63A5D retext. Spec note 32 | P1.01 model-space table + notes. Clouds in P1.01 paper space | scripter -> acad-writer -> verifier | none | A1 |
| M18-R2-T1 | R2 | PVC Sch 40 marks for waste/vent/storm above ground (CI kept). Waste below ground CI->PVC.  | P1.01 | scripter -> acad-writer -> verifier | R1-T1 | A2 |
| M18-R5-T1 | R5 | Add "P6.11 STORM DRAINAGE RISER DIAGRAM" to the sheet index. Cloud | P1.01 MText 63C78 | scripter -> acad-writer -> verifier | R2-T1 (same DWG) | A3 |
| M18-R2-T2 | R2 | General note 8: underground sanitary = PVC Sch 40 DWV, rest CI. Cloud | P2.01 MText 1011 | scripter -> acad-writer -> verifier | none | A4 |
| M18-R4-T1 | R4 | Note 10 retext + new FLOOR TROUGH note per LADBS conditions, VERIFY IN FIELD. Cloud | P2.01 TEXT 2512 + new MText | scripter -> acad-writer -> verifier | R2-T2 (same DWG) | A5 |
| M18-R3-T1 | R3 | Swap TBMP -> TB_Plumbing. Title DB4 -> "SECOND TO FOURTH FLOOR GAS PIPING PLAN" in the TB_ | P3.05 paper space | scripter -> acad-writer -> verifier | none | A6 |
| M18-R5-T2 | R5 | Layout P6.06 -> P6.11. Clear VERIFY notes. Note 1 -> fixture schedule ref. Leader labels " | storm DWG paper space | C3 -> scripter -> acad-writer -> verifier | C3 | A7 |
| M18-R2-T8 | R2 | PVC/CI transition below 3rd floor slab on the 6 leaders + material note 9 | storm DWG (P6.11) | scripter -> acad-writer -> verifier | R5-T2 | A8 |
| M18-R6-T1 | R6 | SP-1/SP-2 pumped discharge to LID PLANTER-2 with GPM/TDH + note 10 | storm DWG (P6.11) | C3 -> scripter -> acad-writer -> verifier | C3, R2-T8 | A9 |
| M18-R5-T3 | R5 | New fixture schedule row RD/OD-1..6. Cloud | P1.02 fixture schedule | scripter -> acad-writer -> verifier | R5-T2 (note 1 cross-ref) | A10 |
| M18-R1-T2 | R1 | Water sizing tables COPPER -> CPVC (titles, basis, FU limits). Clouds | P1.02 | C1 -> scripter -> acad-writer -> verifier | C1, R5-T3 (same DWG) | A11 |
| M18-R2-T3 | R2 | Transition label "PVC SCH 40 DWV ABOVE / C.I. NO-HUB BELOW" below the 3rd floor slab on ev | XW_RISERS.dwg (xref) | scout -> scripter -> acad-writer -> verifier | none | B1 |
| M18-R2-T4 | R2 | Material note + clouds/cc4 at each transition | P6.06 W&V riser-1 | scripter -> acad-writer -> verifier | R2-T3 | B2 |
| M18-R2-T5 | R2 | same | P6.07 | same | R2-T3 | B3 |
| M18-R2-T6 | R2 | same | P6.08 | same | R2-T3 | B4 |
| M18-R2-T7 | R2 | same | P6.09 | same | R2-T3 | B5 |
| M18-R3-T2 | R3 | PILOT unit 201: GR-1 range outlet + branch + C2 sizes | XGAS_SF.dwg | C2 -> scripter -> acad-writer -> verifier -> **Jeremy look** | C2 | C1 |
| M18-R3-T3 | R3 | Same for units 202-205, 301-305, 401-405 | XGAS_SF.dwg | scripter -> acad-writer -> verifier | R3-T2 + Jeremy OK | C2 |
| M18-R3-T4 | R3 | Same for units 101-104 | XGAS_GF.dwg | same | R3-T2 + Jeremy OK | C3 |
| M18-R3-T5 | R3 | Gas riser: GR-1 beside each of 19 DR-1 + C2 sizes | XPL_RISERS.dwg | same | C2, R3-T2 OK | C4 |
| M18-R3-T6 | R3 | Per-unit GAS PIPE SIZING TABLE (7" w.c., 0.5" drop, 2019 CPC longest length, Samsung 80 MB | P6.10 paper space | scripter -> acad-writer -> verifier | C2, R3-T5 | C5 |
| M18-R3-T7 | R3 | Note 1 (1506) -> dryer AND range, size per P6.10 table. Clouds per unit | P3.05 | same | R3-T1, R3-T3 | C6 |
| M18-R3-T8 | R3 | Clouds per unit 101-104 (+ similar note retext if present) | P3.04 | same | R3-T4 | C7 |
| M18-R1-T3 | R1 | Resize every water label over its CPVC limit (C1 trace list) | XPL_RISERS + water plan xrefs | C1 trace (scout) -> scripter -> acad-writer -> verifier | C1, trace, R3-T5 (same DWG) | D1 |
| M18-R1-T4 | R1 | Delta 4 clouds on each sheet showing a resized label (split per sheet) | P6.01-P6.05 / P3.01 / P3.02 / P5.01-P5.03 as listed by the trace | scripter -> acad-writer -> verifier | R1-T3 | D2.. |
| (M1) | - | Delta 4 row "OWNER VE / SUPPLEMENTAL", date at issue | TB_Plumbing.dwg | **manual, Jeremy** | all sheet tasks | E1 |
| (D1) | R4 (+all) | Delta 4 sheet-by-sheet narrative to plan checker Mark Wang (LADBS), plan-checker format | letter | **response-writer** (plan-check-response-letter skill) or orchestrator | all tasks verified | E2 |

