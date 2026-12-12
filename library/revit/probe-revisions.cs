// swarm-lib probe-revisions v1 | transactionMode "none" (read-only) | library/revit/probe-revisions.cs, 2026-12-11
// Purpose: per sheet: revisions on the sheet (all + additional), revision clouds on the sheet or its views with their revision and tags.
// Params: tag= title= sheets=<no.,no.|*> rev=<revision id> clouds=0|1 table=0|1 max= offset= cap=
// Send: send_code_to_revit {codeFile: "C:/Users/Jeremy/swarm/library/revit/probe-revisions.cs",
//   expectMarker: "// swarm-lib probe-revisions v1", transactionMode: "none",
//   parameters: ["tag=<task-id> v2", "title=<doc substring>", "sheets=P2.01,P203", "rev=3276586"]}
// Parameters: sheets= sheet numbers (comma) or * (default *); rev= only clouds of this revision id; clouds=1 (default 1) list
//   cloud rows; table=1 (default 0) prepend the project revision table (id, seq, number, date, description, issued, visibility).
// Return: line 1 "<tag> PROBE-REVISIONS v1 done=<rows> skipped=<not listed> failed=<sheets not found>[ truncated n=<total>]"
//         line 2 {"marker","tag","doc","missing":[...],"revisions":[{"id","seq","no","date","desc","issued","vis"}] (table=1),
//           "rows":[{"k":"sheet","sheet","id","all":[rev ids],"addl":[rev ids],"cur":rev id|null,"clouds":n,"ctags":n} |
//                   {"k":"cloud","sheet","id","ov":owner view id,"onsheet":bool,"rev","revno","c":[x,y,z] bbox centre ft,
//                    "tags":[tag ids],"cm":Comments}],"total","truncated","next"}
const string MARK = "PROBE-REVISIONS v1";
var P = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
if (parameters != null)
    foreach (var o in parameters)
    {
        string s = Convert.ToString(o) ?? "";
        int k = s.IndexOf('=');
        if (k > 0) P[s.Substring(0, k).Trim()] = s.Substring(k + 1).Trim();
    }
string Arg(string key, string def) => P.TryGetValue(key, out var v) && v.Length > 0 ? v : def;
int IntArg(string key, int def) { int v; return int.TryParse(Arg(key, ""), out v) ? v : def; }
List<string> ListArg(string key, char sep) => Arg(key, "").Split(sep).Select(x => x.Trim()).Where(x => x.Length > 0).Distinct().ToList();
string Q(string s)
{
    if (s == null) return "null";
    var sb = new System.Text.StringBuilder("\"");
    foreach (char c in s)
    {
        if (c == '"') sb.Append("\\\"");
        else if (c == '\\') sb.Append("\\\\");
        else if (c == '\n') sb.Append("\\n");
        else if (c == '\r') sb.Append("\\r");
        else if (c == '\t') sb.Append("\\t");
        else if (c < 0x20) sb.Append("\\u" + ((int)c).ToString("x4"));
        else sb.Append(c);
    }
    return sb.Append('"').ToString();
}
string N(double d, int dp) => Math.Round(d, dp).ToString(System.Globalization.CultureInfo.InvariantCulture);
string Pt(XYZ p) => p == null ? "null" : "[" + N(p.X, 4) + "," + N(p.Y, 4) + "," + N(p.Z, 4) + "]";
string Pin(XYZ p) => p == null ? "null" : "[" + N(p.X * 12.0, 3) + "," + N(p.Y * 12.0, 3) + "]";
string tag = Arg("tag", "untagged");
string Fail(string msg) => tag + " " + MARK + " done=0 skipped=0 failed=1\n{\"marker\":" + Q(MARK) + ",\"tag\":" + Q(tag)
    + ",\"error\":" + Q(msg) + "}";
int strmax = Math.Max(8, IntArg("strmax", 80));
string Cut(string s) => s == null ? null : (s.Length > strmax ? s.Substring(0, strmax) + "~" : s);
string PVal(Parameter p)
{
    if (p == null || !p.HasValue) return "null";
    switch (p.StorageType)
    {
        case StorageType.String: return Q(Cut(p.AsString()));
        case StorageType.Double: return Q(Cut(p.AsValueString() ?? N(p.AsDouble(), 6)));
        case StorageType.Integer: return Q(Cut(p.AsValueString() ?? p.AsInteger().ToString()));
        case StorageType.ElementId:
            ElementId pid = p.AsElementId();
            string vs = p.AsValueString();
            return Q(Cut(string.IsNullOrEmpty(vs) ? pid.Value.ToString() : vs + " [" + pid.Value + "]"));
        default: return "null";
    }
}
List<long> Ids(string key)
{
    var r = new List<long>();
    foreach (string t in Arg(key, "").Split(new[] { ',', ' ', ';' }, StringSplitOptions.RemoveEmptyEntries))
    { long n; if (long.TryParse(t.Trim(), out n) && !r.Contains(n)) r.Add(n); }
    return r;
}
int max = Math.Max(400, IntArg("max", 2300));
int offset = Math.Max(0, IntArg("offset", 0));
int cap = Math.Max(1, IntArg("cap", 200));
string stage = "start";
try
{
    stage = "document guard";
    Document doc = document;
    string want = Arg("title", "");
    if (want.Length > 0 && (document.Title ?? "").IndexOf(want, StringComparison.OrdinalIgnoreCase) < 0)
    {
        doc = null;
        foreach (Document d in document.Application.Documents)
            if (!d.IsLinked && (d.Title ?? "").IndexOf(want, StringComparison.OrdinalIgnoreCase) >= 0) { doc = d; break; }
        if (doc == null) return Fail("no open document title contains " + want + " (active is " + document.Title + ")");
    }
    ViewSheet SheetByNumber(string num) => new FilteredElementCollector(doc).OfClass(typeof(ViewSheet)).Cast<ViewSheet>()
        .FirstOrDefault(s => string.Equals(s.SheetNumber, num, StringComparison.OrdinalIgnoreCase));
    View ViewByRef(string r)
    {
        long n;
        if (long.TryParse(r, out n)) return doc.GetElement(new ElementId(n)) as View;
        ViewSheet sh = SheetByNumber(r);
        if (sh != null) return sh;
        return new FilteredElementCollector(doc).OfClass(typeof(View)).Cast<View>().FirstOrDefault(v => v.Name == r);
    }
    string TypeName(Element e) { ElementType et = doc.GetElement(e.GetTypeId()) as ElementType; return et == null ? null : et.FamilyName + ": " + et.Name; }
    var items = new List<string>();
    int used = tag.Length + 300;
    bool trunc = false;
    int next = -1;
    int total = 0;
    bool Next(out int index) { index = total++; return !trunc && index >= offset; }
    void Add(int index, string item)
    {
        if (used + item.Length + 1 > max || items.Count >= cap) { trunc = true; next = index; return; }
        items.Add(item);
        used += item.Length + 1;
    }
    string Finish(string head, string listKey, int failed)
    {
        string json = "{\"marker\":" + Q(MARK) + ",\"tag\":" + Q(tag) + ",\"doc\":" + Q(doc.Title) + (head.Length > 0 ? "," + head : "")
            + ",\"" + listKey + "\":[" + string.Join(",", items) + "],\"total\":" + total + ",\"truncated\":" + (trunc ? "true" : "false")
            + ",\"next\":" + (next < 0 ? "null" : next.ToString()) + "}";
        return tag + " " + MARK + " done=" + items.Count + " skipped=" + (total - items.Count - Math.Min(offset, total)) + " failed=" + failed
            + (trunc ? " truncated n=" + total : "") + "\n" + json;
    }
    stage = "args";
    string sref = Arg("sheets", "*");
    long revFilter = 0;
    long.TryParse(Arg("rev", "0"), out revFilter);
    bool clouds = Arg("clouds", "1") == "1";
    bool table = Arg("table", "0") == "1";
    var all = new FilteredElementCollector(doc).OfClass(typeof(ViewSheet)).Cast<ViewSheet>().Where(s => !s.IsPlaceholder).ToList();
    var sheets = new List<ViewSheet>();
    var missing = new List<string>();
    if (sref == "*") sheets = all.OrderBy(s => s.SheetNumber).ToList();
    else foreach (string n in sref.Split(',').Select(x => x.Trim()).Where(x => x.Length > 0))
        {
            var s = all.FirstOrDefault(x => string.Equals(x.SheetNumber, n, StringComparison.OrdinalIgnoreCase));
            if (s == null) missing.Add(n); else sheets.Add(s);
        }
    stage = "revision table";
    string revs = "";
    if (table)
        revs = ",\"revisions\":[" + string.Join(",", Revision.GetAllRevisionIds(doc).Select(id => doc.GetElement(id) as Revision).Where(r => r != null).Select(r =>
            "{\"id\":" + r.Id.Value + ",\"seq\":" + r.SequenceNumber + ",\"no\":" + Q(r.RevisionNumber) + ",\"date\":" + Q(r.RevisionDate)
            + ",\"desc\":" + Q(Cut(r.Description)) + ",\"issued\":" + (r.Issued ? "true" : "false") + ",\"vis\":" + Q(r.Visibility.ToString()) + "}")) + "]";
    stage = "clouds";
    var allClouds = new FilteredElementCollector(doc).OfClass(typeof(RevisionCloud)).Cast<RevisionCloud>().ToList();
    var cloudTags = new Dictionary<long, List<long>>();
    foreach (IndependentTag t in new FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_RevisionCloudTags).WhereElementIsNotElementType().OfType<IndependentTag>())
        foreach (ElementId h in t.GetTaggedLocalElementIds())
        {
            if (!cloudTags.ContainsKey(h.Value)) cloudTags[h.Value] = new List<long>();
            cloudTags[h.Value].Add(t.Id.Value);
        }
    foreach (ViewSheet sh in sheets)
    {
        stage = "sheet " + sh.SheetNumber;
        var views = new HashSet<ElementId>(sh.GetAllPlacedViews()) { sh.Id };
        var mine = allClouds.Where(c => views.Contains(c.OwnerViewId) && (revFilter == 0 || c.RevisionId.Value == revFilter)).ToList();
        int ctags = mine.Sum(c => cloudTags.TryGetValue(c.Id.Value, out var l) ? l.Count : 0);
        ElementId cur = sh.GetCurrentRevision();
        int i;
        if (Next(out i))
            Add(i, "{\"k\":\"sheet\",\"sheet\":" + Q(sh.SheetNumber) + ",\"id\":" + sh.Id.Value + ",\"all\":[" + string.Join(",", sh.GetAllRevisionIds().Select(x => x.Value))
                + "],\"addl\":[" + string.Join(",", sh.GetAdditionalRevisionIds().Select(x => x.Value)) + "],\"cur\":" + (cur == ElementId.InvalidElementId ? "null" : cur.Value.ToString())
                + ",\"clouds\":" + mine.Count + ",\"ctags\":" + ctags + "}");
        if (!clouds) continue;
        foreach (RevisionCloud c in mine)
        {
            if (!Next(out i)) continue;
            BoundingBoxXYZ bb = c.get_BoundingBox(doc.GetElement(c.OwnerViewId) as View);
            XYZ ctr = bb == null ? null : (bb.Min + bb.Max) / 2.0;
            Revision r = doc.GetElement(c.RevisionId) as Revision;
            Add(i, "{\"k\":\"cloud\",\"sheet\":" + Q(sh.SheetNumber) + ",\"id\":" + c.Id.Value + ",\"ov\":" + c.OwnerViewId.Value + ",\"onsheet\":" + (c.OwnerViewId == sh.Id ? "true" : "false")
                + ",\"rev\":" + c.RevisionId.Value + ",\"revno\":" + Q(r?.RevisionNumber) + ",\"c\":" + Pt(ctr)
                + ",\"tags\":[" + (cloudTags.TryGetValue(c.Id.Value, out var tl) ? string.Join(",", tl.Take(4)) : "") + "],\"cm\":"
                + PVal(c.get_Parameter(BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS)) + "}");
        }
    }
    stage = "json";
    return Finish("\"missing\":[" + string.Join(",", missing.Select(Q)) + "]" + revs, "rows", missing.Count);
}
catch (Exception ex)
{
    return Fail(stage + ": " + ex.GetType().Name + ": " + ex.Message);
}
