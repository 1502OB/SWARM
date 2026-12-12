// swarm-lib probe-params v1 | transactionMode "none" (read-only) | library/revit/probe-params.cs, 2026-12-11
// Purpose: every parameter (instance and type) of the given elements, optionally filtered by name substring: name, value, storage, shared.
// Params: tag= title= ids=<ids> filter=<substr> type=0|1 empty=0|1 max= offset= cap=
// Send: send_code_to_revit {codeFile: "C:/Users/Jeremy/swarm/library/revit/probe-params.cs",
//   expectMarker: "// swarm-lib probe-params v1", transactionMode: "none",
//   parameters: ["tag=<task-id> s1", "title=<doc substring>", "ids=1774081", "filter=Note"]}
// Use scout-elements.cs when you already know the parameter names; this one is for "which parameter holds X".
// Parameters: ids= required; filter= keep parameter names containing it (case-insensitive); type=1 (default 1) include type parameters;
//   empty=1 include parameters without a value (default 0). Rows are sorted by element, then name.
// Return: line 1 "<tag> PROBE-PARAMS v1 done=<rows> skipped=<not listed> failed=<ids not found>[ truncated n=<total>]"
//         line 2 {"marker","tag","doc","missing":[ids],"rows":[{"id","on":"i"|"t","n":name,"v":value|null,"st":"String|Double|Integer|ElementId",
//           "sh":shared bool,"ro":read-only bool}],"total","truncated","next"}
const string MARK = "PROBE-PARAMS v1";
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
    if (idList.Count == 0) return Fail("ids= is required");
    string filter = Arg("filter", "");
    bool withType = Arg("type", "1") == "1";
    bool empty = Arg("empty", "0") == "1";
    var missing = new List<long>();
    foreach (long n in idList)
    {
        Element e = doc.GetElement(new ElementId(n));
        if (e == null) { missing.Add(n); continue; }
        stage = "element " + n;
        var sets = new List<Tuple<string, Element>> { Tuple.Create("i", e) };
        Element et = doc.GetElement(e.GetTypeId());
        if (withType && et != null) sets.Add(Tuple.Create("t", et));
        foreach (var s in sets)
        {
            var ps = new List<Parameter>();
            foreach (Parameter p in s.Item2.Parameters) ps.Add(p);
            foreach (Parameter p in ps.OrderBy(x => x.Definition?.Name))
            {
                string name = p.Definition?.Name;
                if (name == null) continue;
                if (filter.Length > 0 && name.IndexOf(filter, StringComparison.OrdinalIgnoreCase) < 0) continue;
                if (!empty && !p.HasValue) continue;
                int i;
                if (!Next(out i)) continue;
                Add(i, "{\"id\":" + n + ",\"on\":\"" + s.Item1 + "\",\"n\":" + Q(name) + ",\"v\":" + PVal(p) + ",\"st\":" + Q(p.StorageType.ToString())
                    + ",\"sh\":" + (p.IsShared ? "true" : "false") + ",\"ro\":" + (p.IsReadOnly ? "true" : "false") + "}");
            }
        }
    }
    stage = "json";
    return Finish("\"missing\":[" + string.Join(",", missing) + "]", "rows", missing.Count);
}
catch (Exception ex)
{
    return Fail(stage + ": " + ex.GetType().Name + ": " + ex.Message);
}
