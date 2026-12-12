// swarm-lib probe-templates v1 | transactionMode "none" (read-only) | library/revit/probe-templates.cs, 2026-12-11
// Purpose: view template facts per view: assigned template, scale, detail level, discipline, phase, controlled parameters.
// Params: tag= title= views=<ids|names ';'> controls=0|1 list=0|1 max= offset= cap=
// Send: send_code_to_revit {codeFile: "C:/Users/Jeremy/swarm/library/revit/probe-templates.cs",
//   expectMarker: "// swarm-lib probe-templates v1", transactionMode: "none",
//   parameters: ["tag=<task-id> s1", "title=<doc substring>", "views=1934042;3305153", "controls=1"]}
// Parameters: views= view ids or exact names separated by ';' (a template id/name works too: then it is reported as the template);
//   controls=1 list the names of the parameters the template controls (GetTemplateParameterIds minus
//   GetNonControlledTemplateParameterIds, max 60 names) and of those it does not ("free", max 30);
//   list=1 ignore views= and list every view template (id, name, view type, how many views use it).
// Return: line 1 "<tag> PROBE-TEMPLATES v1 done=<rows> skipped=<not listed> failed=<views not found>[ truncated n=<total>]"
//         line 2 {"marker","tag","doc","missing":[refs],"rows":[{"id","name","vtype","is_tpl","tpl":{"id","name"}|null,"scale",
//            "detail","disc","phase","users":int (list=1),"controlled":[names],"free":[names],"n_controlled","n_free"}],"total","truncated","next"}
const string MARK = "PROBE-TEMPLATES v1";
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
    bool controls = Arg("controls", "0") == "1";
    bool list = Arg("list", "0") == "1";
    var views = new List<View>();
    var missing = new List<string>();
    var allViews = new FilteredElementCollector(doc).OfClass(typeof(View)).Cast<View>().ToList();
    if (list) views = allViews.Where(v => v.IsTemplate).OrderBy(v => v.Name).ToList();
    else
    {
        var refs = ListArg("views", ';');
        if (refs.Count == 0) return Fail("give views=<ids or names ';'> or list=1");
        foreach (string r in refs)
        {
            View v = ViewByRef(r) ?? allViews.FirstOrDefault(x => x.Name == r);
            if (v == null) missing.Add(r); else views.Add(v);
        }
    }
    string PName(ElementId pid)
    {
        if (pid.Value < 0) { try { return LabelUtils.GetLabelFor((BuiltInParameter)(int)pid.Value); } catch (Exception) { return pid.Value.ToString(); } }
        return doc.GetElement(pid)?.Name ?? pid.Value.ToString();
    }
    foreach (View v in views)
    {
        stage = "view " + v.Id.Value;
        int i;
        if (!Next(out i)) continue;
        View t = v.IsTemplate ? v : (v.ViewTemplateId != ElementId.InvalidElementId ? doc.GetElement(v.ViewTemplateId) as View : null);
        var sb = new System.Text.StringBuilder();
        sb.Append("{\"id\":").Append(v.Id.Value).Append(",\"name\":").Append(Q(Cut(v.Name))).Append(",\"vtype\":").Append(Q(v.ViewType.ToString()))
          .Append(",\"is_tpl\":").Append(v.IsTemplate ? "true" : "false")
          .Append(",\"tpl\":").Append(t == null || v.IsTemplate ? "null" : "{\"id\":" + t.Id.Value + ",\"name\":" + Q(t.Name) + "}");
        int scale = 0;
        try { scale = v.Scale; } catch (Exception) { }
        sb.Append(",\"scale\":").Append(scale > 0 ? scale.ToString() : "null").Append(",\"detail\":").Append(Q(v.DetailLevel.ToString()))
          .Append(",\"disc\":").Append(PVal(v.get_Parameter(BuiltInParameter.VIEW_DISCIPLINE))).Append(",\"phase\":").Append(PVal(v.get_Parameter(BuiltInParameter.VIEW_PHASE)));
        if (list) sb.Append(",\"users\":").Append(allViews.Count(x => !x.IsTemplate && x.ViewTemplateId == v.Id));
        if (controls && t != null)
        {
            var allp = t.GetTemplateParameterIds();
            var free = new HashSet<ElementId>(t.GetNonControlledTemplateParameterIds());
            var ctl = allp.Where(x => !free.Contains(x)).Select(PName).OrderBy(x => x).ToList();
            var fr = free.Select(PName).OrderBy(x => x).ToList();
            sb.Append(",\"n_controlled\":").Append(ctl.Count).Append(",\"n_free\":").Append(fr.Count)
              .Append(",\"controlled\":[").Append(string.Join(",", ctl.Take(60).Select(Q))).Append("]")
              .Append(",\"free\":[").Append(string.Join(",", fr.Take(30).Select(Q))).Append("]");
        }
        sb.Append("}");
        Add(i, sb.ToString());
    }
    stage = "json";
    return Finish("\"missing\":[" + string.Join(",", missing.Select(Q)) + "]", "rows", missing.Count);
}
catch (Exception ex)
{
    return Fail(stage + ": " + ex.GetType().Name + ": " + ex.Message);
}
