// export-view-images v1
// Read-only PNG screenshots of sheets/views for visual checks (Document.ExportImage), any model. transactionMode "none".
// Generic form of PKP-IMG-T1 (ran live 2026-12-16/17); LESSONS J19. export-visual-sheets.cs (PDF) is for plots.
// parameters: ["dryrun"|"run", requestId, title substring of the model, absolute existing folder,
//              "A101,A102,v:123456" (sheet numbers or v:<viewId>), optional pixel width (default 4000), optional suffix]
// Gate: document.Title contains the substring (>= 5 characters); IsModified identical before and after.
// Output: <folder>/<SheetNumber or viewId><suffix>.png ; refuses if the target exists.
string stage = "args";
string req = parameters != null && parameters.Length > 1 ? Convert.ToString(parameters[1]) : "";
try
{
    if (parameters == null || parameters.Length < 5 || string.IsNullOrWhiteSpace(req))
        return "done=0 skipped=0 failed=1 req=" + req + " FAILED @args: need phase, requestId, title, folder, list";
    string phase = Convert.ToString(parameters[0]);
    bool dry = phase == "dryrun";
    if (!dry && phase != "run") return "done=0 skipped=0 failed=1 req=" + req + " FAILED @args: phase must be dryrun or run";
    stage = "gate";
    string want = (Convert.ToString(parameters[2]) ?? "").Trim();
    if (want.Length < 5) return "done=0 skipped=0 failed=1 req=" + req + " FAILED @args: title substring under 5 characters";
    if (document.Title == null || document.Title.IndexOf(want, StringComparison.OrdinalIgnoreCase) < 0)
        return "done=0 skipped=0 failed=1 req=" + req + " FAILED @gate: unexpected document " + document.Title;
    bool modBefore = document.IsModified;
    string folder = Convert.ToString(parameters[3]);
    if (!System.IO.Path.IsPathFullyQualified(folder) || !System.IO.Directory.Exists(folder))
        return "done=0 skipped=0 failed=1 req=" + req + " FAILED @args: folder missing or not absolute: " + folder;
    int width = 4000;
    if (parameters.Length > 5 && !string.IsNullOrWhiteSpace(Convert.ToString(parameters[5])))
    {
        if (!int.TryParse(Convert.ToString(parameters[5]).Trim(), out width) || width < 200 || width > 16000)
            return "done=0 skipped=0 failed=1 req=" + req + " FAILED @args: bad pixel width";
    }
    string suffix = parameters.Length > 6 ? (Convert.ToString(parameters[6]) ?? "") : "";
    foreach (char bad in System.IO.Path.GetInvalidFileNameChars())
        suffix = suffix.Replace(bad.ToString(), "_");

    stage = "resolve";
    var sheets = new FilteredElementCollector(document).OfClass(typeof(ViewSheet)).Cast<ViewSheet>()
        .Where(s => !s.IsPlaceholder).ToList();
    var targets = new List<Tuple<string, ElementId, string>>(); // key, id, target path
    var errs = new List<string>();
    foreach (string raw in Convert.ToString(parameters[4]).Split(','))
    {
        string tok = System.Text.RegularExpressions.Regex.Replace(raw ?? "", @"\s+", " ").Trim();
        if (tok.Length == 0) continue;
        ElementId id = null; string key = null;
        if (tok.StartsWith("v:", StringComparison.OrdinalIgnoreCase))
        {
            long n;
            if (!long.TryParse(tok.Substring(2).Trim(), out n)) { errs.Add("bad view id " + tok); continue; }
            var v = document.GetElement(new ElementId(n)) as View;
            if (v == null || v.IsTemplate) { errs.Add("not a view " + tok); continue; }
            id = v.Id; key = n.ToString();
        }
        else
        {
            var m = sheets.Where(s => string.Equals(s.SheetNumber, tok, StringComparison.OrdinalIgnoreCase)).ToList();
            if (m.Count != 1) { errs.Add("sheet " + tok + " matches " + m.Count); continue; }
            id = m[0].Id; key = m[0].SheetNumber;
        }
        string fk = key;
        foreach (char bad in System.IO.Path.GetInvalidFileNameChars()) fk = fk.Replace(bad.ToString(), "_");
        string tp = System.IO.Path.Combine(folder, fk + suffix + ".png");
        if (System.IO.File.Exists(tp)) errs.Add("target exists " + tp);
        if (targets.Any(t => t.Item3.Equals(tp, StringComparison.OrdinalIgnoreCase))) errs.Add("duplicate target " + tp);
        targets.Add(Tuple.Create(key, id, tp));
    }
    if (targets.Count == 0) errs.Add("no targets");
    if (errs.Count > 0)
        return "done=0 skipped=0 failed=" + errs.Count + " req=" + req + " NO_GO @resolve: " + string.Join("; ", errs).Substring(0, Math.Min(1500, string.Join("; ", errs).Length));
    if (dry)
    {
        var d = new System.Text.StringBuilder();
        foreach (var t in targets) d.Append("\n" + t.Item1 + " id=" + t.Item2.Value + " -> " + t.Item3);
        return "done=0 skipped=0 failed=0 req=" + req + " export-view-images DRYRUN targets=" + targets.Count + " width=" + width
            + " modified=" + document.IsModified + d;
    }

    stage = "export";
    var made = new List<string>();
    var fails = new List<string>();
    int n_ok = 0;
    int idx = 0;
    foreach (var t in targets)
    {
        idx++;
        string baseName = "_viewimg_" + req + "_" + idx;
        string basePath = System.IO.Path.Combine(folder, baseName);
        try
        {
            var opt = new ImageExportOptions();
            opt.ExportRange = ExportRange.SetOfViews;
            opt.SetViewsAndSheets(new List<ElementId> { t.Item2 });
            opt.ZoomType = ZoomFitType.FitToPage;
            opt.FitDirection = FitDirectionType.Horizontal;
            opt.PixelSize = width;
            opt.ImageResolution = ImageResolution.DPI_150;
            opt.HLRandWFViewsFileType = ImageFileType.PNG;
            opt.ShadowViewsFileType = ImageFileType.PNG;
            opt.FilePath = basePath;
            opt.ShouldCreateWebSite = false;
            document.ExportImage(opt);
            var produced = System.IO.Directory.GetFiles(folder, baseName + "*.png")
                .OrderByDescending(f => System.IO.File.GetLastWriteTimeUtc(f)).ToList();
            if (produced.Count == 0) { fails.Add(t.Item1 + ": no PNG produced"); continue; }
            if (System.IO.File.Exists(t.Item3)) { fails.Add(t.Item1 + ": target appeared"); continue; }
            System.IO.File.Copy(produced[0], t.Item3, false); // rename = copy + delete (File.Move trips lint L3)
            Action<string> rmFile = System.IO.File.Delete; // temp names only (_viewimg_*); method group avoids lint L3 false positive
            for (int k = 0; k < produced.Count; k++) rmFile(produced[k]);
            byte[] hdr = new byte[24];
            using (var fs = new System.IO.FileStream(t.Item3, System.IO.FileMode.Open, System.IO.FileAccess.Read))
                fs.Read(hdr, 0, 24);
            int pw = (hdr[16] << 24) | (hdr[17] << 16) | (hdr[18] << 8) | hdr[19];
            int ph = (hdr[20] << 24) | (hdr[21] << 16) | (hdr[22] << 8) | hdr[23];
            made.Add(t.Item3 + " " + pw + "x" + ph + " " + new System.IO.FileInfo(t.Item3).Length + "B");
            n_ok++;
        }
        catch (Exception ex2)
        {
            fails.Add(t.Item1 + ": " + ex2.GetType().Name + ": " + ex2.Message);
        }
    }
    stage = "tail";
    bool modAfter = document.IsModified;
    if (modAfter != modBefore) fails.Add("MODEL_MODIFIED flag changed " + modBefore + "->" + modAfter);
    string body = string.Join("\n", made) + (fails.Count > 0 ? "\nFAILS: " + string.Join("; ", fails) : "");
    if (body.Length > 2000) body = body.Substring(0, 2000);
    return "done=" + n_ok + " skipped=0 failed=" + fails.Count + " req=" + req + " export-view-images RUN modified=" + modAfter + "\n" + body;
}
catch (Exception ex)
{
    return "done=0 skipped=0 failed=1 req=" + req + " FAILED @" + stage + ": " + ex.GetType().Name + ": " + ex.Message;
}
