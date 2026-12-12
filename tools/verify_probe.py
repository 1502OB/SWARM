"""Generate a read-only Revit C# verify probe from a task's expected.json (2026-12-11, speed pass).

    python tools/verify_probe.py <task>.expected.json --out <path>.cs [--task-id <id>] [--title <doc substring>]

The verifier used to hand-write one inline C# re-query per task (December: 211 verifier scripts, ~2.5 KB each). This
tool writes that script instead: every item it can express becomes one re-query that returns the observed value and
PASS/FAIL; the rest are listed as "manual" on stdout, so the verifier checks only those by hand.

stdout: one JSON object {"task_id","out","sha256","marker","probed":[{"id","kind"}],"manual":[{"id","reason"}],
"coverage":"<probed>/<items>"}. Exit 0 = probe written (even when every item is manual: then no .cs is written and
"out" is null), 2 = bad input.

Send the probe (read-only; passes claude/hooks/revit_readonly_code_guard.py and tools/revit_cs_check.py):
    send_code_to_revit {codeFile: "<out>.cs", expectMarker: "<marker>", transactionMode: "none",
                        parameters: ["tag=<task-id> verify", "title=<doc substring>", "offset=0"]}
Return: line 1 "<tag> VERIFY-PROBE <task-id> done=<items run> skipped=0 failed=<FAIL + ERROR>[ truncated next=<i>]",
then one line per item "<id> PASS|FAIL|ERROR <kind> obs=<observed> exp=<expected>" (values cut to 140 chars), last line
"SUMMARY pass=<n> fail=<n> error=<n> manual=<n> items=<n>". If the lines do not fit in max= (default 2600 chars) the
rest is cut: call again with offset=<next>. An ERROR is a probe problem (element missing where a value was expected
counts as FAIL, not ERROR); the verifier then checks that item by hand.

Item kinds (an item may carry an explicit "probe" object with these fields; otherwise the kind is inferred from
"check" + "expected_value" by the conservative rules in infer(); anything not matched is manual):
  exists       {"kind":"exists","ids":[..],"expect":true|false}       every id present (true) / absent (false)
  prop         {"kind":"prop","target":{"id":n}|{"sheet":"P2.01"}|{"projinfo":true}|{"revision":n},
                "name":"<parameter or property>","op":"eq|contains|not_contains|starts|ends","expect":v,"tol":t}
               property names: Name, SheetNumber, Type ("Family: Type"), TypeId, Family, Category, Level, Workset,
               OwnerViewId, Text, Description, RevisionDate, RevisionNumber, Issued, Visibility, SequenceNumber,
               Number, Address, ClientName, Status (project info); anything else = LookupParameter (instance, then type).
               Numbers compare with tol (default 0.001) against the first number in the observed string.
  text         {"kind":"text","id":n,"equals":s,"contains":[..],"absent":[..],"starts":s,"ends":s}   element text
               (TextNote.Text, IndependentTag.TagText, every header/body cell of a ViewSchedule, else the 'Note Text'
               / 'Text' parameter, else Name), whitespace collapsed, quotes normalised; contains/absent ignore case.
  count_named  {"kind":"count_named","cls":"Family|FamilySymbol|View|ViewSchedule|SheetCollection|Revision|ViewSheet|..",
                "name":s,"family":s?,"expect":n}  elements of the class with that exact name (Revision: Description,
               ViewSheet: SheetNumber; family = family-name substring for types)
  count_owned  {"kind":"count_owned","view":n|"sheet":s,"cat":"OST_..."?,"cls":"TextNote"?,"text":s?,"schedule":n?,"expect":n}
               view-owned elements (OwnedByView) of the category/class, optional normalised text equality
  cat_hidden   {"kind":"cat_hidden","view":n,"cat":"OST_...","expect":bool}   View.GetCategoryHidden
  tags         {"kind":"tags","hosts":[..],"view":n?,"expect":n}       IndependentTags per host (in the view if given)
  location     {"kind":"location","id":n,"expect":[x,y(,z)],"tol":t}   LocationPoint / TextNote.Coord / TagHeadPosition (ft)
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

VERSION = "v1"
ID_RE = re.compile(r"(?<![\d.\-])\d{6,9}(?![\d.])")
QUOTED_RE = re.compile(r"'([^']{1,120})'")
RETURN_KEYS = {"done", "skipped", "failed", "commit", "head", "failureTotal", "dryrun_status", "dryrun_probe", "rollback",
               "result_file_present", "cleanup_failed", "errors", "unknown_dialogs", "verdict", "outcome"}
RETURN_WORDS = re.compile(r"\b(return(s|ed)?|dry ?run|DRYRUN|write\.json|write\.log|\.txt|\.json\b|manifests/|cleanup file|"
                          r"restore\.json|log line|script reports|reported|PLAN|RUN line|on disk|\.pdf)\b", re.I)
REL_WORDS = re.compile(r"\b(unchanged|same as|equal to the|before|pre-run|baseline|previous|matches the|as in the|"
                       r"from the (dry|scout|A |B )|per sheet|each of|every|all \d+|for each|overlap|inside|within .* of)\b", re.I)
PROJINFO = {"Name", "Number", "Address", "ClientName", "Status", "BuildingName", "Author", "OrganizationName", "IssueDate"}
REV_FIELDS = {"Description", "RevisionDate", "RevisionNumber", "Issued", "Visibility", "SequenceNumber"}
CLASS_WORDS = [  # (regex on check text, class name)
    (r"\bViewSchedule\b|\bschedule\b", "ViewSchedule"), (r"\bSheetCollection\b|sheet collection", "SheetCollection"),
    (r"\bFamily element\b|\bFamily\b(?! ?(type|symbol|instance))", "Family"), (r"\bView\b", "View"),
]


def cs(s):
    """C# regular string literal."""
    out = ['"']
    for ch in str(s):
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif ord(ch) < 0x20:
            out.append("\\u%04x" % ord(ch))
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def ev_of(item):
    return item.get("expected_value", item.get("expect"))


# ---------------------------------------------------------------- inference
def target_is_element(chk, n):
    """False when the id is named as a view / sheet / owner (the text element itself is then unknown)."""
    i = chk.find(str(n))
    before = chk[max(0, i - 30):i]
    return not re.search(r"\b(view|sheet|in|on|owner ?view(id)?|OwnerViewId)\W*$", before, re.I)


def infer(item):
    """(spec, None) or (None, reason). Conservative: an item is probed only when every expected value is covered."""
    if isinstance(item.get("probe"), dict):
        return item["probe"], None
    chk = str(item.get("check", ""))
    ev = ev_of(item)
    ids = list(dict.fromkeys(int(x) for x in ID_RE.findall(chk)))
    if isinstance(ev, dict) and set(ev) & RETURN_KEYS:
        return None, "writer return / run result (not model state)"
    if RETURN_WORDS.search(chk) and not (isinstance(ev, str) and ev.lower() in ("absent", "deleted")):
        return None, "writer return, file or dry-run evidence (not model state)"
    if ev is None:
        return None, "no expected_value"

    # exists / absent
    absent_words = re.search(r"no longer exists?|is null|are null|deleted|gone|does not exist|do not exist", chk, re.I)
    still_words = re.search(r"\bstill\b|\bkeeps?\b|unchanged|untouched", chk, re.I)
    if isinstance(ev, str) and ev.strip().lower() in ("absent", "deleted", "gone", "null") and ids and not still_words and \
            not re.search(r"\b(rows?|cells?|columns?|remains?)\b", chk, re.I):
        return {"kind": "exists", "ids": ids, "expect": False}, None
    if isinstance(ev, bool) and len(ids) == 1:
        if absent_words and not still_words and len(chk) < 160:
            return {"kind": "exists", "ids": ids, "expect": not ev}, None
        if re.search(r"\b(still )?exists?\b", chk, re.I) and not absent_words and len(chk) < 120 and \
                not re.search(r"\b(no|not|without)\b", chk, re.I):
            return {"kind": "exists", "ids": ids, "expect": ev}, None
    if isinstance(ev, dict):
        keys = set(ev)
        lists = [v for k, v in ev.items() if isinstance(v, list) and v and all(isinstance(x, int) for x in v)]
        if keys <= {"deleted", "deletedFixtures", "exist", "exists", "ids", "deleted_ids"} and lists and \
                ev.get("exist", ev.get("exists", False)) is False and ("deleted" in keys or "exist" in keys or "exists" in keys):
            return {"kind": "exists", "ids": lists[0], "expect": False}, None

    # project information field
    m = re.search(r"ProjectInformation\.(\w+)", chk)
    if m and isinstance(ev, (str, int, float)) and m.group(1) in PROJINFO:
        return {"kind": "prop", "target": {"projinfo": True}, "name": m.group(1), "op": "eq", "expect": ev}, None
    # revision id N <field>
    m = re.search(r"Revision (?:id )?(\d{6,9})\b.*?\b(" + "|".join(REV_FIELDS) + r")\b", chk) or \
        re.search(r"^Revision '[^']*' \(id (\d{6,9})\)\W+(?:Revision\.)?(" + "|".join(REV_FIELDS) + r")\b", chk)
    if m and isinstance(ev, (str, bool, int)) and len(chk) < 120:
        return {"kind": "prop", "target": {"revision": int(m.group(1))}, "name": m.group(2), "op": "eq", "expect": ev}, None
    # sheet <no> Name
    m = re.match(r"^(?:\w+ )?[Ss]heet ([A-Z0-9][\w.\-]*) (Name|SheetNumber)\s*$", chk.strip())
    if m and isinstance(ev, str):
        return {"kind": "prop", "target": {"sheet": m.group(1)}, "name": "Name", "op": "eq", "expect": ev}, None

    # element text
    TEXT_KEYS = {"absent", "contains", "not_contains", "text", "ends_with", "starts_with", "id", "equals"}
    if isinstance(ev, dict) and set(ev) <= TEXT_KEYS and (set(ev) & (TEXT_KEYS - {"id"})):
        tid = ev.get("id") if isinstance(ev.get("id"), int) else (ids[0] if len(ids) == 1 else None)
        if tid is None:
            return None, "text check without exactly one element id"
        if any(not isinstance(v, (str, list)) for k, v in ev.items() if k != "id"):
            return None, "text check with non-text values"
        spec = {"kind": "text", "id": tid}
        for k, dst in (("absent", "absent"), ("not_contains", "absent"), ("contains", "contains")):
            if k in ev:
                v = ev[k]
                spec.setdefault(dst, []).extend(v if isinstance(v, list) else [v])
        if "text" in ev or "equals" in ev:
            spec["equals"] = ev.get("text", ev.get("equals"))
        if "ends_with" in ev:
            spec["ends"] = ev["ends_with"]
        if "starts_with" in ev:
            spec["starts"] = ev["starts_with"]
        if any(not isinstance(x, str) for x in spec.get("contains", []) + spec.get("absent", [])):
            return None, "text check with non-text values"
        return spec, None
    if isinstance(ev, str) and len(ids) == 1 and re.search(r"\b(cell|text|reads?)\b", chk, re.I) and \
            not REL_WORDS.search(chk) and ev.lower() not in ("unchanged", "absent", "present", "equal") and \
            len(ev.strip()) >= 4 and "..." not in ev and not re.fullmatch(r"[\d\s.,]+", ev) and \
            not re.search(r"\b(columns?|rows?) *(,|$)|\bdescription text\b", ev, re.I) and \
            target_is_element(chk, ids[0]):
        return {"kind": "text", "id": ids[0], "contains": [ev]}, None

    # family type exists
    if isinstance(ev, dict) and "type_name" in ev and set(ev) <= {"type_name", "family", "count_of_types_with_name"}:
        spec = {"kind": "count_named", "cls": "FamilySymbol", "name": ev["type_name"],
                "expect": ev.get("count_of_types_with_name", 1)}
        if ev.get("family"):
            spec["family"] = ev["family"]
        return spec, None
    # exactly one <class> named 'X'
    if isinstance(ev, dict) and set(ev) <= {"count", "count_with_name", "name", "count_of_schedules_with_name"} and \
            any(k in ev for k in ("count", "count_with_name", "count_of_schedules_with_name")):
        q = QUOTED_RE.search(chk)
        name = ev.get("name") or (q.group(1) if q else None)
        n = ev.get("count", ev.get("count_with_name", ev.get("count_of_schedules_with_name")))
        if name and isinstance(n, int) and re.search(r"named|with Description", chk):
            if re.search(r"Revision with Description", chk):
                return {"kind": "count_named", "cls": "Revision", "name": name, "expect": n}, None
            for rx, cls in CLASS_WORDS:
                if re.search(rx, chk):
                    return {"kind": "count_named", "cls": cls, "name": name, "expect": n}, None
    if isinstance(ev, dict) and set(ev) <= {"sheet_number", "count"} and "sheet_number" in ev and "count" in ev:
        return {"kind": "count_named", "cls": "ViewSheet", "name": ev["sheet_number"], "expect": ev["count"]}, None

    # no / n instances of schedule N on sheet X
    m = re.search(r"\b(?:No|(\d+)) (?:ScheduleSheetInstances?|instances?) of schedule (\d{6,9}) on (?:sheet )?([A-Z][\w.\-]*\d)\b", chk)
    if m and isinstance(ev, int) and not isinstance(ev, bool) and len(chk) < 120:
        return {"kind": "count_owned", "sheet": m.group(3), "cls": "ScheduleSheetInstance", "schedule": int(m.group(2)),
                "expect": ev}, None
    # View N: GetCategoryHidden(OST_X) is true|false
    m = re.search(r"\bView (\d{6,9})\b.*GetCategoryHidden\((?:BuiltInCategory\.)?(OST_\w+)\)", chk)
    if m and isinstance(ev, bool) and len(ids) == 1:
        return {"kind": "cat_hidden", "view": int(m.group(1)), "cat": m.group(2), "expect": ev}, None

    # parameter 'X' of one element / of listed sheets
    pm = re.search(r"(?:param(?:eter)?|value of|field)\s+'([^']{1,60})'", chk, re.I)
    if pm and len(ids) == 1 and isinstance(ev, (str, int, float)) and not isinstance(ev, bool) and not REL_WORDS.search(chk):
        return {"kind": "prop", "target": {"id": ids[0]}, "name": pm.group(1), "op": "eq", "expect": ev}, None
    m = re.search(r"have '([^']{1,60})'\s*=\s*'([^']*)'", chk)
    sheets = re.findall(r"\b([A-Z]{1,2}-?P\d[\w.]*\d)\b", chk)
    if m and sheets and isinstance(ev, dict) and set(ev) <= {"count", "value"}:
        return {"kind": "multi", "parts": [{"kind": "prop", "target": {"sheet": s}, "name": m.group(1), "op": "eq",
                                            "expect": ev.get("value", m.group(2))} for s in dict.fromkeys(sheets)],
                "count": ev.get("count")}, None
    return None, "free-form check (no rule matched)"


# ---------------------------------------------------------------- emit
PRELUDE = r'''var P = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
if (parameters != null)
    foreach (var o in parameters)
    {
        string s = Convert.ToString(o) ?? "";
        int k = s.IndexOf('=');
        if (k > 0) P[s.Substring(0, k).Trim()] = s.Substring(k + 1).Trim();
    }
string Arg(string key, string def) => P.TryGetValue(key, out var v) && v.Length > 0 ? v : def;
string tag = Arg("tag", "untagged");
int offset = 0; int.TryParse(Arg("offset", "0"), out offset);
int max = 2600; int.TryParse(Arg("max", "2600"), out max);
string stage = "start";
try
{
    stage = "document guard";
    Document doc = document;
    string want = Arg("title", DEFAULT_TITLE);
    if (want.Length > 0 && (document.Title ?? "").IndexOf(want, StringComparison.OrdinalIgnoreCase) < 0)
    {
        doc = null;
        foreach (Document d in document.Application.Documents)
            if (!d.IsLinked && (d.Title ?? "").IndexOf(want, StringComparison.OrdinalIgnoreCase) >= 0) { doc = d; break; }
        if (doc == null) return tag + " " + MARK + " done=0 skipped=0 failed=1\nno open document title contains " + want + " (active " + document.Title + ")";
    }
    string Norm(string s)
    {
        if (s == null) return null;
        s = s.Replace('‘', '\'').Replace('’', '\'').Replace('“', '"').Replace('”', '"');
        return System.Text.RegularExpressions.Regex.Replace(s, "\\s+", " ").Trim();
    }
    string Cut(string s) => s == null ? "null" : (s.Length > 140 ? s.Substring(0, 140) + "~" : s);
    Element El(long n) => doc.GetElement(new ElementId(n));
    ViewSheet Sheet(string num) => new FilteredElementCollector(doc).OfClass(typeof(ViewSheet)).Cast<ViewSheet>()
        .FirstOrDefault(s => string.Equals(s.SheetNumber, num, StringComparison.OrdinalIgnoreCase));
    string Txt(Element e)
    {
        if (e == null) return null;
        if (e is TextNote tn) return tn.Text;
        if (e is IndependentTag it) return it.TagText;
        if (e is ViewSchedule vs)
        {
            var parts = new List<string>();
            foreach (var st in new[] { SectionType.Header, SectionType.Body })
            {
                TableSectionData sd = vs.GetTableData().GetSectionData(st);
                if (sd == null) continue;
                for (int r = 0; r < sd.NumberOfRows; r++)
                    for (int c = 0; c < sd.NumberOfColumns; c++) { string t = vs.GetCellText(st, r, c); if (!string.IsNullOrEmpty(t)) parts.Add(t); }
            }
            return string.Join(" | ", parts);
        }
        Parameter p = e.LookupParameter("Note Text") ?? e.LookupParameter("Text");
        if (p != null && p.StorageType == StorageType.String) return p.AsString();
        return e.Name;
    }
    string PStr(Parameter p)
    {
        if (p == null) return null;
        if (!p.HasValue) return "";
        if (p.StorageType == StorageType.String) return p.AsString() ?? "";
        if (p.StorageType == StorageType.ElementId) { string v = p.AsValueString(); return string.IsNullOrEmpty(v) ? p.AsElementId().Value.ToString() : v; }
        return p.AsValueString() ?? (p.StorageType == StorageType.Integer ? p.AsInteger().ToString() : p.AsDouble().ToString(System.Globalization.CultureInfo.InvariantCulture));
    }
    string Prop(Element e, string name)
    {
        if (e == null) return null;
        Element et = doc.GetElement(e.GetTypeId());
        if (e is ProjectInfo pi)
            switch (name)
            {
                case "Name": return pi.Name; case "Number": return pi.Number; case "Address": return pi.Address;
                case "ClientName": return pi.ClientName; case "Status": return pi.Status; case "BuildingName": return pi.BuildingName;
                case "Author": return pi.Author; case "OrganizationName": return pi.OrganizationName; case "IssueDate": return pi.IssueDate;
            }
        if (e is Revision rv)
            switch (name)
            {
                case "Description": return rv.Description; case "RevisionDate": return rv.RevisionDate; case "RevisionNumber": return rv.RevisionNumber;
                case "Issued": return rv.Issued ? "true" : "false"; case "Visibility": return rv.Visibility.ToString(); case "SequenceNumber": return rv.SequenceNumber.ToString();
            }
        switch (name)
        {
            case "Name": return e.Name;
            case "SheetNumber": return (e as ViewSheet)?.SheetNumber;
            case "Type": return et == null ? null : ((et as ElementType)?.FamilyName + ": " + et.Name);
            case "TypeId": return e.GetTypeId().Value.ToString();
            case "Family": return (et as ElementType)?.FamilyName;
            case "Category": return e.Category?.Name;
            case "Level": return e.LevelId == ElementId.InvalidElementId ? ((e as MEPCurve)?.ReferenceLevel?.Name) : doc.GetElement(e.LevelId)?.Name;
            case "Workset": return doc.IsWorkshared ? doc.GetWorksetTable().GetWorkset(e.WorksetId)?.Name : null;
            case "OwnerViewId": return e.OwnerViewId.Value.ToString();
            case "Text": return Txt(e);
        }
        Parameter p = e.LookupParameter(name);
        if (p == null && et != null) p = et.LookupParameter(name);
        return p == null ? null : PStr(p);
    }
    double? Num(string s)
    {
        if (s == null) return null;
        var m = System.Text.RegularExpressions.Regex.Match(s, "-?\\d+(\\.\\d+)?");
        double d;
        return m.Success && double.TryParse(m.Value, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out d) ? d : (double?)null;
    }
    bool Cmp(string obs, string op, string exp, bool numeric, double tol)
    {
        if (obs == null) return false;
        string a = Norm(obs), b = Norm(exp);
        switch (op)
        {
            case "contains": return a.IndexOf(b, StringComparison.OrdinalIgnoreCase) >= 0;
            case "not_contains": return a.IndexOf(b, StringComparison.OrdinalIgnoreCase) < 0;
            case "starts": return a.StartsWith(b, StringComparison.OrdinalIgnoreCase);
            case "ends": return a.EndsWith(b, StringComparison.OrdinalIgnoreCase);
        }
        if (numeric) { double? x = Num(a), y = Num(b); return x.HasValue && y.HasValue && Math.Abs(x.Value - y.Value) <= tol; }
        return a == b || string.Equals(a, b, StringComparison.OrdinalIgnoreCase) && (a == "true" || a == "false");
    }
    XYZ Loc(Element e)
    {
        if (e is TextNote tn) return tn.Coord;
        if (e is IndependentTag it) return it.TagHeadPosition;
        if (e?.Location is LocationPoint lp) return lp.Point;
        if (e?.Location is LocationCurve lc && lc.Curve != null) return lc.Curve.Evaluate(0.5, true);
        return null;
    }
    int CountNamed(string cls, string name, string fam)
    {
        Type t = typeof(Element).Assembly.GetType("Autodesk.Revit.DB." + cls, false, true);
        if (t == null) throw new ArgumentException("unknown class " + cls);
        int n = 0;
        foreach (Element e in new FilteredElementCollector(doc).OfClass(t))
        {
            string nm = e is Revision r ? r.Description : e is ViewSheet vs ? vs.SheetNumber : e.Name;
            if (nm != name) continue;
            if (fam != null && ((e as ElementType)?.FamilyName ?? "").IndexOf(fam, StringComparison.OrdinalIgnoreCase) < 0) continue;
            n++;
        }
        return n;
    }
    var lines = new List<string>();
    int pass = 0, fail = 0, err = 0, ran = 0, used = tag.Length + 120, next = -1;
    void R(int idx, string id, string verdict, string kind, string obs, string exp)
    {
        ran++;
        if (verdict == "PASS") pass++; else if (verdict == "FAIL") fail++; else err++;
        if (idx < offset || next >= 0) return;
        string line = id + " " + verdict + " " + kind + " obs=" + Cut(obs) + " exp=" + Cut(exp);
        if (used + line.Length + 1 > max) { next = idx; return; }
        lines.Add(line);
        used += line.Length + 1;
    }
'''

POSTLUDE = r'''    stage = "summary";
    return tag + " " + MARK + " done=" + (pass + fail) + " skipped=0 failed=" + (fail + err) + (next >= 0 ? " truncated next=" + next : "")
        + "\n" + string.Join("\n", lines) + "\nSUMMARY pass=" + pass + " fail=" + fail + " error=" + err + " manual=" + MANUAL + " items=" + ITEMS;
}
catch (Exception ex)
{
    return tag + " " + MARK + " done=0 skipped=0 failed=1\nFAILED @" + stage + ": " + ex.GetType().Name + ": " + ex.Message;
}
'''


def _sval(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v.is_integer():
        return str(v)
    return str(v)


def emit_item(idx, iid, spec, depth=0):
    """C# statements for one item (inside its own try)."""
    k = spec.get("kind")
    L = []
    I = cs(iid)
    if k == "exists":
        ids = [int(x) for x in spec["ids"]]
        want = bool(spec.get("expect", True))
        L.append(f"var ids = new long[] {{ {', '.join(str(x) for x in ids)} }};")
        L.append("var obs = ids.Select(n => n + (El(n) == null ? \":absent\" : \":present\")).ToList();")
        L.append(f"bool ok = ids.All(n => (El(n) != null) == {'true' if want else 'false'});")
        L.append(f"R({idx}, {I}, ok ? \"PASS\" : \"FAIL\", \"exists\", string.Join(\",\", obs), {cs(('all present' if want else 'all absent'))});")
    elif k == "prop":
        t = spec.get("target", {})
        if "id" in t:
            L.append(f"Element e = El({int(t['id'])});")
        elif "sheet" in t:
            L.append(f"Element e = Sheet({cs(t['sheet'])});")
        elif t.get("projinfo"):
            L.append("Element e = doc.ProjectInformation;")
        elif "revision" in t:
            L.append(f"Element e = El({int(t['revision'])});")
        else:
            raise ValueError("prop target needs id, sheet, projinfo or revision")
        exp = spec.get("expect")
        numeric = isinstance(exp, (int, float)) and not isinstance(exp, bool)
        tol = float(spec.get("tol", 0.001))
        op = spec.get("op", "eq")
        L.append(f"string obs = e == null ? \"<target missing>\" : (Prop(e, {cs(spec['name'])}) ?? \"<no such parameter>\");")
        L.append(f"bool ok = e != null && Cmp(obs, {cs(op)}, {cs(_sval(exp))}, {'true' if numeric else 'false'}, {tol!r});")
        L.append(f"R({idx}, {I}, ok ? \"PASS\" : \"FAIL\", {cs('prop ' + spec['name'])}, obs, {cs(op + ' ' + _sval(exp))});")
    elif k == "text":
        L.append(f"Element e = El({int(spec['id'])});")
        L.append("string obs = e == null ? null : Norm(Txt(e));")
        L.append("var bad = new List<string>();")
        L.append("if (obs == null) bad.Add(\"element missing\");")
        L.append("else {")
        exps = []
        if spec.get("equals") is not None:
            L.append(f"  if (!Cmp(obs, \"eq\", {cs(spec['equals'])}, false, 0)) bad.Add(\"not equal\");")
            exps.append("= " + str(spec["equals"]))
        for s in spec.get("contains", []):
            L.append(f"  if (!Cmp(obs, \"contains\", {cs(s)}, false, 0)) bad.Add(\"missing: \" + {cs(s[:40])});")
            exps.append("has " + s)
        for s in spec.get("absent", []):
            L.append(f"  if (!Cmp(obs, \"not_contains\", {cs(s)}, false, 0)) bad.Add(\"present: \" + {cs(s[:40])});")
            exps.append("lacks " + s)
        if spec.get("starts"):
            L.append(f"  if (!Cmp(obs, \"starts\", {cs(spec['starts'])}, false, 0)) bad.Add(\"bad start\");")
            exps.append("starts " + spec["starts"])
        if spec.get("ends"):
            L.append(f"  if (!Cmp(obs, \"ends\", {cs(spec['ends'])}, false, 0)) bad.Add(\"bad end\");")
            exps.append("ends " + spec["ends"])
        L.append("}")
        L.append(f"R({idx}, {I}, bad.Count == 0 ? \"PASS\" : \"FAIL\", \"text\", (bad.Count > 0 ? \"[\" + string.Join(\"; \", bad) + \"] \" : \"\") + obs, {cs('; '.join(exps))});")
    elif k == "count_named":
        fam = spec.get("family")
        L.append(f"int n = CountNamed({cs(spec['cls'])}, {cs(spec['name'])}, {cs(fam) if fam else 'null'});")
        L.append(f"R({idx}, {I}, n == {int(spec['expect'])} ? \"PASS\" : \"FAIL\", {cs('count_named ' + spec['cls'])}, n.ToString(), {cs(str(spec['expect']) + ' named ' + spec['name'])});")
    elif k == "count_owned":
        if "view" in spec:
            L.append(f"View v = El({int(spec['view'])}) as View;")
        else:
            L.append(f"View v = Sheet({cs(spec['sheet'])});")
        L.append("int n = -1;")
        L.append("if (v != null) {")
        L.append("  var q = new FilteredElementCollector(doc).OwnedByView(v.Id).WhereElementIsNotElementType().ToElements().AsEnumerable();")
        if spec.get("cat"):
            cat = spec["cat"] if spec["cat"].startswith("OST_") else "OST_" + spec["cat"]
            L.append(f"  q = q.Where(x => x.Category != null && x.Category.Id.Value == (long)BuiltInCategory.{cat});")
        if spec.get("cls"):
            L.append(f"  q = q.Where(x => x.GetType().Name == {cs(spec['cls'])});")
        if spec.get("text") is not None:
            L.append(f"  q = q.Where(x => Norm(Txt(x)) == Norm({cs(spec['text'])}));")
        if spec.get("schedule"):
            L.append(f"  q = q.Where(x => x is ScheduleSheetInstance si && si.ScheduleId.Value == {int(spec['schedule'])});")
        L.append("  n = q.Count();")
        L.append("}")
        L.append(f"R({idx}, {I}, n == {int(spec['expect'])} ? \"PASS\" : \"FAIL\", \"count_owned\", v == null ? \"<view missing>\" : n.ToString(), {cs(str(spec['expect']))});")
    elif k == "tags":
        hosts = [int(x) for x in spec["hosts"]]
        L.append(f"var hosts = new long[] {{ {', '.join(str(x) for x in hosts)} }};")
        if spec.get("view"):
            L.append(f"var tq = new FilteredElementCollector(doc).OwnedByView(new ElementId({int(spec['view'])})).OfClass(typeof(IndependentTag)).Cast<IndependentTag>().ToList();")
        else:
            L.append("var tq = new FilteredElementCollector(doc).OfClass(typeof(IndependentTag)).Cast<IndependentTag>().ToList();")
        L.append("var per = hosts.Select(h => tq.Count(t => t.GetTaggedLocalElementIds().Any(x => x.Value == h))).ToList();")
        L.append(f"bool ok = per.All(c => c == {int(spec['expect'])});")
        L.append(f"R({idx}, {I}, ok ? \"PASS\" : \"FAIL\", \"tags\", string.Join(\",\", hosts.Select((h, j) => h + \":\" + per[j])), {cs(str(spec['expect']) + ' per host')});")
    elif k == "location":
        exp = [float(x) for x in spec["expect"]]
        tol = float(spec.get("tol", 0.01))
        L.append(f"XYZ p = Loc(El({int(spec['id'])}));")
        L.append(f"var ex = new double[] {{ {', '.join(repr(x) for x in exp)} }};")
        L.append("bool ok = p != null && Math.Abs(p.X - ex[0]) <= " + repr(tol) + " && Math.Abs(p.Y - ex[1]) <= " + repr(tol)
                 + " && (ex.Length < 3 || Math.Abs(p.Z - ex[2]) <= " + repr(tol) + ");")
        L.append("string obs = p == null ? \"<no location>\" : Math.Round(p.X, 4) + \",\" + Math.Round(p.Y, 4) + \",\" + Math.Round(p.Z, 4);")
        L.append(f"R({idx}, {I}, ok ? \"PASS\" : \"FAIL\", \"location\", obs, {cs(','.join(str(x) for x in exp) + ' tol ' + str(tol))});")
    elif k == "cat_hidden":
        cat = spec["cat"] if spec["cat"].startswith("OST_") else "OST_" + spec["cat"]
        L.append(f"View v = El({int(spec['view'])}) as View;")
        L.append(f"bool h = v != null && v.GetCategoryHidden(new ElementId(BuiltInCategory.{cat}));")
        L.append(f"R({idx}, {I}, v != null && h == {'true' if spec['expect'] else 'false'} ? \"PASS\" : \"FAIL\", {cs('cat_hidden ' + cat)}, v == null ? \"<view missing>\" : (h ? \"true\" : \"false\"), {cs(str(bool(spec['expect'])).lower())});")
    elif k == "multi":
        L.append("int mp0 = pass, mf0 = fail, me0 = err;")
        for j, part in enumerate(spec["parts"]):
            L.extend(emit_item(idx, f"{iid}.{j + 1}", part, depth + 1))
        if spec.get("count") is not None:
            L.append(f"R({idx}, {I}, (pass - mp0) == {int(spec['count'])} && fail == mf0 && err == me0 ? \"PASS\" : \"FAIL\", \"multi\", (pass - mp0) + \" parts pass\", {cs(str(spec['count']) + ' parts pass')});")
    else:
        raise ValueError(f"unknown probe kind {k!r}")
    if k == "multi":
        return L
    return [f"{{ // {iid}", f"    stage = {cs('item ' + str(iid))};", "    try", "    {"] + ["        " + x for x in L] + ["    }",
            f"    catch (Exception ex) {{ R({idx}, {I}, \"ERROR\", {cs(k)}, ex.GetType().Name + \": \" + ex.Message, \"\"); }}", "}"]


def build(expected, task_id=None, title="", src_name="expected.json", src_sha=""):
    task_id = task_id or expected.get("task_id") or "TASK"
    items = expected.get("items") or []
    probed, manual, blocks = [], [], []
    for idx, it in enumerate(items):
        iid = str(it.get("id", f"#{idx}"))
        spec, why = infer(it)
        if spec is None:
            manual.append({"id": iid, "reason": why})
            continue
        try:
            stmts = emit_item(idx, iid, spec)
        except (KeyError, ValueError, TypeError) as e:
            manual.append({"id": iid, "reason": f"probe spec not expressible: {e}"})
            continue
        if spec.get("kind") == "multi":
            stmts = ["{", f"    stage = {cs('item ' + iid)};"] + ["    " + s for s in stmts] + ["}"]
        blocks.extend("    " + s for s in stmts)
        probed.append({"id": iid, "kind": spec.get("kind")})
    if not probed:
        return None, probed, manual, None
    mark = f"VERIFY-PROBE {task_id} {VERSION}"
    header = (f"// swarm verify-probe {task_id} {VERSION} | transactionMode \"none\" (read-only) | generated by tools/verify_probe.py "
              f"from {src_name} sha {src_sha[:12]}\n"
              f"// Re-queries {len(probed)} of {len(items)} expected items; manual (verifier checks by hand): "
              f"{', '.join(m['id'] for m in manual) or 'none'}\n"
              f"// parameters: [\"tag=<task-id> verify\", \"title=<doc substring>\", \"offset=<n>\", \"max=<chars>\"]; "
              f"return: line 1 marker + done=/failed=, one line per item, SUMMARY line.\n")
    code = (header + f"const string MARK = {cs(mark)};\nconst string DEFAULT_TITLE = {cs(title)};\n"
            f"const int MANUAL = {len(manual)};\nconst int ITEMS = {len(items)};\n" + PRELUDE + "\n".join(blocks) + "\n" + POSTLUDE)
    return code, probed, manual, mark


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("expected")
    ap.add_argument("--out", required=True)
    ap.add_argument("--task-id")
    ap.add_argument("--title", default="", help="default document title substring baked into the probe")
    a = ap.parse_args(argv)
    p = Path(a.expected)
    try:
        raw = p.read_bytes()
        exp = json.loads(raw.decode("utf-8-sig"))
        if not isinstance(exp, dict) or not isinstance(exp.get("items"), list):
            raise ValueError("expected.json needs an items array")
    except (OSError, ValueError) as e:
        print(json.dumps({"error": f"cannot read {p}: {e}"}))
        return 2
    code, probed, manual, mark = build(exp, a.task_id, a.title, p.name, hashlib.sha256(raw).hexdigest())
    out = None
    sha = None
    if code is not None:
        outp = Path(a.out)
        outp.parent.mkdir(parents=True, exist_ok=True)
        outp.write_text(code, encoding="utf-8", newline="\n")
        out = str(outp.resolve()).replace("\\", "/")
        sha = hashlib.sha256(code.encode("utf-8")).hexdigest()
    print(json.dumps({"task_id": a.task_id or exp.get("task_id"), "out": out, "sha256": sha,
                      "marker": (f"// swarm verify-probe {a.task_id or exp.get('task_id') or 'TASK'} {VERSION}" if out else None),
                      "probed": probed, "manual": manual, "coverage": f"{len(probed)}/{len(exp['items'])}"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
