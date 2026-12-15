<!-- trimmed copy of 26030_aritzia_commerce_ca_p2660/REVISION_PLAN.md (cells cut to 90 chars) for tools/tests/test_plan_table.py -->
# 26030 Aritzia Citadel Outlets - REVISION PLAN (run 20261120-ATZ)

## Summary

| req | exact change | sheet / view / location | agent | weight | depends on | order |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | Arch link (type 3332448) Custom > Annotation Categories all off + Grids off | 9 plumbing plan views on P1.00, P1.01, P1.10, P1.11, P1.20 | **manual (Jeremy)** | light, per view | Q1, Q2 | B1, any time no writer runs |
| R2 | Demo views: arch link set to By Linked View (L1/L2 DEMOLITION PLAN); MECH link instance hi | PD1.00 v3548509, PD1.10 v3548519 | revit-writer ATZ-R2-T1 | light | - | batch 2 |
| R3 | Duplicate arch link instance 18 and a duplicate copy of the plumbing model 1158 ft away | model-wide | **question only** (Q3) | - | Jeremy | - |
| R4 | New revision seq 4 "100% DD SET" 11-20-2026 on the 11 sheets; Sheet Issue Date set to 11-2 | all 11 sheets | revit-writer ATZ-R4-T1 | light, **model-wide (approved, D4)** | - | batch 1 (first) |
| R5 | Blanco 118224 -> 526374 | P0.00 schedule 3547325 H12,4 | revit-writer ATZ-R5-T1 | light | R4 | batch 3 |
| R6 | Code citations 609.10->609.11, 504.6->"504.6 AND 608.5", 609.9->609.10, 807.4->807.3 | P0.00 schedules 3547277 H14,1 / H10,1; 3547445 H46,4; 3547325 H16,8 | revit-writer ATZ-R6-T1 | light | R4 | batch 3 |
| R7 | "(UPC)" -> "(2025 CPC APPENDIX A)" | P0.00 schedule 3547421 H0,0 | revit-writer ATZ-R7-T1 | light | R4 | batch 3 |
| R8 | Calc date 10/29/2026 -> 11/20/2026 | P0.00 schedule 3547397 H4,1 | revit-writer ATZ-R8-T1 | light | R4 | batch 3 |
| R9 | General note A.5 "ALL ROOF DRAINAGE ... EXISTING TO REMAIN" added; P1.20 note changed to p | P0.00 schedule 3547445 (new row after r12); P1.20 TextNote 3515963 | revit-writer ATZ-R9-T1, T2 | light | R4; T2 after T1 | batch 3 |
| R10 | Demo note 9 -> "SEE P1.00, P1.01, P1.10 AND P1.11 FOR NEW WORK." | PD1.00 TextNote 3548699, PD1.10 TextNote 3548736 | revit-writer ATZ-R10-T1 | light | R4 | batch 3 |
| R11 | Detail 7: WH-1 (stray E masked), VR Watts LFN36, BV + spring CV, using masks and text in t | P5.00, drafting view 3287136 | revit-writer ATZ-R11-T1 | light (annotation), placement is a pilot | R4 | batch 3 |
| R12 | P3.02 owner-clouded tag overlaps cleared | P3.02 view 1 3335741, view 2 3335776 | revit-writer ATZ-R12-T1 (scout step first) | light, about 10 tags | R4 | batch 3 |
| R13 | FD-1 L1 trap arm 3548201 tied into 4" main 3501161; FU labels follow | P1.01 v3418170, P3.01 | revit-writer ATZ-R13-T1 | geometry | R4 | batch 4 |
| R14 | WH-1 HW outlet run 3546240/43/46/49 resized 3/4" -> 1" up to the MS-1 tee | L2 BOH, P3.02, P1.11 | revit-writer ATZ-R14-T1 | geometry (resize) | R4 | batch 4 |
| R15 | DW-1 types and instances added beside SK-1, HW tapped ahead of TMV (T1); 3/4" drain via ai | P1.11 3431818/3423557, P3.01, P3.02 | revit-writer ATZ-R15-T1, T2 | geometry, pilot location; T2 needs Q5 (model-wide system type) | R4, R14; T2 after T1 + Q5 + Jeremy's look | batch 4 |
| R16 | Marco Friia carbonator CW + filter + DCV-1 (T1); 3/4" IW to the SK-1 tailpiece air gap (T2 | P1.11, P3.02, P3.01 | revit-writer ATZ-R16-T1, T2 | geometry, pilot location; T2 needs Q5 | R4, R15-T1; T2 after R15-T2 | batch 4 |
| R17 | L2 MS-1 trap arm 3488613/3488622 resized 2" -> 3" (matches the 3" connector and schedule) | P1.11 v3431780, P3.01 | revit-writer ATZ-R17-T1 | geometry (resize) | R4 | batch 4 |
| R18 | WH-1 condensate end moved over the MS-1 basin with air gap; 1-1/4" pan drain added; riser  | P1.11 v3431780, P3.01 | revit-writer ATZ-R18-T1 (scout step first) | geometry | R4, R14, R17 | batch 4 |
| R19 | Elevator pit drain (D2): design for review only | P1.00 L1 ELEVATOR | **design -> Jeremy** (Q10) | - | Q10 | held |

