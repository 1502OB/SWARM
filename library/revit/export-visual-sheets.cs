// Export several sheets, one Document.Export per sheet (sequential, never parallel), true paper size. transactionMode "none".
// parameters: ["dryrun"|"run", request ID, exact document title, stable document ID, absolute existing folder, "<no>,<no>,..", optional file suffix].
// One PDF per sheet: <folder>/<sheet number with '&', spaces and invalid file-name characters replaced by '_'><suffix>.pdf (library/revit/export-visual-sheet.cs protections, 2026-12-11).
// Every target path must be absent before anything is exported (the whole call refuses otherwise, nothing written); the dry run
// resolves every sheet uniquely and checks every path. Return: line 1 "<request id> done=<n> skipped=0 failed=<n>", then one line
// per sheet: "<request id> sheet=<no> bytes=<n> path=<pdf>" or "<request id> sheet=<no> error=<message> path=<pdf>".
string requestId = parameters != null && parameters.Length > 1 ? Convert.ToString(parameters[1]) : "";
string Failed(string message) => requestId + " done=0 skipped=0 failed=1 " + message;
if (parameters == null || (parameters.Length != 6 && parameters.Length != 7) || string.IsNullOrWhiteSpace(requestId))
    return Failed("expected phase, request id, document title and ID, folder, sheet numbers, [suffix]");
string phase = Convert.ToString(parameters[0]);
bool dry = phase == "dryrun";
if (!dry && phase != "run") return Failed("invalid phase");
if (!string.Equals(document.Title, Convert.ToString(parameters[2]), StringComparison.OrdinalIgnoreCase))
    return Failed("unexpected active document " + document.Title);

string folder = Convert.ToString(parameters[4]);
string suffix = parameters.Length == 7 ? Convert.ToString(parameters[6]) ?? "" : "";
var numbers = (Convert.ToString(parameters[5]) ?? "").Split(',').Select(x => x.Trim()).Where(x => x.Length > 0).ToList();
try
{
    string documentId = document.PathName;
    if (document.IsModelInCloud)
    {
        var model = document.GetCloudModelPath();
        documentId = "cloud:" + model.GetProjectGUID() + "/" + model.GetModelGUID();
    }
    else if (document.IsWorkshared)
    {
        var central = document.GetWorksharingCentralModelPath();
        if (central != null) documentId = ModelPathUtils.ConvertModelPathToUserVisiblePath(central);
    }
    string expectedId = Convert.ToString(parameters[3]);
    if (string.IsNullOrWhiteSpace(expectedId) || !string.Equals(documentId.Replace('\\', '/'),
            expectedId.Replace('\\', '/'), StringComparison.OrdinalIgnoreCase))
        return Failed("active document ID differs from the approved export");

    if (numbers.Count == 0) return Failed("no sheet numbers");
    if (numbers.Count != numbers.Distinct(StringComparer.OrdinalIgnoreCase).Count()) return Failed("duplicate sheet number in the list");
    if (!System.IO.Path.IsPathFullyQualified(folder) || !System.IO.Directory.Exists(folder))
        return Failed("expected an absolute existing export folder: " + folder);
    var bad = System.IO.Path.GetInvalidFileNameChars();
    if (suffix.IndexOf('&') >= 0 || suffix.IndexOfAny(bad) >= 0) return Failed("suffix has '&' or an invalid file-name character");
    string Safe(string n)
    {
        var sb = new System.Text.StringBuilder();
        foreach (char c in n) sb.Append(c == '&' || c == ' ' || Array.IndexOf(bad, c) >= 0 ? '_' : c);
        return sb.ToString();
    }

    var allSheets = new FilteredElementCollector(document).OfClass(typeof(ViewSheet)).Cast<ViewSheet>().Where(s => !s.IsPlaceholder).ToList();
    var plan = new List<Tuple<string, ViewSheet, string>>();
    var problems = new List<string>();
    var targets = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
    foreach (string number in numbers)
    {
        var hits = allSheets.Where(s => string.Equals(s.SheetNumber, number, StringComparison.OrdinalIgnoreCase)).Take(2).ToList();
        string path = System.IO.Path.Combine(folder, Safe(number) + suffix + ".pdf");
        if (hits.Count != 1) problems.Add("sheet number did not resolve uniquely: " + number);
        else if (!targets.Add(path)) problems.Add("two sheets map to the same file: " + path);
        else if (System.IO.File.Exists(path)) problems.Add("destination already exists: " + path);
        else plan.Add(Tuple.Create(number, hits[0], path));
    }
    if (problems.Count > 0) return Failed(string.Join("; ", problems.Take(6)));
    if (dry)
        return requestId + " done=0 skipped=0 failed=0 DRYRUN sheets=" + plan.Count + "\n"
            + string.Join("\n", plan.Select(p => requestId + " sheet=" + p.Item1 + " path=" + p.Item3));

    var lines = new List<string>();
    int done = 0, failed = 0;
    foreach (var p in plan)
    {
        string path = p.Item3;
        try
        {
            if (System.IO.File.Exists(path)) { failed++; lines.Add(requestId + " sheet=" + p.Item1 + " error=destination appeared before export path=" + path); continue; }
            var options = new PDFExportOptions();
            options.Combine = true;
            options.FileName = System.IO.Path.GetFileNameWithoutExtension(path);
            options.PaperFormat = ExportPaperFormat.Default;
            options.ZoomType = ZoomType.Zoom;
            options.ZoomPercentage = 100;
            options.HideCropBoundaries = true;
            options.HideScopeBoxes = true;
            options.HideReferencePlane = true;
            options.HideUnreferencedViewTags = true;
            options.StopOnError = true;
            if (!document.Export(folder, new List<ElementId> { p.Item2.Id }, options) || !System.IO.File.Exists(path))
            { failed++; lines.Add(requestId + " sheet=" + p.Item1 + " error=expected PDF was not exported path=" + path); continue; }
            long bytes = new System.IO.FileInfo(path).Length;
            if (bytes == 0) { failed++; lines.Add(requestId + " sheet=" + p.Item1 + " error=exported PDF is empty path=" + path); continue; }
            done++;
            lines.Add(requestId + " sheet=" + p.Item1 + " bytes=" + bytes + " path=" + path);
        }
        catch (Exception ex)
        {
            failed++;
            lines.Add(requestId + " sheet=" + p.Item1 + " error=" + ex.GetType().Name + ": " + ex.Message + " path=" + path);
        }
    }
    return requestId + " done=" + done + " skipped=0 failed=" + failed + "\n" + string.Join("\n", lines);
}
catch (Exception ex)
{
    return Failed(ex.GetType().Name + ": " + ex.Message);
}
