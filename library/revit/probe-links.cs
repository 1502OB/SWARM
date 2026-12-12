// swarm-lib probe-links v1 | transactionMode "none" (read-only) | library/revit/probe-links.cs, 2026-12-11
// Purpose: Revit link instances (type, loaded doc, transform) and, per given view, link visibility: hidden, category hidden, display settings.
// Params: tag= title= views=<ids|names ';'> name=<link substr> max= offset= cap=
// Send: send_code_to_revit {codeFile: "C:/Users/Jeremy/swarm/library/revit/probe-links.cs",
//   expectMarker: "// swarm-lib probe-links v1", transactionMode: "none",
//   parameters: ["tag=<task-id> v1", "title=<doc substring>", "views=22821532;22821533", "name=ARCH"]}
// Parameters: name= keep links whose instance/type name contains it; views= views to report visibility for (no views = instances only).
// Return: line 1 "<tag> PROBE-LINKS v1 done=<rows> skipped=<not listed> failed=<views not found>[ truncated n=<total>]"
//         line 2 {"marker","tag","doc","missing":[...],"rows":[
//   {"k":"link","id","type_id","name","loaded":bool,"ldoc":linked doc title|null,"origin":[x,y,z],"rot_deg":number,"ws":workset|null} |
//   {"k":"vis","view","vname","link","hidden":inst IsHidden,"type_hidden":type IsHidden,"cat_hidden":OST_RvtLinks hidden,
//    "ws_vis":WorksetVisibility|null,"lvt":"ByHostView|ByLinkView|Custom"|null,"lview":linked view id|null}],"total","truncated","next"}
const string MARK = "PROBE-LINKS v1";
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
    string nf = Arg("name", "");
    var links = new FilteredElementCollector(doc).OfClass(typeof(RevitLinkInstance)).Cast<RevitLinkInstance>()
        .Where(l => nf.Length == 0 || (l.Name ?? "").IndexOf(nf, StringComparison.OrdinalIgnoreCase) >= 0).OrderBy(l => l.Name).ToList();
    var views = new List<View>();
    var missing = new List<string>();
    foreach (string r in ListArg("views", ';')) { View v = ViewByRef(r); if (v == null) missing.Add(r); else views.Add(v); }
    WorksetTable wst = doc.IsWorkshared ? doc.GetWorksetTable() : null;
    foreach (RevitLinkInstance l in links)
    {
        stage = "link " + l.Id.Value;
        int i;
        if (!Next(out i)) continue;
        Document ld = l.GetLinkDocument();
        Transform t = l.GetTotalTransform();
        double rot = Math.Atan2(t.BasisX.Y, t.BasisX.X) * 180.0 / Math.PI;
        Add(i, "{\"k\":\"link\",\"id\":" + l.Id.Value + ",\"type_id\":" + l.GetTypeId().Value + ",\"name\":" + Q(Cut(l.Name)) + ",\"loaded\":" + (ld != null ? "true" : "false")
            + ",\"ldoc\":" + Q(ld?.Title) + ",\"origin\":" + Pt(t.Origin) + ",\"rot_deg\":" + N(rot, 3) + ",\"ws\":" + Q(wst?.GetWorkset(l.WorksetId)?.Name) + "}");
    }
    ElementId linkCat = new ElementId(BuiltInCategory.OST_RvtLinks);
    foreach (View v in views)
        foreach (RevitLinkInstance l in links)
        {
            stage = "view " + v.Id.Value + " link " + l.Id.Value;
            int i;
            if (!Next(out i)) continue;
            string lvt = "null", lview = "null";
            try
            {
                RevitLinkGraphicsSettings g = v.GetLinkOverrides(l.Id);
                if (g != null) { lvt = Q(g.LinkVisibilityType.ToString()); if (g.LinkedViewId != ElementId.InvalidElementId) lview = g.LinkedViewId.Value.ToString(); }
            }
            catch (Exception) { }
            string wsv = "null";
            try { if (wst != null) wsv = Q(v.GetWorksetVisibility(l.WorksetId).ToString()); } catch (Exception) { }
            Element lt = doc.GetElement(l.GetTypeId());
            Add(i, "{\"k\":\"vis\",\"view\":" + v.Id.Value + ",\"vname\":" + Q(Cut(v.Name)) + ",\"link\":" + l.Id.Value + ",\"hidden\":" + (l.IsHidden(v) ? "true" : "false")
                + ",\"type_hidden\":" + (lt != null && lt.IsHidden(v) ? "true" : "false") + ",\"cat_hidden\":" + (v.GetCategoryHidden(linkCat) ? "true" : "false")
                + ",\"ws_vis\":" + wsv + ",\"lvt\":" + lvt + ",\"lview\":" + lview + "}");
        }
    stage = "json";
    return Finish("\"missing\":[" + string.Join(",", missing.Select(Q)) + "]", "rows", missing.Count);
}
catch (Exception ex)
{
    return Fail(stage + ": " + ex.GetType().Name + ": " + ex.Message);
}
