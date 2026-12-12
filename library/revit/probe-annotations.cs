// swarm-lib probe-annotations v1 | transactionMode "none" (read-only) | library/revit/probe-annotations.cs, 2026-12-11
// Purpose: text notes, tags (incl. keynote/revision-cloud tags) and generic annotations owned by a view or sheet: text, position, leaders, host.
// Params: tag= title= view=<id|name|sheet no.> kinds=text|tag|generic contains=<substr> hosts=<ids> params=A|B max= offset= cap=
// Send: send_code_to_revit {codeFile: "C:/Users/Jeremy/swarm/library/revit/probe-annotations.cs",
//   expectMarker: "// swarm-lib probe-annotations v1", transactionMode: "none",
//   parameters: ["tag=<task-id> v1", "title=<doc substring>", "view=1934042", "kinds=text|tag", "contains=BP-1"]}
// Parameters: view= required (owner view: element id, exact view name, or sheet number); kinds= default text|tag|generic;
//   contains= keep rows whose text contains it (case-insensitive, whitespace collapsed); hosts= keep only tags whose
//   GetTaggedLocalElementIds intersects these ids; params= extra parameter names ('|') read from generic annotations
//   (e.g. "Note Text|Note Number") and tags.
// Return: line 1 "<tag> PROBE-ANNOTATIONS v1 done=<rows> skipped=<not listed> failed=0[ truncated n=<total>]"
//         line 2 {"marker","tag","doc","view":{"id","name"},"counts":{"text","tag","generic"},
//           "rows":[{"k":"text"|"tag"|"generic","id","type","text":normalised (\r\n -> " / "),"pt":[x,y,z] (TextNote.Coord |
//                    TagHeadPosition | LocationPoint, feet), "lead":leader count (text) | bool HasLeader (tag),
//                    "ends":[[x,y,z],..] leader ends (text, max 4),"hosts":[ids] (tag),"cat":category,"p":{..}}],"total","truncated","next"}
const string MARK = "PROBE-ANNOTATIONS v1";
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
    string vref = Arg("view", "");
    if (vref.Length == 0) return Fail("view= is required");
    View view = ViewByRef(vref);
    if (view == null) return Fail("view not found: " + vref);
    var kinds = ListArg("kinds", '|').Select(x => x.ToLowerInvariant()).ToList();
    if (kinds.Count == 0) kinds = new List<string> { "text", "tag", "generic" };
    string contains = Arg("contains", "");
    var hosts = Ids("hosts");
    var pnames = ListArg("params", '|').Take(10).ToList();
    string Norm(string s) => s == null ? null : System.Text.RegularExpressions.Regex.Replace(s.Replace("\r\n", "\r").Replace("\n", "\r").Trim().Replace("\r", " / "), "[ \\t]+", " ");
    bool Keep(string t) => contains.Length == 0 || (t ?? "").IndexOf(contains, StringComparison.OrdinalIgnoreCase) >= 0;
    string Ps(Element e)
    {
        if (pnames.Count == 0) return "";
        Element et = doc.GetElement(e.GetTypeId());
        return ",\"p\":{" + string.Join(",", pnames.Select(pn => { Parameter p = e.LookupParameter(pn) ?? et?.LookupParameter(pn); return Q(pn) + ":" + (p == null ? "\"<none>\"" : PVal(p)); })) + "}";
    }
    int nt = 0, ng = 0, ntag = 0;
    var owned = new FilteredElementCollector(doc).OwnedByView(view.Id).WhereElementIsNotElementType().ToElements();
    foreach (Element e in owned)
    {
        stage = "element " + e.Id.Value;
        if (e is TextNote tn && kinds.Contains("text"))
        {
            string t = Norm(tn.Text);
            if (!Keep(t)) continue;
            nt++;
            int i;
            if (!Next(out i)) continue;
            var lds = tn.GetLeaders();
            Add(i, "{\"k\":\"text\",\"id\":" + tn.Id.Value + ",\"type\":" + Q(tn.TextNoteType?.Name) + ",\"text\":" + Q(Cut(t)) + ",\"pt\":" + Pt(tn.Coord)
                + ",\"w\":" + N(tn.Width, 4) + ",\"lead\":" + lds.Count + ",\"ends\":[" + string.Join(",", lds.Take(4).Select(l => Pt(l.End))) + "]}");
        }
        else if (e is IndependentTag it && kinds.Contains("tag"))
        {
            var tagged = it.GetTaggedLocalElementIds().Select(x => x.Value).ToList();
            if (hosts.Count > 0 && !tagged.Any(hosts.Contains)) continue;
            string t = Norm(it.TagText);
            if (!Keep(t)) continue;
            ntag++;
            int i;
            if (!Next(out i)) continue;
            XYZ head = null;
            try { head = it.TagHeadPosition; } catch (Exception) { }
            Add(i, "{\"k\":\"tag\",\"id\":" + it.Id.Value + ",\"cat\":" + Q(it.Category?.Name) + ",\"type\":" + Q(Cut(TypeName(it))) + ",\"text\":" + Q(Cut(t))
                + ",\"pt\":" + Pt(head) + ",\"lead\":" + (it.HasLeader ? "true" : "false") + ",\"hosts\":[" + string.Join(",", tagged.Take(6)) + "]" + Ps(it) + "}");
        }
        else if (kinds.Contains("generic") && e is FamilyInstance fi && fi.Category != null && fi.Category.Id.Value == (long)BuiltInCategory.OST_GenericAnnotation)
        {
            string t = pnames.Count > 0 ? string.Join(" | ", pnames.Select(pn => fi.LookupParameter(pn)?.AsString()).Where(x => x != null)) : null;
            if (contains.Length > 0 && !Keep(t) && !Keep(TypeName(fi))) continue;
            ng++;
            int i;
            if (!Next(out i)) continue;
            XYZ p = (fi.Location as LocationPoint)?.Point;
            Add(i, "{\"k\":\"generic\",\"id\":" + fi.Id.Value + ",\"type\":" + Q(Cut(TypeName(fi))) + ",\"pt\":" + Pt(p) + Ps(fi) + "}");
        }
    }
    stage = "json";
    return Finish("\"view\":{\"id\":" + view.Id.Value + ",\"name\":" + Q(view.Name) + "},\"counts\":{\"text\":" + nt + ",\"tag\":" + ntag + ",\"generic\":" + ng + "}", "rows", 0);
}
catch (Exception ex)
{
    return Fail(stage + ": " + ex.GetType().Name + ": " + ex.Message);
}
