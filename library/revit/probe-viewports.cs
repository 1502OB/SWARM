// swarm-lib probe-viewports v1 | transactionMode "none" (read-only) | library/revit/probe-viewports.cs, 2026-12-11
// Purpose: viewports and schedule instances on sheets: view name/type/template/scale, box centre and outline (sheet inches).
// Params: tag= title= sheets=<no.,no.|*> view=<id|name> sched=0|1 max= offset= cap=
// Send: send_code_to_revit {codeFile: "C:/Users/Jeremy/swarm/library/revit/probe-viewports.cs",
//   expectMarker: "// swarm-lib probe-viewports v1", transactionMode: "none",
//   parameters: ["tag=<task-id> s2", "title=<doc substring>", "sheets=P2.01,P2.02"]}
// Parameters: sheets= sheet numbers (comma-separated, exact, case-insensitive) or * for all (at least sheets= or view=);
//   view= only viewports of this view (id or exact name) on any sheet; sched=1 (default 1) also list ScheduleSheetInstances.
// Return: line 1 "<tag> PROBE-VIEWPORTS v1 done=<rows> skipped=<rows not listed> failed=<sheets not found>[ truncated n=<total>]"
//         line 2 {"marker","tag","doc","missing":[sheet numbers not found],
//           "rows":[{"sheet","k":"vp"|"sched","id","view","vname","vtype","tpl":template name|null,"scale":int|null,
//                    "det":detail number|null,"vptype":viewport type name|null,"c":[x,y] centre in,"box":[minx,miny,maxx,maxy] in,
//                    "rot":"None|Clockwise|Counterclockwise"|null}], "total","truncated","next"}
const string MARK = "PROBE-VIEWPORTS v1";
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
    string sref = Arg("sheets", "");
    string vref = Arg("view", "");
    if (sref.Length == 0 && vref.Length == 0) return Fail("give sheets=<numbers|*> or view=");
    bool sched = Arg("sched", "1") == "1";
    View only = null;
    if (vref.Length > 0) { only = ViewByRef(vref); if (only == null) return Fail("view not found: " + vref); }
    var all = new FilteredElementCollector(doc).OfClass(typeof(ViewSheet)).Cast<ViewSheet>().Where(s => !s.IsPlaceholder).ToList();
    var sheets = new List<ViewSheet>();
    var missing = new List<string>();
    if (sref == "*" || sref.Length == 0) sheets = all.OrderBy(s => s.SheetNumber).ToList();
    else
        foreach (string n in sref.Split(',').Select(x => x.Trim()).Where(x => x.Length > 0))
        {
            var s = all.FirstOrDefault(x => string.Equals(x.SheetNumber, n, StringComparison.OrdinalIgnoreCase));
            if (s == null) missing.Add(n); else sheets.Add(s);
        }
    string Box(Outline o) => o == null ? "null" : "[" + N(o.MinimumPoint.X * 12, 3) + "," + N(o.MinimumPoint.Y * 12, 3) + "," + N(o.MaximumPoint.X * 12, 3) + "," + N(o.MaximumPoint.Y * 12, 3) + "]";
    foreach (ViewSheet sh in sheets)
    {
        stage = "sheet " + sh.SheetNumber;
        foreach (ElementId vpid in sh.GetAllViewports())
        {
            Viewport vp = doc.GetElement(vpid) as Viewport;
            if (vp == null) continue;
            if (only != null && vp.ViewId != only.Id) continue;
            int i;
            if (!Next(out i)) continue;
            View v = doc.GetElement(vp.ViewId) as View;
            string tpl = v != null && v.ViewTemplateId != ElementId.InvalidElementId ? doc.GetElement(v.ViewTemplateId)?.Name : null;
            string det = vp.get_Parameter(BuiltInParameter.VIEWPORT_DETAIL_NUMBER)?.AsString();
            string vpt = doc.GetElement(vp.GetTypeId())?.Name;
            int scale = 0;
            try { scale = v == null ? 0 : v.Scale; } catch (Exception) { }
            Add(i, "{\"sheet\":" + Q(sh.SheetNumber) + ",\"k\":\"vp\",\"id\":" + vp.Id.Value + ",\"view\":" + vp.ViewId.Value
                + ",\"vname\":" + Q(Cut(v?.Name)) + ",\"vtype\":" + Q(v?.ViewType.ToString()) + ",\"tpl\":" + Q(tpl)
                + ",\"scale\":" + (scale > 0 ? scale.ToString() : "null") + ",\"det\":" + Q(det) + ",\"vptype\":" + Q(vpt)
                + ",\"c\":" + Pin(vp.GetBoxCenter()) + ",\"box\":" + Box(vp.GetBoxOutline()) + ",\"rot\":" + Q(vp.Rotation.ToString()) + "}");
        }
        if (!sched) continue;
        foreach (ScheduleSheetInstance si in new FilteredElementCollector(doc, sh.Id).OfClass(typeof(ScheduleSheetInstance)).Cast<ScheduleSheetInstance>())
        {
            if (si.IsTitleblockRevisionSchedule) continue;
            if (only != null && si.ScheduleId != only.Id) continue;
            int i;
            if (!Next(out i)) continue;
            BoundingBoxXYZ bb = si.get_BoundingBox(sh);
            string box = bb == null ? "null" : "[" + N(bb.Min.X * 12, 3) + "," + N(bb.Min.Y * 12, 3) + "," + N(bb.Max.X * 12, 3) + "," + N(bb.Max.Y * 12, 3) + "]";
            Add(i, "{\"sheet\":" + Q(sh.SheetNumber) + ",\"k\":\"sched\",\"id\":" + si.Id.Value + ",\"view\":" + si.ScheduleId.Value
                + ",\"vname\":" + Q(Cut(doc.GetElement(si.ScheduleId)?.Name)) + ",\"vtype\":\"Schedule\",\"tpl\":null,\"scale\":null,\"det\":null,\"vptype\":null"
                + ",\"c\":" + Pin(si.Point) + ",\"box\":" + box + ",\"rot\":" + Q(si.Rotation.ToString()) + "}");
        }
    }
    stage = "json";
    return Finish("\"missing\":[" + string.Join(",", missing.Select(Q)) + "]", "rows", missing.Count);
}
catch (Exception ex)
{
    return Fail(stage + ": " + ex.GetType().Name + ": " + ex.Message);
}
