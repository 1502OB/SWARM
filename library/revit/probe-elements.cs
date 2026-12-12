// swarm-lib probe-elements v1 | transactionMode "none" (read-only) | library/revit/probe-elements.cs, 2026-12-11
// Purpose: elements of chosen categories/classes visible in (or owned by) one view or sheet, with chosen parameters.
// Params: tag= title= view=<id|exact name|sheet no.> cat=OST_A|OST_B cls=TextNote|Pipe owned=1 type=<substr> params=A|B ids= max= offset= cap=
// Send: send_code_to_revit {codeFile: "C:/Users/Jeremy/swarm/library/revit/probe-elements.cs",
//   expectMarker: "// swarm-lib probe-elements v1", transactionMode: "none",
//   parameters: ["tag=<task-id> s3", "title=<doc substring>", "view=1934042", "cat=OST_PipeCurves|OST_PipeFitting", "params=Size|System Type"]}
// Parameters (strings "key=value", any order, keys case-insensitive; unknown keys ignored):
//   tag=      echoed first on line 1          title=  pick the open (non-link) document whose Title contains it; else fail
//   view=     required unless ids=: element id, exact view name, or a sheet number (the sheet view)
//   cat=      BuiltInCategory names separated by '|' ("OST_" optional); cls= .NET class names ('|'); at least one of view/cat/cls/ids
//   owned=1   only view-specific elements owned by the view (OwnerViewId == view) instead of everything visible in it
//   type=     keep elements whose "Family: Type" name contains it (case-insensitive)
//   params=   parameter names ('|'), instance first then type; ids= restrict to these element ids
//   max= (2300) return budget chars, cap= (200) max elements listed, offset= paging, strmax= (80) string cut
// Return: line 1 "<tag> PROBE-ELEMENTS v1 done=<listed> skipped=<not listed> failed=<0|1>[ truncated n=<total>]"
//         line 2 {"marker","tag","doc","view":{"id","name","cls"}|null,"counts":{"<category>":n,..},
//           "elements":[{"id","cat","cls","type","lvl","ov":owner view id|absent,"loc":{"pt"}|{"p0","p1"}|null,"p":{name:value|null}}],
//           "total","truncated","next"}   counts cover every match (not only the listed page); feet, 4 dp
const string MARK = "PROBE-ELEMENTS v1";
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
    View view = null;
    string vref = Arg("view", "");
    if (vref.Length > 0) { view = ViewByRef(vref); if (view == null) return Fail("view not found: " + vref); }
    var cats = new List<ElementId>();
    foreach (string c in ListArg("cat", '|'))
    {
        BuiltInCategory bic;
        string cn = c.StartsWith("OST_", StringComparison.OrdinalIgnoreCase) ? c : "OST_" + c;
        if (!Enum.TryParse(cn, true, out bic)) return Fail("unknown category " + c);
        cats.Add(new ElementId(bic));
    }
    var classes = ListArg("cls", '|');
    var idList = Ids("ids");
    if (view == null && cats.Count == 0 && classes.Count == 0 && idList.Count == 0) return Fail("give view=, cat=, cls= or ids=");
    bool owned = Arg("owned", "0") == "1";
    string tfilter = Arg("type", "");
    var pnames = ListArg("params", '|').Take(20).ToList();

    stage = "collect";
    IEnumerable<Element> src;
    if (idList.Count > 0) src = idList.Select(n => doc.GetElement(new ElementId(n))).Where(e => e != null);
    else if (view != null && !owned) src = new FilteredElementCollector(doc, view.Id).WhereElementIsNotElementType().ToElements();
    else src = new FilteredElementCollector(doc).WhereElementIsNotElementType().ToElements();
    var counts = new SortedDictionary<string, int>();
    foreach (Element e in src)
    {
        if (owned && view != null && e.OwnerViewId != view.Id) continue;
        if (cats.Count > 0 && (e.Category == null || !cats.Contains(e.Category.Id))) continue;
        if (classes.Count > 0 && !classes.Any(c => string.Equals(c, e.GetType().Name, StringComparison.OrdinalIgnoreCase))) continue;
        if (cats.Count == 0 && classes.Count == 0 && idList.Count == 0 && e.Category == null) continue;
        string tn = TypeName(e);
        if (tfilter.Length > 0 && (tn ?? "").IndexOf(tfilter, StringComparison.OrdinalIgnoreCase) < 0) continue;
        string cname = e.Category?.Name ?? e.GetType().Name;
        counts[cname] = counts.TryGetValue(cname, out int cc) ? cc + 1 : 1;
        int i;
        if (!Next(out i)) continue;
        stage = "element " + e.Id.Value;
        var sb = new System.Text.StringBuilder();
        sb.Append("{\"id\":").Append(e.Id.Value).Append(",\"cat\":").Append(Q(e.Category?.Name)).Append(",\"cls\":").Append(Q(e.GetType().Name))
          .Append(",\"type\":").Append(Q(Cut(tn)));
        string lvl = null;
        if (e.LevelId != null && e.LevelId != ElementId.InvalidElementId) lvl = doc.GetElement(e.LevelId)?.Name;
        else if (e is MEPCurve mc && mc.ReferenceLevel != null) lvl = mc.ReferenceLevel.Name;
        sb.Append(",\"lvl\":").Append(Q(lvl));
        if (e.OwnerViewId != null && e.OwnerViewId != ElementId.InvalidElementId) sb.Append(",\"ov\":").Append(e.OwnerViewId.Value);
        string loc = "null";
        if (e.Location is LocationPoint lp) loc = "{\"pt\":" + Pt(lp.Point) + "}";
        else if (e.Location is LocationCurve lc && lc.Curve != null && lc.Curve.IsBound)
            loc = "{\"p0\":" + Pt(lc.Curve.GetEndPoint(0)) + ",\"p1\":" + Pt(lc.Curve.GetEndPoint(1)) + "}";
        sb.Append(",\"loc\":").Append(loc);
        if (pnames.Count > 0)
        {
            Element et = doc.GetElement(e.GetTypeId());
            sb.Append(",\"p\":{").Append(string.Join(",", pnames.Select(pn =>
            {
                Parameter p = e.LookupParameter(pn) ?? et?.LookupParameter(pn);
                return Q(pn) + ":" + (p == null ? "\"<none>\"" : PVal(p));
            }))).Append("}");
        }
        sb.Append("}");
        Add(i, sb.ToString());
    }
    stage = "json";
    string head = "\"view\":" + (view == null ? "null" : "{\"id\":" + view.Id.Value + ",\"name\":" + Q(view.Name) + ",\"cls\":" + Q(view.GetType().Name) + "}")
        + ",\"counts\":{" + string.Join(",", counts.Take(40).Select(kv => Q(kv.Key) + ":" + kv.Value)) + "}";
    return Finish(head, "elements", 0);
}
catch (Exception ex)
{
    return Fail(stage + ": " + ex.GetType().Name + ": " + ex.Message);
}
