// VPP-ROUTE-T1 v1-prelude (DEMO: scripts/VPP-ROUTE-T1.cs rewritten on the swarm prelude; same method, not run live)
// @prelude swarm
// routing-preferences | set the RoutingPreferenceManager rules of the 7 pipe types the parking pipes use in PLMB-24220-VILLAGE equal to PLMB-24220-R25, by family:type / segment NAME | 24-071 run 20261130-VPP
// Pipe types: Domestic Cold Water, Domestic Hot Water, Gravity Flow - Sanitary Tee, Gravity Flow - Trap, Gravity Flow - Wye 45 deg, Gravity Flow - Wye Combo 8th Bend, PVC - DWV.
// NOTE: these pipe types are model-wide in VILLAGE: a change also applies to the Village buildings (the return gives the VILLAGE pipe count per type).
// Source PLMB-24220-R25 is read only. Run after VPP-LOAD-T1 (the R25 fitting families must exist in VILLAGE under their own names).
// Per type: PreferredJunctionType, then per rule group: when the group signature (part 'family|type' / segment name + PrimarySize min/max at 1e-6 ft
//  + description, order kept) differs from R25 the R25 rules are added in order and the old ones removed. A group whose R25 part is missing in VILLAGE
//  or has a non-PrimarySize criterion is HAND (listed, untouched). A type not in VILLAGE or R25 = NO_GO.
// Dry run: SwTx (own Transaction, R99): transactionMode "none"; set everything, Regenerate, compare with R25, RollBack (status checked), re-read every
//  edited pipe type (signature equal to the pre-state) -> ROLLBACK_FAILED on a mismatch. write = Commit after the same measure, then a post-commit read.
// restore.json (before the Transaction): manifests/VPP-ROUTE-T1.<mode>.<req>.restore.json; VPP-ROUTE-T1.cleanup.cs restores by name.
// Checkout (R42) via SwBorrowed: OwnedByOtherUser -> NO_GO. Dialogs: SwDialogsOn() cancels and logs; any dialog = NO_GO (prelude).
// parameters: [0] "dryrun"|"write" (default dryrun); [1] request id; [2] optional flag "allowwarn".
// Files (prelude): manifests/VPP-ROUTE-T1.<mode>.<req>.progress.txt, .result.txt, .log.txt, + .restore.json.
// Return (prelude SwResult): line 1 'done= skipped= failed= req= VPP-ROUTE-T1 <MODE>' (done = pipe types edited / would edit, skipped = types already equal).
try
{
    string swG = SwInit("VPP-ROUTE-T1", @"C:\Users\Jeremy\swarm\24-071_Pacific_Edge_Laguna_Beach_PDB_Collaborative\manifests\"); if (swG != null) return swG;
    SwStage("dialog handler");
    SwDialogsOn();
    SwStage("document check");
    if (!document.IsWorkshared) return SwFail("non-workshared document " + document.Title);
    swG = SwDocGuard("PLMB-24220-VILLAGE"); if (swG != null) return swG;
    var app = document.Application;
    string[] typeNames = { "Domestic Cold Water", "Domestic Hot Water", "Gravity Flow - Sanitary Tee", "Gravity Flow - Trap", "Gravity Flow - Wye 45 deg", "Gravity Flow - Wye Combo 8th Bend", "PVC - DWV" };
    var openDocs = app.Documents.Cast<Document>().ToList();
    Document src = openDocs.FirstOrDefault(d => !d.IsLinked && !d.IsFamilyDocument && SwNorm(d.Title.Replace(".rvt", "")) == "PLMB-24220-R25");
    if (src == null) return SwFail("R25 not open: " + string.Join(" | ", openDocs.Select(d => d.Title)));
    var pre = new List<string>(); var hand = new List<string>();
    var ic = System.Globalization.CultureInfo.InvariantCulture;
    RoutingPreferenceRuleGroupType[] grpTypes = { RoutingPreferenceRuleGroupType.Segments, RoutingPreferenceRuleGroupType.Elbows, RoutingPreferenceRuleGroupType.Junctions, RoutingPreferenceRuleGroupType.Crosses,
        RoutingPreferenceRuleGroupType.Transitions, RoutingPreferenceRuleGroupType.Unions, RoutingPreferenceRuleGroupType.MechanicalJoints, RoutingPreferenceRuleGroupType.TransitionsRectangularToRound,
        RoutingPreferenceRuleGroupType.TransitionsRectangularToOval, RoutingPreferenceRuleGroupType.TransitionsOvalToRound, RoutingPreferenceRuleGroupType.Caps };
    // ---------------- signature helpers
    SwStage("signature helpers");
    Func<Document, ElementId, string> partKey = (d, id) =>
    {
        if (id == null || id.Value <= 0) return "N|";
        Element e = d.GetElement(id);
        FamilySymbol fs = e as FamilySymbol; if (fs != null) return "F|" + SwNorm(fs.FamilyName) + "|" + SwNorm(fs.Name);
        if (e is Autodesk.Revit.DB.Plumbing.PipeSegment) return "S|" + SwNorm(e.Name);
        return e == null ? "X|missing " + id.Value : "X|" + e.GetType().Name + "|" + SwNorm(e.Name);
    };
    Func<RoutingPreferenceRule, bool, string> critS = (r, full) =>
    {
        var cs = new List<string>();
        for (int i = 0; i < r.NumberOfCriteria; i++)
        {
            RoutingCriterionBase cb = r.GetCriterion(i); PrimarySizeCriterion ps = cb as PrimarySizeCriterion;
            if (ps != null) cs.Add(full ? "P" + ps.MinimumSize.ToString("R", ic) + "," + ps.MaximumSize.ToString("R", ic) : "P" + Math.Round(ps.MinimumSize, 6).ToString("R", ic) + "," + Math.Round(ps.MaximumSize, 6).ToString("R", ic));
            else cs.Add("C:" + (cb == null ? "null" : cb.GetType().Name));
        }
        return string.Join("&", cs);
    };
    Func<Document, Autodesk.Revit.DB.Plumbing.PipeType, RoutingPreferenceRuleGroupType, string> grpSig = (d, pt, g) =>
    {
        RoutingPreferenceManager m = pt.RoutingPreferenceManager; if (m == null) return "nomgr";
        int n; try { n = m.GetNumberOfRules(g); } catch (Exception) { return "na"; }
        var l = new List<string>(); for (int i = 0; i < n; i++) { RoutingPreferenceRule r = m.GetRule(g, i); l.Add(partKey(d, r.MEPPartId) + "@" + critS(r, false) + "@" + SwNorm(r.Description)); }
        return string.Join(";", l);
    };
    Func<Document, Autodesk.Revit.DB.Plumbing.PipeType, string> ptSig = (d, pt) =>
    {
        RoutingPreferenceManager m = pt.RoutingPreferenceManager;
        return "J=" + (m == null ? "?" : m.PreferredJunctionType.ToString()) + "|" + string.Join("|", grpTypes.Select(g => ((int)g) + ":" + grpSig(d, pt, g)));
    };
    Func<string, string, string> firstDiff = (a, b) =>
    {
        a = a ?? ""; b = b ?? ""; int i = 0, n = Math.Min(a.Length, b.Length); while (i < n && a[i] == b[i]) i++;
        int st = Math.Max(0, i - 20);
        return "@" + i + " R25'" + SwCut(a.Substring(Math.Min(st, a.Length)), 60) + "' tgt'" + SwCut(b.Substring(Math.Min(st, b.Length)), 60) + "'";
    };
    Func<Document, Autodesk.Revit.DB.Plumbing.PipeType, RoutingPreferenceRuleGroupType, int> grpN0 = (d, pt, g) => { try { return pt.RoutingPreferenceManager.GetNumberOfRules(g); } catch (Exception) { return -1; } };
    // ---------------- the 7 pipe types by name
    SwStage("pipe types");
    var sPTn = new FilteredElementCollector(src).OfClass(typeof(Autodesk.Revit.DB.Plumbing.PipeType)).Cast<Autodesk.Revit.DB.Plumbing.PipeType>().GroupBy(p => SwNorm(p.Name)).ToDictionary(g => g.Key, g => g.First());
    var tPTn = new FilteredElementCollector(document).OfClass(typeof(Autodesk.Revit.DB.Plumbing.PipeType)).Cast<Autodesk.Revit.DB.Plumbing.PipeType>().GroupBy(p => SwNorm(p.Name)).ToDictionary(g => g.Key, g => g.First());
    var pipeCnt = new Dictionary<long, int>();
    foreach (Element pe in new FilteredElementCollector(document).OfClass(typeof(Autodesk.Revit.DB.Plumbing.Pipe)))
    { long tid0 = pe.GetTypeId().Value; int c0; pipeCnt.TryGetValue(tid0, out c0); pipeCnt[tid0] = c0 + 1; }
    var symMap = new FilteredElementCollector(document).OfClass(typeof(FamilySymbol)).Cast<FamilySymbol>().GroupBy(f => SwNorm(f.FamilyName) + "|" + SwNorm(f.Name)).ToDictionary(g => g.Key, g => g.First().Id);
    var segMap = new FilteredElementCollector(document).OfClass(typeof(Autodesk.Revit.DB.Plumbing.PipeSegment)).Cast<Element>().GroupBy(x => SwNorm(x.Name)).ToDictionary(g => g.Key, g => g.First().Id);
    var edS = new List<Autodesk.Revit.DB.Plumbing.PipeType>(); var edT = new List<long>(); var edName = new List<string>(); var edGroups = new List<List<RoutingPreferenceRuleGroupType>>();
    var edJunc = new List<bool>(); var edPre = new Dictionary<long, string>(); var sameL = new List<string>(); var handGroups = new Dictionary<string, List<RoutingPreferenceRuleGroupType>>();
    var changed = new List<string>(); var vilPipes = new List<string>();
    foreach (string tn0 in typeNames)
    {
        Autodesk.Revit.DB.Plumbing.PipeType tpt, spt;
        if (!tPTn.TryGetValue(SwNorm(tn0), out tpt)) { pre.Add("pipe type '" + tn0 + "' not in VILLAGE"); continue; }
        if (!sPTn.TryGetValue(SwNorm(tn0), out spt)) { pre.Add("pipe type '" + tn0 + "' not in R25"); continue; }
        int pc; pipeCnt.TryGetValue(tpt.Id.Value, out pc); vilPipes.Add(tn0 + "=" + pc);
        RoutingPreferenceManager sm = spt.RoutingPreferenceManager, tm = tpt.RoutingPreferenceManager;
        if (sm == null || tm == null) { hand.Add(tn0 + ": no routing manager"); continue; }
        var gl = new List<RoutingPreferenceRuleGroupType>(); bool jDiff = sm.PreferredJunctionType != tm.PreferredJunctionType;
        foreach (RoutingPreferenceRuleGroupType g in grpTypes)
        {
            int sn; try { sn = sm.GetNumberOfRules(g); } catch (Exception) { continue; }
            if (grpSig(src, spt, g) == grpSig(document, tpt, g)) continue;
            var why = new List<string>();
            for (int i = 0; i < sn; i++)
            {
                RoutingPreferenceRule r = sm.GetRule(g, i); string key = partKey(src, r.MEPPartId);
                if (key.StartsWith("F|") && !symMap.ContainsKey(key.Substring(2))) why.Add("type " + key.Substring(2));
                else if (key.StartsWith("S|") && !segMap.ContainsKey(key.Substring(2))) why.Add("segment " + key.Substring(2));
                else if (key.StartsWith("X|")) why.Add(key);
                for (int c = 0; c < r.NumberOfCriteria; c++) if (!(r.GetCriterion(c) is PrimarySizeCriterion)) why.Add("criterion #" + i + "." + c + " not PrimarySize");
            }
            if (why.Count > 0)
            {
                List<RoutingPreferenceRuleGroupType> hg; if (!handGroups.TryGetValue(tpt.Name, out hg)) { hg = new List<RoutingPreferenceRuleGroupType>(); handGroups[tpt.Name] = hg; }
                hg.Add(g); hand.Add(tpt.Name + " " + g + ": VILLAGE lacks " + SwCut(string.Join(", ", why.Distinct().Take(3)), 120) + " (group untouched)"); continue;
            }
            gl.Add(g);
            changed.Add(tn0 + ":" + g + " " + grpN0(document, tpt, g) + "->" + sn);
            SwLog("DIFF " + tpt.Name + " " + g + " rules VILLAGE " + grpN0(document, tpt, g) + " -> R25 " + sn + " " + firstDiff(grpSig(src, spt, g), grpSig(document, tpt, g)));
        }
        if (jDiff) changed.Add(tn0 + ":Junction " + tm.PreferredJunctionType + "->" + sm.PreferredJunctionType);
        if (gl.Count == 0 && !jDiff) { sameL.Add(tpt.Name); continue; }
        edS.Add(spt); edT.Add(tpt.Id.Value); edName.Add(tpt.Name); edGroups.Add(gl); edJunc.Add(jDiff); edPre[tpt.Id.Value] = ptSig(document, tpt);
        SwLog("EDIT " + tpt.Name + " (" + pc + " VILLAGE pipes) groups [" + string.Join(",", gl) + "]" + (jDiff ? " junction " + tm.PreferredJunctionType + "->" + sm.PreferredJunctionType : ""));
    }
    SwStage("checkout");
    var borrowed = SwBorrowed(edT.Select(x => new ElementId(x)));
    if (borrowed.Count > 0) pre.Add("borrowed by another user (editing would raise a dialog): " + SwCut(string.Join(", ", borrowed.Take(6)), 240));
    int wouldEdit = edT.Count, skipN = sameL.Count, grpN = edGroups.Sum(x => x.Count);
    string modelWide = "NOTE model-wide: these pipe types also serve the Village buildings (VILLAGE pipes per type: " + string.Join(", ", vilPipes) + ")";
    string planLine = "plan: edit " + edT.Count + " (groups " + grpN + ", junction changes " + edJunc.Count(x => x) + ") same " + sameL.Count + " hand groups " + hand.Count + " | would_edit=" + wouldEdit;
    SwLog(planLine); SwLog(modelWide); foreach (string h in hand) SwLog("HAND " + h); foreach (string c in changed) SwLog("CHANGE " + c);
    string tail = "changed(" + changed.Count + "): " + SwCut(string.Join("; ", changed), 700) + "\nsame[" + SwCut(string.Join("; ", sameL), 200) + "]\nhand(" + hand.Count + "): " + SwCut(string.Join("; ", hand), 300) + "\n" + SwCut(modelWide, 330);
    if (pre.Count > 0) return SwResult("NO_GO VPP-ROUTE-T1: " + SwCut(string.Join(" | ", pre.Take(6)), 520), 0, skipN, pre.Count, planLine + "\n" + tail);
    if (wouldEdit == 0)
        return SwResult((hand.Count == 0 ? "NO_CHANGE_NEEDED VPP-ROUTE-T1: the 7 pipe types already equal R25" : "NO_EDIT_POSSIBLE VPP-ROUTE-T1: nothing editable, " + hand.Count + " HAND group(s)") + " (skipped " + skipN + ")", 0, skipN, hand.Count == 0 ? 0 : 1, planLine + "\n" + tail);
    // ---------------- restore.json (before the Transaction)
    SwStage("restore.json");
    var rules = new List<string>();
    for (int q = 0; q < edT.Count; q++)
    {
        var tpt = document.GetElement(new ElementId(edT[q])) as Autodesk.Revit.DB.Plumbing.PipeType; RoutingPreferenceManager m = tpt.RoutingPreferenceManager;
        rules.Add("J\t" + tpt.Name + "\t" + m.PreferredJunctionType.ToString());
        foreach (RoutingPreferenceRuleGroupType g in grpTypes)
        {
            int n; try { n = m.GetNumberOfRules(g); } catch (Exception) { continue; }
            rules.Add("G\t" + tpt.Name + "\t" + g + "\t" + n);
            for (int i = 0; i < n; i++) { RoutingPreferenceRule r = m.GetRule(g, i); rules.Add("R\t" + tpt.Name + "\t" + g + "\t" + i + "\t" + partKey(document, r.MEPPartId) + "\t" + (r.Description ?? "") + "\t" + critS(r, true)); }
        }
    }
    string rErr = SwWriteOut(".restore.json", "{\"task\":\"VPP-ROUTE-T1\",\"run_id\":\"20261130-VPP\",\"req\":" + SwQ(swReq) + ",\"mode\":" + SwQ(swMode) + ",\"utc\":\"" + DateTime.UtcNow.ToString("o") + "\",\"target\":" + SwQ(document.Title) + ","
        + "\"note\":\"BEFORE routing rules (J/G/R lines, full precision) of every pipe type VPP-ROUTE-T1 edits; VPP-ROUTE-T1.cleanup.cs restores them by name.\","
        + "\"pipe_types\":" + SwIds(edT) + ",\"pipe_type_names\":[" + string.Join(",", edName.Select(SwQ)) + "],\"rules\":[" + string.Join(",", rules.Select(SwQ)) + "]}");
    if (rErr != null) return SwFail(rErr);
    // ======================= SwTx: set (act), Regenerate, compare with R25 (measure); dry -> RollBack + re-read (reread)
    var bad = new List<string>(); int ptDone = 0, grpDone = 0, ruleAdded = 0;
    var tr = SwTx("VPP-ROUTE-T1", () =>
    {
        SwStage("routing");
        for (int q = 0; q < edS.Count && bad.Count == 0; q++)
        {
            SwProgress("edit " + edName[q]);
            var spt = edS[q]; var tpt = document.GetElement(new ElementId(edT[q])) as Autodesk.Revit.DB.Plumbing.PipeType;
            RoutingPreferenceManager sm = spt.RoutingPreferenceManager, tm = tpt == null ? null : tpt.RoutingPreferenceManager;
            if (sm == null || tm == null) { bad.Add("no routing manager " + edName[q]); continue; }
            try { if (tm.PreferredJunctionType != sm.PreferredJunctionType) tm.PreferredJunctionType = sm.PreferredJunctionType; }
            catch (Exception exj) { bad.Add("junction type " + edName[q] + ": " + SwCut(exj.Message, 100)); continue; }
            foreach (RoutingPreferenceRuleGroupType g in edGroups[q])
            {
                int sn = sm.GetNumberOfRules(g), tn = tm.GetNumberOfRules(g);
                var nrs = new List<RoutingPreferenceRule>(); bool ok = true;
                for (int i = 0; i < sn && ok; i++)
                {
                    RoutingPreferenceRule r = sm.GetRule(g, i); string key = partKey(src, r.MEPPartId); ElementId tid = null;
                    if (key == "N|") tid = ElementId.InvalidElementId;
                    else if (key.StartsWith("F|")) { ElementId x; if (symMap.TryGetValue(key.Substring(2), out x)) tid = x; }
                    else if (key.StartsWith("S|")) { ElementId x; if (segMap.TryGetValue(key.Substring(2), out x)) tid = x; }
                    if (tid == null) { ok = false; bad.Add("rule part not in target " + edName[q] + " " + g + " #" + i + " " + key); break; }
                    var nr = new RoutingPreferenceRule(tid, r.Description ?? "");
                    for (int c = 0; c < r.NumberOfCriteria; c++)
                    {
                        PrimarySizeCriterion ps = r.GetCriterion(c) as PrimarySizeCriterion;
                        if (ps == null) { ok = false; bad.Add("criterion not copyable " + edName[q] + " " + g + " #" + i); break; }
                        nr.AddCriterion(new PrimarySizeCriterion(ps.MinimumSize, ps.MaximumSize));
                    }
                    if (ok) nrs.Add(nr);
                }
                if (!ok) break;
                try { foreach (RoutingPreferenceRule nr in nrs) { tm.AddRule(g, nr); ruleAdded++; } for (int i = 0; i < tn; i++) tm.RemoveRule(g, 0); grpDone++; }
                catch (Exception exr2) { bad.Add("rules " + edName[q] + " " + g + ": " + exr2.GetType().Name + " " + SwCut(exr2.Message, 120)); break; }
            }
            ptDone++;
        }
        return bad.Count == 0 ? null : SwCut(string.Join(" | ", bad.Take(3)), 300);
    }, () =>
    {
        SwStage("measure");
        for (int q = 0; q < edS.Count; q++)
        {
            var tpt = document.GetElement(new ElementId(edT[q])) as Autodesk.Revit.DB.Plumbing.PipeType; if (tpt == null) { bad.Add("pipe type gone " + edName[q]); continue; }
            if (edS[q].RoutingPreferenceManager.PreferredJunctionType != tpt.RoutingPreferenceManager.PreferredJunctionType) bad.Add("junction differs after set " + edName[q]);
            List<RoutingPreferenceRuleGroupType> hg; handGroups.TryGetValue(edName[q], out hg);
            foreach (RoutingPreferenceRuleGroupType g in grpTypes)
            {
                if (hg != null && hg.Contains(g)) continue;
                string a = grpSig(src, edS[q], g), b = grpSig(document, tpt, g);
                if (a != b) bad.Add("group " + g + " differs after set " + edName[q] + " " + firstDiff(a, b));
            }
        }
        SwLog("measure: pipe types " + ptDone + " groups " + grpDone + " rules added " + ruleAdded);
        return bad.Count == 0 ? null : SwCut(string.Join(" | ", bad.Take(3)), 300);
    }, () =>
    {
        var pb = new List<string>();
        foreach (long id in edT)
        {
            try { var e2 = document.GetElement(new ElementId(id)) as Autodesk.Revit.DB.Plumbing.PipeType; if (e2 == null) pb.Add("pipe type missing " + id); else if (ptSig(document, e2) != edPre[id]) pb.Add("routing not restored " + e2.Name); }
            catch (Exception) { pb.Add("pipe type unreadable " + id); }
        }
        return pb.Count == 0 ? null : SwCut(string.Join("; ", pb.Take(5)), 400);
    });
    foreach (string s in bad) SwLog("BAD " + s);
    string meas = "pipe types " + ptDone + "/" + edT.Count + " groups " + grpDone + "/" + grpN + " rules added " + ruleAdded;
    string det = planLine + "\n" + tail + (bad.Count > 0 ? "\nBAD: " + SwCut(string.Join(" | ", bad.Take(5)), 400) : "");
    if (tr.State == "GO") return SwResult("DRYRUN GO VPP-ROUTE-T1: would_edit=" + wouldEdit + " | " + meas + " | rolled back, re-read clean", wouldEdit, skipN, 0, det);
    if (tr.State != "DONE") return SwResult(tr.State + " VPP-ROUTE-T1: " + tr.Why + " | " + meas, 0, skipN, Math.Max(1, bad.Count), det);
    SwStage("post-commit read");
    var post = new List<string>();
    for (int q = 0; q < edS.Count; q++)
    {
        try
        {
            var tpt = document.GetElement(new ElementId(edT[q])) as Autodesk.Revit.DB.Plumbing.PipeType; if (tpt == null) { post.Add("gone " + edName[q]); continue; }
            List<RoutingPreferenceRuleGroupType> hg; handGroups.TryGetValue(edName[q], out hg);
            foreach (RoutingPreferenceRuleGroupType g in grpTypes) { if (hg != null && hg.Contains(g)) continue; if (grpSig(src, edS[q], g) != grpSig(document, tpt, g)) post.Add(edName[q] + " " + g); }
            if (edS[q].RoutingPreferenceManager.PreferredJunctionType != tpt.RoutingPreferenceManager.PreferredJunctionType) post.Add(edName[q] + " junction");
        }
        catch (Exception) { post.Add("unreadable " + edName[q]); }
    }
    SwCleanup("VPP-ROUTE-T1.cleanup.cs [" + swOutBase + ".restore.json, dryrun|write, req]");
    SwIdList("changed", edT);  // full list in <outBase>.ids.txt (O95); the return only carries ids_file
    return SwResult((post.Count == 0 ? "WRITE DONE " : "WRITE DONE with post-read gaps ") + "VPP-ROUTE-T1: " + meas + (post.Count > 0 ? " gaps=" + SwCut(string.Join(";", post), 200) : ""), ptDone, skipN, post.Count, det);
}
catch (Exception ex) { return SwFailEx(ex); }
finally { SwRelease(); }
