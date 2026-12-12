// swarm-lib probe-schedule v1 | transactionMode "none" (read-only) | library/revit/probe-schedule.cs, 2026-12-11
// Purpose: one schedule: category, fields (hidden flag), filters, sort/group, itemized, sheet instances, and its cell text (body, optionally header).
// Params: tag= title= id=<schedule id> | name=<exact name> section=body|header|all rows=<first-last> find=<substr> max= offset= cap=
// Send: send_code_to_revit {codeFile: "C:/Users/Jeremy/swarm/library/revit/probe-schedule.cs",
//   expectMarker: "// swarm-lib probe-schedule v1", transactionMode: "none",
//   parameters: ["tag=<task-id> v4", "title=<doc substring>", "id=3305153", "find=DELIVERY PRESSURE"]}
// Parameters: id= or name= (exact) required; section= default body; rows= e.g. 0-40 (row index range within the section);
//   find= keep only rows whose joined cell text contains it (case-insensitive). Each row is the cells joined with " | ".
// Return: line 1 "<tag> PROBE-SCHEDULE v1 done=<rows listed> skipped=<not listed> failed=0[ truncated n=<total>]"
//         line 2 {"marker","tag","doc","sched":{"id","name","cat","itemized","fields":[{"n","h":hidden}],"filters":[{"f","op","v"}],
//           "sort":[{"f","order"}],"instances":[{"sheet","id"}],"nrows","ncols"},"rows":[{"s":"body"|"header","r":row,"t":"a | b | c"}],"total","truncated","next"}
const string MARK = "PROBE-SCHEDULE v1";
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
    ViewSchedule vs = null;
    long sid;
    if (long.TryParse(Arg("id", ""), out sid)) vs = doc.GetElement(new ElementId(sid)) as ViewSchedule;
    else if (Arg("name", "").Length > 0) vs = new FilteredElementCollector(doc).OfClass(typeof(ViewSchedule)).Cast<ViewSchedule>().FirstOrDefault(x => x.Name == Arg("name", ""));
    if (vs == null) return Fail("schedule not found (id=" + Arg("id", "") + " name=" + Arg("name", "") + ")");
    string section = Arg("section", "body").ToLowerInvariant();
    string find = Arg("find", "");
    int r0 = 0, r1 = int.MaxValue;
    string rr = Arg("rows", "");
    if (rr.Contains("-")) { int.TryParse(rr.Split('-')[0], out r0); if (!int.TryParse(rr.Split('-')[1], out r1)) r1 = int.MaxValue; }
    stage = "definition";
    ScheduleDefinition def = vs.Definition;
    string FName(ScheduleFieldId fid) { try { return def.GetField(fid).GetName(); } catch (Exception) { return "?"; } }
    var fields = new List<string>();
    for (int f = 0; f < def.GetFieldCount() && f < 40; f++) { ScheduleField sf = def.GetField(f); fields.Add("{\"n\":" + Q(sf.GetName()) + ",\"h\":" + (sf.IsHidden ? "true" : "false") + "}"); }
    var filters = new List<string>();
    for (int f = 0; f < def.GetFilterCount() && f < 20; f++)
    {
        ScheduleFilter sf = def.GetFilter(f);
        string v = sf.IsStringValue ? sf.GetStringValue() : sf.IsDoubleValue ? N(sf.GetDoubleValue(), 4) : sf.IsIntegerValue ? sf.GetIntegerValue().ToString() : sf.IsElementIdValue ? sf.GetElementIdValue().Value.ToString() : null;
        filters.Add("{\"f\":" + Q(FName(sf.FieldId)) + ",\"op\":" + Q(sf.FilterType.ToString()) + ",\"v\":" + Q(v) + "}");
    }
    var sorts = new List<string>();
    for (int f = 0; f < def.GetSortGroupFieldCount() && f < 10; f++) { ScheduleSortGroupField g = def.GetSortGroupField(f); sorts.Add("{\"f\":" + Q(FName(g.FieldId)) + ",\"order\":" + Q(g.SortOrder.ToString()) + "}"); }
    var insts = new FilteredElementCollector(doc).OfClass(typeof(ScheduleSheetInstance)).Cast<ScheduleSheetInstance>().Where(x => x.ScheduleId == vs.Id)
        .Select(x => "{\"sheet\":" + Q((doc.GetElement(x.OwnerViewId) as ViewSheet)?.SheetNumber) + ",\"id\":" + x.Id.Value + "}").Take(20).ToList();
    stage = "cells";
    TableData td = vs.GetTableData();
    int nrows = 0, ncols = 0;
    foreach (var st in new[] { SectionType.Header, SectionType.Body })
    {
        string sname = st == SectionType.Body ? "body" : "header";
        if (section != "all" && section != sname) continue;
        TableSectionData sd = td.GetSectionData(st);
        if (sd == null) continue;
        if (st == SectionType.Body) { nrows = sd.NumberOfRows; ncols = sd.NumberOfColumns; }
        for (int r = Math.Max(r0, 0); r < sd.NumberOfRows && r <= r1; r++)
        {
            var cells = new List<string>();
            for (int c = 0; c < sd.NumberOfColumns; c++) cells.Add(vs.GetCellText(st, r, c) ?? "");
            string line = string.Join(" | ", cells);
            if (find.Length > 0 && line.IndexOf(find, StringComparison.OrdinalIgnoreCase) < 0) continue;
            int i;
            if (!Next(out i)) continue;
            Add(i, "{\"s\":\"" + sname + "\",\"r\":" + r + ",\"t\":" + Q(line.Length > 400 ? line.Substring(0, 400) + "~" : line) + "}");
        }
    }
    stage = "json";
    string head = "\"sched\":{\"id\":" + vs.Id.Value + ",\"name\":" + Q(vs.Name) + ",\"cat\":" + Q(Category.GetCategory(doc, def.CategoryId)?.Name)
        + ",\"itemized\":" + (def.IsItemized ? "true" : "false") + ",\"fields\":[" + string.Join(",", fields) + "],\"filters\":[" + string.Join(",", filters)
        + "],\"sort\":[" + string.Join(",", sorts) + "],\"instances\":[" + string.Join(",", insts) + "],\"nrows\":" + nrows + ",\"ncols\":" + ncols + "}";
    return Finish(head, "rows", 0);
}
catch (Exception ex)
{
    return Fail(stage + ": " + ex.GetType().Name + ": " + ex.Message);
}
