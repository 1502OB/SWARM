// swarm-lib probe-pipes v1 | transactionMode "none" (read-only) | library/revit/probe-pipes.cs, 2026-12-11
// Purpose: pipes, fittings and accessories (by ids, or visible in a view) with size, system, level, end points, slope and connectors.
// Params: tag= title= ids=<ids> view=<id|name> system=<substr> size=<substr> cats=pipe|fitting|accessory conn=0|1 max= offset= cap=
// Send: send_code_to_revit {codeFile: "C:/Users/Jeremy/swarm/library/revit/probe-pipes.cs",
//   expectMarker: "// swarm-lib probe-pipes v1", transactionMode: "none",
//   parameters: ["tag=<task-id> v3", "title=<doc substring>", "view=3423557", "system=Domestic Cold", "conn=1"]}
// Parameters: ids= element ids (any of the three categories) or view= (everything of those categories visible in the view);
//   system= keep rows whose system type name or abbreviation contains it; size= keep rows whose size string contains it
//   (e.g. 4"); cats= default pipe|fitting|accessory; conn=1 adds connector rows (diameter in, connected owner ids).
// Return: line 1 "<tag> PROBE-PIPES v1 done=<rows> skipped=<not listed> failed=<ids not found>[ truncated n=<total>]"
//         line 2 {"marker","tag","doc","missing":[ids],"counts":{"pipe","fitting","accessory","open_ends"},
//           "rows":[{"id","k":"pipe"|"fitting"|"accessory","type":"Family: Type","size":RBS_CALCULATED_SIZE,"dia_in":number|null (pipes),
//                    "sys":system type name,"abbr":system abbreviation,"lvl","p0","p1" (pipes, ft) | "pt" (fittings),
//                    "slope_pct":number|null,"open":free end connectors,"conn":[{"dia","to":[ids]}]}],"total","truncated","next"}
const string MARK = "PROBE-PIPES v1";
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
    var idList = Ids("ids");
    string vref = Arg("view", "");
    if (idList.Count == 0 && vref.Length == 0) return Fail("give ids= or view=");
    var kinds = ListArg("cats", '|').Select(x => x.ToLowerInvariant()).ToList();
    if (kinds.Count == 0) kinds = new List<string> { "pipe", "fitting", "accessory" };
    string sysf = Arg("system", ""), sizef = Arg("size", "");
    bool conn = Arg("conn", "0") == "1";
    string Kind(Element e)
    {
        long c = e.Category == null ? 0 : e.Category.Id.Value;
        if (c == (long)BuiltInCategory.OST_PipeCurves || c == (long)BuiltInCategory.OST_FlexPipeCurves) return "pipe";
        if (c == (long)BuiltInCategory.OST_PipeFitting) return "fitting";
        if (c == (long)BuiltInCategory.OST_PipeAccessory) return "accessory";
        return null;
    }
    var missing = new List<long>();
    var src = new List<Element>();
    if (idList.Count > 0)
        foreach (long n in idList) { Element e = doc.GetElement(new ElementId(n)); if (e == null) missing.Add(n); else src.Add(e); }
    else
    {
        View v = ViewByRef(vref);
        if (v == null) return Fail("view not found: " + vref);
        var f = new ElementMulticategoryFilter(new List<BuiltInCategory> { BuiltInCategory.OST_PipeCurves, BuiltInCategory.OST_FlexPipeCurves, BuiltInCategory.OST_PipeFitting, BuiltInCategory.OST_PipeAccessory });
        src = new FilteredElementCollector(doc, v.Id).WherePasses(f).WhereElementIsNotElementType().ToElements().ToList();
    }
    int np = 0, nf = 0, na = 0, openTotal = 0;
    foreach (Element e in src)
    {
        stage = "element " + e.Id.Value;
        string k = Kind(e);
        if (k == null && idList.Count == 0) continue;
        if (k != null && !kinds.Contains(k)) continue;
        Parameter sp = e.get_Parameter(BuiltInParameter.RBS_PIPING_SYSTEM_TYPE_PARAM);
        string sys = sp == null ? null : sp.AsValueString();
        string abbr = e.get_Parameter(BuiltInParameter.RBS_DUCT_PIPE_SYSTEM_ABBREVIATION_PARAM)?.AsString();
        string size = e.get_Parameter(BuiltInParameter.RBS_CALCULATED_SIZE)?.AsString();
        if (sysf.Length > 0 && (sys ?? "").IndexOf(sysf, StringComparison.OrdinalIgnoreCase) < 0 && (abbr ?? "").IndexOf(sysf, StringComparison.OrdinalIgnoreCase) < 0) continue;
        if (sizef.Length > 0 && (size ?? "").IndexOf(sizef, StringComparison.OrdinalIgnoreCase) < 0) continue;
        ConnectorManager cm = e is MEPCurve mc ? mc.ConnectorManager : (e as FamilyInstance)?.MEPModel?.ConnectorManager;
        int open = 0;
        var crow = new List<string>();
        if (cm != null)
            foreach (Connector c in cm.Connectors)
            {
                if (c.ConnectorType != ConnectorType.End) continue;
                if (!c.IsConnected) open++;
                if (conn && crow.Count < 6)
                {
                    string dia = "null";
                    try { if (c.Shape == ConnectorProfileType.Round) dia = N(c.Radius * 24.0, 3); } catch (Exception) { }
                    var to = new List<long>();
                    if (c.IsConnected) foreach (Connector r in c.AllRefs) if (r.Owner != null && r.Owner.Id != e.Id && !to.Contains(r.Owner.Id.Value)) to.Add(r.Owner.Id.Value);
                    crow.Add("{\"dia\":" + dia + ",\"to\":[" + string.Join(",", to.Take(4)) + "]}");
                }
            }
        openTotal += open;
        if (k == "pipe") np++; else if (k == "fitting") nf++; else if (k == "accessory") na++;
        int i;
        if (!Next(out i)) continue;
        var sb = new System.Text.StringBuilder();
        sb.Append("{\"id\":").Append(e.Id.Value).Append(",\"k\":").Append(Q(k ?? e.Category?.Name)).Append(",\"type\":").Append(Q(Cut(TypeName(e))))
          .Append(",\"size\":").Append(Q(size)).Append(",\"sys\":").Append(Q(sys)).Append(",\"abbr\":").Append(Q(abbr));
        string lvl = e is MEPCurve m2 && m2.ReferenceLevel != null ? m2.ReferenceLevel.Name : (e.LevelId != ElementId.InvalidElementId ? doc.GetElement(e.LevelId)?.Name : null);
        sb.Append(",\"lvl\":").Append(Q(lvl));
        if (e is Autodesk.Revit.DB.Plumbing.Pipe pp)
        {
            sb.Append(",\"dia_in\":").Append(N(pp.Diameter * 12.0, 3));
            if (pp.Location is LocationCurve lc && lc.Curve != null && lc.Curve.IsBound)
            {
                XYZ a = lc.Curve.GetEndPoint(0), b = lc.Curve.GetEndPoint(1);
                double run = Math.Sqrt((b.X - a.X) * (b.X - a.X) + (b.Y - a.Y) * (b.Y - a.Y));
                sb.Append(",\"p0\":").Append(Pt(a)).Append(",\"p1\":").Append(Pt(b)).Append(",\"slope_pct\":").Append(run > 1e-6 ? N(Math.Abs(b.Z - a.Z) / run * 100.0, 3) : "null");
            }
        }
        else if (e.Location is LocationPoint lp) sb.Append(",\"pt\":").Append(Pt(lp.Point));
        sb.Append(",\"open\":").Append(open);
        if (conn) sb.Append(",\"conn\":[").Append(string.Join(",", crow)).Append("]");
        sb.Append("}");
        Add(i, sb.ToString());
    }
    stage = "json";
    return Finish("\"missing\":[" + string.Join(",", missing.Take(50)) + "],\"counts\":{\"pipe\":" + np + ",\"fitting\":" + nf + ",\"accessory\":" + na + ",\"open_ends\":" + openTotal + "}", "rows", missing.Count);
}
catch (Exception ex)
{
    return Fail(stage + ": " + ex.GetType().Name + ": " + ex.Message);
}
