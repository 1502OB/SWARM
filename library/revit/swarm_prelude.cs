// ===== swarm prelude v2 (library/revit/swarm_prelude.cs; opt in with the line "// @prelude swarm", see PRELUDE.md) =====
// NOT a script: tools/revit_cs_check.py inserts these statements after a script's header comments for compile, lint and
// --emit-file. Every name starts with sw (values) or Sw (functions). Call SwInit first; return through SwResult/SwNoGo/SwFail/SwFailEx.
//   swMode / swDry / swReq / swFlags   parameters[0] lower-case ("dryrun" default; "write"|"run" = real, anything else is dry) /
//                                      !write&&!run / parameters[1] trimmed ("-" default) / parameters[2] lower-case ("" default)
//   SwArg(i)                           parameters[i] trimmed, "" when missing
//   SwFlag(name) / SwFlagValue(name)   swFlags has the token (split on , ; space) / value of "name=value" (null when absent)
//   SwInit(task, dir, extraModes...)   sets swTask and swOutBase = <dir>\<task>.<mode>.<req>; null, or a FAILED return for an unknown mode
//   SwDocGuard(parts...)               null when document.Title contains every part (case-insensitive), else a NO_GO return
//   SwStage(name)                      sets swStage (named by SwFail) and writes a progress line
//   SwNorm(s) / SwCut(s, n)            whitespace collapsed, trimmed, upper-case / capped to n chars with "..."
//   SwJ(s) / SwQ(s)                    JSON-escaped text / quoted JSON string
//   SwIds(ids, cap)                    "[1,2,3]" from ElementIds or numbers (cap 0 = all)
//   SwIdList(kind, ids)                records a full id list (e.g. "created", "changed", "deleted") for <outBase>.ids.txt only
//   SwProgress(s)                      appends "<utc> <s>" to <outBase>.progress.txt (survives a dialog / timeout, R126)
//   SwLog(s) / SwDetail(s)             full-log line (.log.txt only) / capped detail of the return (and the log)
//   SwCleanup(token)                   adds a cleanup_params token (return line 4, capped; full list in .ids.txt and .log.txt)
//   SwWriteOut(suffix, text)           writes <outBase><suffix> (e.g. ".restore.json"); null or the error text
//   SwBorrowed(ids)                    "id by owner" for each id OwnedByOtherUser or unreadable (R42); empty when not workshared
//   SwFailuresOn() / SwFailuresOff()   FailuresProcessing capture: swFailErr, swFailWarn, swFailTxt; errors -> ProceedWithRollBack
//   SwDialogsOn(autoOk...) / SwDialogsOff()  DialogBoxShowing capture: a dialog whose id equals or message contains an autoOk token
//                                      gets OverrideResult(1) (swDlgAutoOk); any other is cancelled (2) and listed in swDlgUnknown
//   SwTx(name, act, measure, reread)   own-Transaction run (R99, transactionMode "none"): act, Regenerate, measure; dry run or a
//                                      problem -> RollBack (status checked) + reread, else Commit. Returns (State, Why)
//   SwGroup(name, act, measure, reread) TransactionGroup run (R47/R134): act, Commit (must be Committed failureTotal=0), measure;
//                                      dry run or a problem -> group RollBack (checked) + reread, else Assimilate. Geometry/pipes/
//                                      deletes only: view/sheet/annotation edits use SwTx or a read-only dry run (R77/R86)
//                                      act/measure/reread: Func<string> returning null or "" when fine, else the problem text.
//                                      State: GO (dry, clean) | DONE (committed) | NO_GO (dry) | ROLLED_BACK (write) |
//                                      ROLLBACK_FAILED | FAILED (could not start)
//   swTxLine                           "commit: <status> failureTotal=<n> err=<e> warn=<w> rollback=<status>" of the last SwTx/SwGroup
//   SwResult(head, done, skipped, failed, detail)  the return (<= 2300 chars): 1 "done= skipped= failed= req=<req> <task> <MODE>",
//                                      2 head (GO/NO_GO/...), 3 meta (dlg/commit/failures), 4 "cleanup_params: ..." if any, capped
//                                      then "ids_file: <abs path>" (O95), capped detail, last line "done= skipped= failed=".
//                                      Writes .ids.txt FIRST (uncapped: head, cleanup_params, SwIdList lists, every detail
//                                      line; read it, not the capped return), then .result.txt (O67: the script owns it)
//                                      and .log.txt. A head starting "DRYRUN GO"/"GO" becomes NO_GO (done=0, failed>=1) when an
//                                      unknown dialog, a failure error or a warning (without flag allowwarn) was captured (R134).
//   SwNoGo(why, failed) / SwFail(msg) / SwFailEx(ex)  "NO_GO <task>: why" / "FAILED <task> @<stage>: msg" returns (failed=1)
//   SwRelease()                        unsubscribes both handlers and rolls back an open harness transaction (SwResult calls it;
//                                      also call it in the script's finally)
string swMode = (parameters != null && parameters.Length > 0 && parameters[0] != null && parameters[0].ToString().Trim() != "") ? parameters[0].ToString().Trim().ToLowerInvariant() : "dryrun";
bool swDry = swMode != "write" && swMode != "run";
string swReq = (parameters != null && parameters.Length > 1 && parameters[1] != null && parameters[1].ToString().Trim() != "") ? parameters[1].ToString().Trim() : "-";
string swFlags = (parameters != null && parameters.Length > 2 && parameters[2] != null) ? parameters[2].ToString().Trim().ToLowerInvariant() : "";
string swTask = "", swOutBase = null, swStage = "init", swTxLine = "";
var swLogL = new List<string>(); var swDetailL = new List<string>(); var swClean = new List<string>(); var swIdL = new List<string>();
var swFailTxt = new List<string>(); int swFailErr = 0, swFailWarn = 0; bool swFailOn = false;
var swDlgUnknown = new List<string>(); var swDlgSeen = new List<string>(); int swDlgAutoOk = 0; bool swDlgOn = false;
string[] swDlgOk = new string[0];
Autodesk.Revit.UI.UIApplication swUi = null;
Transaction swTxn = null; TransactionGroup swGrp = null;
string SwArg(int swI) => (parameters != null && parameters.Length > swI && parameters[swI] != null) ? parameters[swI].ToString().Trim() : "";
string SwCut(string swS, int swN) => (swS != null && swS.Length > swN) ? swS.Substring(0, Math.Max(0, swN - 3)) + "..." : (swS ?? "");
string SwNorm(string swS) => System.Text.RegularExpressions.Regex.Replace(swS ?? "", @"\s+", " ").Trim().ToUpperInvariant();
string SwJ(string swS) => (swS ?? "").Replace("\\", "\\\\").Replace("\"", "\\\"").Replace("\t", "\\t").Replace("\r", " ").Replace("\n", " ");
string SwQ(string swS) => "\"" + SwJ(swS) + "\"";
bool SwFlag(string swName) => swFlags.Split(new[] { ',', ';', ' ' }, StringSplitOptions.RemoveEmptyEntries).Any(swT => swT == swName.ToLowerInvariant());
string SwFlagValue(string swName)
{
    foreach (string swT in swFlags.Split(new[] { ',', ';', ' ' }, StringSplitOptions.RemoveEmptyEntries))
        if (swT.StartsWith(swName.ToLowerInvariant() + "=")) return swT.Substring(swName.Length + 1);
    return null;
}
string SwIds(System.Collections.IEnumerable swIds, int swCap = 0)
{
    var swL = new List<string>();
    if (swIds != null) foreach (object swO in swIds) { if (swCap > 0 && swL.Count >= swCap) { swL.Add("..."); break; } swL.Add(swO is ElementId ? ((ElementId)swO).Value.ToString() : Convert.ToString(swO, System.Globalization.CultureInfo.InvariantCulture)); }
    return "[" + string.Join(",", swL) + "]";
}
void SwProgress(string swS)
{
    if (swOutBase == null) return;
    try { System.IO.File.AppendAllText(swOutBase + ".progress.txt", DateTime.UtcNow.ToString("o") + " " + (swS ?? "").Replace("\r", " ").Replace("\n", " ") + "\n"); } catch (Exception) { }
}
void SwLog(string swS) { swLogL.Add(swS ?? ""); }
void SwDetail(string swS) { swDetailL.Add(swS ?? ""); swLogL.Add("DETAIL " + (swS ?? "")); }
void SwCleanup(string swS) { swClean.Add(swS ?? ""); }
void SwIdList(string swKind, System.Collections.IEnumerable swIds)
{
    int swN = 0; if (swIds != null) foreach (object swO in swIds) swN++;
    swIdL.Add((swKind ?? "ids").Replace("\r", " ").Replace("\n", " ") + " n=" + swN + " " + SwIds(swIds, 0));
}
void SwStage(string swS) { swStage = swS ?? ""; SwProgress("STARTED " + swStage); }
string SwWriteOut(string swSuffix, string swText)
{
    if (swOutBase == null) return "no output folder (SwInit not called)";
    try { System.IO.File.WriteAllText(swOutBase + swSuffix, swText ?? ""); return null; } catch (Exception swE) { return swE.GetType().Name + ": " + swE.Message; }
}
List<string> SwBorrowed(IEnumerable<ElementId> swIds)
{
    var swL = new List<string>();
    if (swIds == null || !document.IsWorkshared) return swL;
    foreach (ElementId swId in swIds)
    {
        try { string swOwner; if (WorksharingUtils.GetCheckoutStatus(document, swId, out swOwner) == CheckoutStatus.OwnedByOtherUser) swL.Add(swId.Value + " by " + swOwner); }
        catch (Exception swE) { swL.Add(swId.Value + " unreadable " + swE.GetType().Name); }
    }
    return swL;
}
EventHandler<Autodesk.Revit.DB.Events.FailuresProcessingEventArgs> swFailH = (swSnd, swEa) =>
{
    try
    {
        FailuresAccessor swFa = swEa.GetFailuresAccessor(); bool swHasErr = false;
        foreach (FailureMessageAccessor swFm in swFa.GetFailureMessages())
        {
            FailureSeverity swSv = swFm.GetSeverity();
            string swFid = ""; try { swFid = string.Join(",", swFm.GetFailingElementIds().Take(4).Select(swX => swX.Value.ToString())); } catch (Exception) { }
            if (swFailTxt.Count < 50) swFailTxt.Add(swSv + ": " + swFm.GetDescriptionText() + " [" + swFid + "] @" + swStage);
            if (swSv == FailureSeverity.Warning) swFailWarn++;
            else if (swSv != FailureSeverity.None) { swFailErr++; swHasErr = true; }
        }
        if (!swHasErr) return;
        FailureHandlingOptions swFo = swFa.GetFailureHandlingOptions(); swFo.SetClearAfterRollback(true); swFa.SetFailureHandlingOptions(swFo);
        swEa.SetProcessingResult(FailureProcessingResult.ProceedWithRollBack);
    }
    catch (Exception swE)
    {
        swFailErr++; swFailTxt.Add("HandlerException: " + swE.GetType().Name + " " + swE.Message);
        try { swEa.SetProcessingResult(FailureProcessingResult.ProceedWithRollBack); } catch (Exception) { }
    }
};
void SwFailuresOn() { if (swFailOn) return; document.Application.FailuresProcessing += swFailH; swFailOn = true; }
void SwFailuresOff() { if (!swFailOn) return; try { document.Application.FailuresProcessing -= swFailH; } catch (Exception) { } swFailOn = false; }
EventHandler<Autodesk.Revit.UI.Events.DialogBoxShowingEventArgs> swDlgH = (swSnd, swA) =>
{
    string swId = "?", swMsg = "";
    try { swId = swA.DialogId ?? "?"; } catch (Exception) { }
    try
    {
        var swTd = swA as Autodesk.Revit.UI.Events.TaskDialogShowingEventArgs; var swMb = swA as Autodesk.Revit.UI.Events.MessageBoxShowingEventArgs;
        if (swTd != null) swMsg = swTd.Message ?? ""; else if (swMb != null) swMsg = swMb.Message ?? "";
    }
    catch (Exception) { }
    swMsg = System.Text.RegularExpressions.Regex.Replace(swMsg, @"\s+", " ").Trim();
    bool swOk = swDlgOk.Any(swT => string.Equals(swT, swId, StringComparison.OrdinalIgnoreCase) || (swMsg.IndexOf(swT, StringComparison.OrdinalIgnoreCase) >= 0));
    string swAct;
    try { swA.OverrideResult(swOk ? 1 : 2); swAct = swOk ? "auto_ok (1)" : "cancelled (2)"; } catch (Exception swE) { swAct = "override failed (" + swE.Message + ")"; }
    if (swOk) swDlgAutoOk++; else if (!swDlgUnknown.Contains(swId)) swDlgUnknown.Add(swId);
    if (!swDlgSeen.Contains(swId) && swDlgSeen.Count < 8) swDlgSeen.Add(swId);
    swLogL.Add("DIALOG '" + swId + "' at " + swStage + " msg='" + SwCut(swMsg, 200) + "' -> " + swAct);
    SwProgress("DIALOG '" + swId + "' at " + swStage + " msg='" + SwCut(swMsg, 200) + "' -> " + swAct);
};
void SwDialogsOn(params string[] swAutoOk)
{
    swDlgOk = swAutoOk ?? new string[0];
    if (swDlgOn) return;
    swUi = new Autodesk.Revit.UI.UIApplication(document.Application); swUi.DialogBoxShowing += swDlgH; swDlgOn = true;
}
void SwDialogsOff() { if (!swDlgOn) return; try { swUi.DialogBoxShowing -= swDlgH; } catch (Exception) { } swDlgOn = false; }
void SwRelease()
{
    try { if (swTxn != null && swTxn.GetStatus() == TransactionStatus.Started) swTxn.RollBack(); } catch (Exception) { }
    try { if (swGrp != null && swGrp.GetStatus() == TransactionStatus.Started) swGrp.RollBack(); } catch (Exception) { }
    swTxn = null; swGrp = null;
    SwFailuresOff(); SwDialogsOff();
}
string SwResult(string swHead, int swDone, int swSkipped, int swFailed, string swDet = null)
{
    SwRelease();
    swHead = (swHead ?? "").Replace("\r", " ").Replace("\n", " ");
    if (swHead.StartsWith("DRYRUN GO") || swHead.StartsWith("GO"))
    {
        string swWhy = swDlgUnknown.Count > 0 ? "dialog(s) " + string.Join(",", swDlgUnknown)
            : swFailErr > 0 ? "failure errors " + swFailErr
            : (swFailWarn > 0 && !SwFlag("allowwarn")) ? "warnings " + swFailWarn + " (flag allowwarn)" : null;
        if (swWhy != null) { swHead = "NO_GO " + swTask + " " + swWhy + " | " + swHead; swDone = 0; swFailed = Math.Max(swFailed, 1); }
    }
    string swCounts = "done=" + swDone + " skipped=" + swSkipped + " failed=" + swFailed;
    string swIdsLine = "";
    if (swOutBase != null)
    {
        string swIdsPath = swOutBase + ".ids.txt";
        try { swIdsPath = System.IO.Path.GetFullPath(swIdsPath); } catch (Exception) { }
        try
        {
            System.IO.File.WriteAllText(swIdsPath, "req=" + swReq + " task=" + swTask + " mode=" + (swDry ? "DRYRUN" : swMode.ToUpperInvariant())
                + " utc=" + DateTime.UtcNow.ToString("o") + "\n" + swCounts + "\nhead: " + swHead
                + "\n---- cleanup_params (" + swClean.Count + ")\n" + string.Join(",", swClean)
                + "\n---- ids (" + swIdL.Count + " lists)\n" + string.Join("\n", swIdL)
                + "\n---- detail\n" + (swDet ?? "") + (swDetailL.Count > 0 ? ((swDet ?? "") == "" ? "" : "\n") + string.Join("\n", swDetailL) : "")
                + "\n---- failures (" + swFailTxt.Count + ")\n" + string.Join("\n", swFailTxt) + "\n---- end\n");
            swIdsLine = "ids_file: " + swIdsPath + "\n";
        }
        catch (Exception swE) { swIdsLine = "ids_file: none (" + swE.GetType().Name + ")\n"; }
    }
    string swMeta = "dlg auto_ok=" + swDlgAutoOk + " unknown=" + swDlgUnknown.Count + " ids=[" + string.Join(",", swDlgSeen) + "]"
        + (swTxLine != "" ? " | " + swTxLine : "") + " | failures err=" + swFailErr + " warn=" + swFailWarn
        + (swFailTxt.Count > 0 ? " (" + string.Join(" | ", swFailTxt.Take(2)) + ")" : "");
    string swTop = swCounts + " req=" + swReq + " " + swTask + " " + (swDry ? "DRYRUN" : swMode.ToUpperInvariant()) + "\n"
        + SwCut(swHead, 600) + "\n" + SwCut(swMeta.Replace("\r", " ").Replace("\n", " "), 400) + "\n"
        + (swClean.Count > 0 ? SwCut("cleanup_params: " + string.Join(",", swClean), 400) + "\n" : "") + swIdsLine;
    string swTail = "\n" + swCounts;
    string swBody = string.Join(" | ", swDetailL);
    if (!string.IsNullOrEmpty(swDet)) swBody = swDet + (swBody == "" ? "" : "\n" + swBody);
    swBody = SwCut(swBody.Replace("\r", " "), Math.Max(0, 2300 - swTop.Length - swTail.Length));
    string swAll = swTop + swBody + swTail;
    if (swAll.Length > 2300) swAll = swAll.Substring(0, 2300 - swTail.Length) + swTail;
    if (swOutBase != null)
    {
        try { System.IO.File.WriteAllText(swOutBase + ".result.txt", "req=" + swReq + " utc=" + DateTime.UtcNow.ToString("o") + "\n" + swAll + "\n"); } catch (Exception) { }
        try
        {
            System.IO.File.WriteAllText(swOutBase + ".log.txt", swAll + "\n---- detail\n" + (swDet ?? "") + "\n---- cleanup_params\n" + string.Join(",", swClean)
                + "\n---- failures\n" + string.Join("\n", swFailTxt) + "\n---- full log\n" + string.Join("\n", swLogL) + "\n");
        }
        catch (Exception) { }
        SwProgress("RETURN " + swCounts + " " + SwCut(swHead, 200));
    }
    return swAll;
}
string SwNoGo(string swWhy, int swFailed = 1) => SwResult("NO_GO " + swTask + ": " + swWhy, 0, 0, Math.Max(1, swFailed));
string SwFail(string swMsg) => SwResult("FAILED " + swTask + " @" + swStage + ": " + swMsg, 0, 0, 1);
string SwFailEx(Exception swE)
{
    Exception swIn = swE; while (swIn.InnerException != null && swIn is System.Reflection.TargetInvocationException) swIn = swIn.InnerException;
    return SwFail(swIn.GetType().Name + ": " + SwCut(swIn.Message, 400));
}
string SwInit(string swTaskId, string swDir, params string[] swExtraModes)
{
    swTask = swTaskId ?? "";
    string swSafeReq = System.Text.RegularExpressions.Regex.Replace(swReq, @"[^A-Za-z0-9_.-]", "_");
    if (!string.IsNullOrWhiteSpace(swDir))
        swOutBase = System.IO.Path.Combine(swDir, swTask + "." + System.Text.RegularExpressions.Regex.Replace(swMode, @"[^A-Za-z0-9_-]", "_") + "." + swSafeReq);
    SwProgress("STARTED " + swTask + " mode=" + swMode + " req=" + swReq);
    if (swMode != "dryrun" && swMode != "write" && swMode != "run" && !(swExtraModes ?? new string[0]).Contains(swMode))
        return SwResult("FAILED " + swTask + ": unknown mode '" + swMode + "' (dryrun|write|run" + ((swExtraModes ?? new string[0]).Length > 0 ? "|" + string.Join("|", swExtraModes) : "") + ")", 0, 0, 1);
    return null;
}
string SwDocGuard(params string[] swParts)
{
    string swTitle = document.Title ?? "";
    foreach (string swP in swParts ?? new string[0])
        if (swTitle.IndexOf(swP, StringComparison.OrdinalIgnoreCase) < 0) return SwNoGo("wrong document '" + swTitle + "' (needs '" + string.Join("' + '", swParts) + "')");
    return null;
}
(string State, string Why) SwRunTx(string swName, bool swUseGroup, Func<string> swAct, Func<string> swMeasure, Func<string> swReread)
{
    if (swAct == null || swReread == null) return ("FAILED", "act and reread are required (R77: re-read after every rollback)");
    if (document.IsModifiable) return ("FAILED", "the document is already in a transaction: SwTx/SwGroup need transactionMode \"none\"");
    var swProb = new List<string>();
    string swCommitS = "not committed", swRbS = "none", swState = null, swWhy = "";
    int swErr0 = swFailErr, swWarn0 = swFailWarn, swDlg0 = swDlgUnknown.Count;
    bool swOwnFail = !swFailOn, swAllowWarn = SwFlag("allowwarn");
    Func<string, string> swRun = (swWhat) =>
    {
        Func<string> swF = swWhat == "act" ? swAct : swMeasure;
        if (swF == null) return null;
        try { string swR = swF(); return string.IsNullOrEmpty(swR) ? null : swR; }
        catch (Exception swE) { return swWhat + " @" + swStage + ": " + swE.GetType().Name + ": " + SwCut(swE.Message, 300); }
    };
    Func<bool> swBack = () =>
    {
        bool swOk = true;
        try
        {
            if (swTxn != null && swTxn.GetStatus() == TransactionStatus.Started) { TransactionStatus swRs = swTxn.RollBack(); swRbS = "tx " + swRs; if (swRs != TransactionStatus.RolledBack) swOk = false; }
            if (swGrp != null && swGrp.GetStatus() == TransactionStatus.Started) { TransactionStatus swGs = swGrp.RollBack(); swRbS += " group " + swGs; if (swGs != TransactionStatus.RolledBack) swOk = false; }
        }
        catch (Exception swE) { swRbS += " rollback " + swE.GetType().Name + ": " + SwCut(swE.Message, 120); swOk = false; }
        string swRr = null;
        try { swRr = swReread(); } catch (Exception swE) { swRr = "reread " + swE.GetType().Name + ": " + SwCut(swE.Message, 200); }
        if (!string.IsNullOrEmpty(swRr)) { swOk = false; swRbS += " reread: " + SwCut(swRr, 300); }
        else swRbS += " reread clean";
        return swOk;
    };
    try
    {
        if (swOwnFail) SwFailuresOn();
        if (swUseGroup)
        {
            swGrp = new TransactionGroup(document, swName);
            TransactionStatus swGs0 = swGrp.Start();
            if (swGs0 != TransactionStatus.Started) { swState = "FAILED"; swWhy = "group start " + swGs0; return (swState, swWhy); }
        }
        swTxn = new Transaction(document, swName);
        TransactionStatus swTs0 = swTxn.Start();
        if (swTs0 != TransactionStatus.Started) { swBack(); swState = "FAILED"; swWhy = "transaction start " + swTs0; return (swState, swWhy); }
        FailureHandlingOptions swFho = swTxn.GetFailureHandlingOptions(); swFho.SetForcedModalHandling(false); swFho.SetClearAfterRollback(true); swTxn.SetFailureHandlingOptions(swFho);
        string swP = swRun("act"); if (swP != null) swProb.Add(swP);
        if (!swUseGroup)
        {
            if (swProb.Count == 0) { try { document.Regenerate(); } catch (Exception swE) { swProb.Add("regenerate: " + swE.Message); } }
            if (swProb.Count == 0) { swP = swRun("measure"); if (swP != null) swProb.Add(swP); }
            if (swDlgUnknown.Count > swDlg0) swProb.Add("dialog(s) " + string.Join(",", swDlgUnknown.Skip(swDlg0)));
            if (swDry || swProb.Count > 0)
            {
                bool swClean0 = swBack();
                swState = !swClean0 ? "ROLLBACK_FAILED" : swProb.Count > 0 ? (swDry ? "NO_GO" : "ROLLED_BACK") : "GO";
            }
            else
            {
                TransactionStatus swCs = swTxn.Commit();
                swCommitS = swCs + " failureTotal=" + ((swFailErr - swErr0) + (swFailWarn - swWarn0));
                if (swCs == TransactionStatus.Committed) swState = "DONE";
                else { swProb.Add("commit " + swCs); swState = swBack() ? "ROLLED_BACK" : "ROLLBACK_FAILED"; }
            }
        }
        else
        {
            if (swProb.Count == 0)
            {
                TransactionStatus swCs = swTxn.Commit();
                int swFe = swFailErr - swErr0, swFw = swFailWarn - swWarn0;
                swCommitS = swCs + " failureTotal=" + (swFe + swFw);
                if (swCs != TransactionStatus.Committed) swProb.Add("commit " + swCs);
                else if (swFe > 0 || (swFw > 0 && !swAllowWarn)) swProb.Add("failures at commit err=" + swFe + " warn=" + swFw + (swFe == 0 ? " (flag allowwarn)" : ""));
                if (swProb.Count == 0) { swP = swRun("measure"); if (swP != null) swProb.Add(swP); }
            }
            if (swDlgUnknown.Count > swDlg0) swProb.Add("dialog(s) " + string.Join(",", swDlgUnknown.Skip(swDlg0)));
            if (swDry || swProb.Count > 0)
            {
                bool swClean0 = swBack();
                swState = !swClean0 ? "ROLLBACK_FAILED" : swProb.Count > 0 ? (swDry ? "NO_GO" : "ROLLED_BACK") : "GO";
            }
            else
            {
                TransactionStatus swAs = swGrp.Assimilate();
                swRbS = "assimilated " + swAs;
                if (swAs == TransactionStatus.Committed) swState = "DONE";
                else { swProb.Add("group assimilate " + swAs); swState = swBack() ? "ROLLED_BACK" : "ROLLBACK_FAILED"; }
            }
        }
        swWhy = string.Join(" | ", swProb);
        return (swState, swWhy);
    }
    catch (Exception swE)
    {
        swProb.Add("harness @" + swStage + ": " + swE.GetType().Name + ": " + SwCut(swE.Message, 300));
        bool swClean1 = swBack();
        swState = swClean1 ? (swDry ? "NO_GO" : "ROLLED_BACK") : "ROLLBACK_FAILED"; swWhy = string.Join(" | ", swProb);
        return (swState, swWhy);
    }
    finally
    {
        try { if (swTxn != null && swTxn.GetStatus() == TransactionStatus.Started) swTxn.RollBack(); } catch (Exception) { }
        try { if (swGrp != null && swGrp.GetStatus() == TransactionStatus.Started) swGrp.RollBack(); } catch (Exception) { }
        swTxn = null; swGrp = null;
        if (swOwnFail) SwFailuresOff();
        swTxLine = "commit: " + swCommitS + " err=" + (swFailErr - swErr0) + " warn=" + (swFailWarn - swWarn0) + " rollback=" + swRbS;
        SwLog("TX " + swName + (swUseGroup ? " (group)" : "") + " state=" + swState + " " + swTxLine + (swProb.Count > 0 ? " problems: " + string.Join(" | ", swProb) : ""));
    }
}
(string State, string Why) SwTx(string swName, Func<string> swAct, Func<string> swMeasure, Func<string> swReread) => SwRunTx(swName, false, swAct, swMeasure, swReread);
(string State, string Why) SwGroup(string swName, Func<string> swAct, Func<string> swMeasure, Func<string> swReread) => SwRunTx(swName, true, swAct, swMeasure, swReread);
// ===== end swarm prelude v2 =====
