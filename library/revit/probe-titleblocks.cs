// swarm-lib probe-titleblocks v1 | transactionMode "none" (read-only) | library/revit/probe-titleblocks.cs, 2026-12-11
// Purpose: per sheet: number, name, chosen sheet parameters, title block family/type and chosen title block instance parameters.
// Params: tag= title= sheets=<no.,no.|*|prefix*> params=A|B tbparams=A|B max= offset= cap=
// Send: send_code_to_revit {codeFile: "C:/Users/Jeremy/swarm/library/revit/probe-titleblocks.cs",
//   expectMarker: "// swarm-lib probe-titleblocks v1", transactionMode: "none",
//   parameters: ["tag=<task-id> v1", "title=<doc substring>", "sheets=B-P*", "params=SHEET Group|Drawn By", "tbparams=Sheet Issue Date"]}
// Parameters: sheets= numbers (comma), * for all, or "<prefix>*" (one prefix); params= sheet (ViewSheet) parameter names ('|');
//   tbparams= parameter names read on the title block instance, then its type ('|'). Missing parameters read "<none>".
// Return: line 1 "<tag> PROBE-TITLEBLOCKS v1 done=<sheets listed> skipped=<not listed> failed=<numbers not found>[ truncated n=<total>]"
//         line 2 {"marker","tag","doc","missing":[...],"rows":[{"sheet","name","id","ph":placeholder bool,"tb":[{"id","type":"Family: Type"}],
//           "p":{name:value},"tp":{name:value} (first title block)}],"total","truncated","next"}
const string MARK = "PROBE-TITLEBLOCKS v1";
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
    var pn = ListArg("params", '|').Take(15).ToList();
    var tpn = ListArg("tbparams", '|').Take(15).ToList();
    var all = new FilteredElementCollector(doc).OfClass(typeof(ViewSheet)).Cast<ViewSheet>().OrderBy(s => s.SheetNumber).ToList();
    var sheets = new List<ViewSheet>();
    var missing = new List<string>();
    if (sref == "*") sheets = all;
    else if (sref.EndsWith("*") && !sref.Contains(",")) sheets = all.Where(s => s.SheetNumber.StartsWith(sref.TrimEnd('*'), StringComparison.OrdinalIgnoreCase)).ToList();
    else foreach (string n in sref.Split(',').Select(x => x.Trim()).Where(x => x.Length > 0))
        {
            var s = all.FirstOrDefault(x => string.Equals(x.SheetNumber, n, StringComparison.OrdinalIgnoreCase));
            if (s == null) missing.Add(n); else sheets.Add(s);
        }
    stage = "title blocks";
    var tbs = new FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_TitleBlocks).WhereElementIsNotElementType().ToElements()
        .GroupBy(e => e.OwnerViewId.Value).ToDictionary(g => g.Key, g => g.ToList());
    foreach (ViewSheet sh in sheets)
    {
        stage = "sheet " + sh.SheetNumber;
        int i;
        if (!Next(out i)) continue;
        var mine = tbs.TryGetValue(sh.Id.Value, out var l) ? l : new List<Element>();
        string P1(Element e, string n) { Parameter p = e.LookupParameter(n) ?? doc.GetElement(e.GetTypeId())?.LookupParameter(n); return p == null ? "\"<none>\"" : PVal(p); }
        Add(i, "{\"sheet\":" + Q(sh.SheetNumber) + ",\"name\":" + Q(Cut(sh.Name)) + ",\"id\":" + sh.Id.Value + ",\"ph\":" + (sh.IsPlaceholder ? "true" : "false")
            + ",\"tb\":[" + string.Join(",", mine.Take(3).Select(e => "{\"id\":" + e.Id.Value + ",\"type\":" + Q(Cut(TypeName(e))) + "}")) + "]"
            + ",\"p\":{" + string.Join(",", pn.Select(n => Q(n) + ":" + P1(sh, n))) + "}"
            + ",\"tp\":{" + (mine.Count == 0 ? "" : string.Join(",", tpn.Select(n => Q(n) + ":" + P1(mine[0], n)))) + "}}");
    }
    stage = "json";
    return Finish("\"missing\":[" + string.Join(",", missing.Select(Q)) + "]", "rows", missing.Count);
}
catch (Exception ex)
{
    return Fail(stage + ": " + ex.GetType().Name + ": " + ex.Message);
}
