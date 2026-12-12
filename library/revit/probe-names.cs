// swarm-lib probe-names v1 | transactionMode "none" (read-only) | library/revit/probe-names.cs, 2026-12-11
// Purpose: does an element of a class exist by name, and how many: families and types (with instance counts), views, schedules, sheet collections, levels, worksets ...
// Params: tag= title= cls=Family|FamilySymbol|View|ViewSchedule|ViewSheet|SheetCollection|TextNoteType|Level|Revision|Workset|<any DB class> name=<exact> contains=<substr> family=<substr> cat=OST_X max= offset= cap=
// Send: send_code_to_revit {codeFile: "C:/Users/Jeremy/swarm/library/revit/probe-names.cs",
//   expectMarker: "// swarm-lib probe-names v1", transactionMode: "none",
//   parameters: ["tag=<task-id> v1", "title=<doc substring>", "cls=FamilySymbol", "name=BP-1 - GRUNDFOS CMBE 10-54", "family=Pressure Booster"]}
// Parameters: cls= required: a class in Autodesk.Revit.DB (FamilySymbol = loadable types, ElementType = any type), or Workset;
//   name= exact name (case-sensitive; Revision matches Description; ViewSheet matches number or name); contains= case-insensitive
//   substring instead; family= keep types/families whose family name contains it; cat= keep elements of this BuiltInCategory.
// Return: line 1 "<tag> PROBE-NAMES v1 done=<rows> skipped=<not listed> failed=0[ truncated n=<total>]"   (total = match count)
//         line 2 {"marker","tag","doc","cls","rows":[{"id","name","cls","fam":family name|null,"cat","inst":instance count (FamilySymbol, Family),
//           "extra":view type + scale + template (views), sheet number (sheets), date/issued (revisions)}],"total","truncated","next"}
const string MARK = "PROBE-NAMES v1";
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
    string cls = Arg("cls", "");
    if (cls.Length == 0) return Fail("cls= is required");
    string exact = P.TryGetValue("name", out var nv) ? nv : "";
    string contains = Arg("contains", ""), famf = Arg("family", "");
    ElementId catId = null;
    if (Arg("cat", "").Length > 0)
    {
        BuiltInCategory bic;
        string cn = Arg("cat", ""); if (!cn.StartsWith("OST_", StringComparison.OrdinalIgnoreCase)) cn = "OST_" + cn;
        if (!Enum.TryParse(cn, true, out bic)) return Fail("unknown category " + cn);
        catId = new ElementId(bic);
    }
    bool Match(string n, string alt)
    {
        if (exact.Length > 0) return n == exact || (alt != null && alt == exact);
        if (contains.Length > 0) return (n ?? "").IndexOf(contains, StringComparison.OrdinalIgnoreCase) >= 0 || (alt ?? "").IndexOf(contains, StringComparison.OrdinalIgnoreCase) >= 0;
        return true;
    }
    if (string.Equals(cls, "Workset", StringComparison.OrdinalIgnoreCase))
    {
        if (!doc.IsWorkshared) return Fail("document is not workshared");
        foreach (Workset w in new FilteredWorksetCollector(doc).OfKind(WorksetKind.UserWorkset))
        {
            if (!Match(w.Name, null)) continue;
            int i;
            if (Next(out i)) Add(i, "{\"id\":" + w.Id.IntegerValue + ",\"name\":" + Q(w.Name) + ",\"cls\":\"Workset\",\"extra\":" + Q("open=" + w.IsOpen + " default_visible=" + w.IsVisibleByDefault) + "}");
        }
        return Finish("\"cls\":" + Q(cls), "rows", 0);
    }
    stage = "class";
    Type t = typeof(Element).Assembly.GetType("Autodesk.Revit.DB." + cls, false, true)
        ?? typeof(Element).Assembly.GetType("Autodesk.Revit.DB.Plumbing." + cls, false, true)
        ?? typeof(Element).Assembly.GetType("Autodesk.Revit.DB.Mechanical." + cls, false, true);
    if (t == null || !typeof(Element).IsAssignableFrom(t)) return Fail("unknown Element class " + cls);
    IEnumerable<Element> src;
    try { src = new FilteredElementCollector(doc).OfClass(t).ToElements(); }
    catch (Exception) { src = new FilteredElementCollector(doc).WhereElementIsNotElementType().ToElements().Concat(new FilteredElementCollector(doc).WhereElementIsElementType().ToElements()).Where(e => t.IsInstanceOfType(e)); }
    Dictionary<long, int> inst = null;
    if (t == typeof(FamilySymbol) || t == typeof(Family) || t == typeof(ElementType))
    {
        inst = new Dictionary<long, int>();
        foreach (FamilyInstance fi in new FilteredElementCollector(doc).OfClass(typeof(FamilyInstance)).Cast<FamilyInstance>())
        {
            long a = fi.Symbol.Id.Value, b = fi.Symbol.Family.Id.Value;
            inst[a] = inst.TryGetValue(a, out int x) ? x + 1 : 1;
            inst[b] = inst.TryGetValue(b, out int y) ? y + 1 : 1;
        }
    }
    foreach (Element e in src)
    {
        stage = "element " + e.Id.Value;
        if (catId != null && (e.Category == null || e.Category.Id != catId)) continue;
        string fam = e is ElementType et ? et.FamilyName : (e is Family f ? f.Name : null);
        if (famf.Length > 0 && (fam ?? "").IndexOf(famf, StringComparison.OrdinalIgnoreCase) < 0) continue;
        string alt = null, extra = null;
        if (e is Revision r) { alt = r.Description; extra = "no=" + r.RevisionNumber + " date=" + r.RevisionDate + " issued=" + r.Issued; }
        else if (e is ViewSheet vs) { alt = vs.SheetNumber; extra = "sheet=" + vs.SheetNumber; }
        else if (e is View v)
        {
            int sc = 0; try { sc = v.Scale; } catch (Exception) { }
            extra = v.ViewType + " scale=" + sc + " tpl=" + (v.IsTemplate ? "self" : (v.ViewTemplateId == ElementId.InvalidElementId ? "none" : doc.GetElement(v.ViewTemplateId)?.Name));
        }
        if (!Match(e.Name, alt)) continue;
        int i;
        if (!Next(out i)) continue;
        Add(i, "{\"id\":" + e.Id.Value + ",\"name\":" + Q(Cut(e.Name)) + ",\"cls\":" + Q(e.GetType().Name) + ",\"fam\":" + Q(Cut(fam)) + ",\"cat\":" + Q(e.Category?.Name)
            + (inst != null ? ",\"inst\":" + (inst.TryGetValue(e.Id.Value, out int ic) ? ic : 0) : "") + (extra != null ? ",\"extra\":" + Q(Cut(extra)) : "") + "}");
    }
    stage = "json";
    return Finish("\"cls\":" + Q(cls), "rows", 0);
}
catch (Exception ex)
{
    return Fail(stage + ": " + ex.GetType().Name + ": " + ex.Message);
}
