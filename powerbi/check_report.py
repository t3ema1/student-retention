"""Check the Power BI report files against the semantic model files. No database needed.

Usage: python powerbi/check_report.py
Stops with a list of problems if: a JSON file does not parse; pages.json does not match the page
folders; a visual folder name differs from its "name"; a field used in any visual or page (Column or
Measure with Entity and Property, in projections, sort, filters or objects) is not a column or measure of
that table in the TMDL files; two visuals on a page overlap or one leaves the 1280 x 720 page; a visual
has no title, or a textbox has no text. On success it prints the visual counts and a table per page.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = HERE / "StudentRetention.SemanticModel" / "definition" / "tables"
REPORT = HERE / "StudentRetention.Report" / "definition"
NAME = r"'[^']+'|[A-Za-z_]\w*"
WIDTH, HEIGHT = 1280, 720


def unquote(name: str) -> str:
    return name.strip().strip("'")


def model_fields() -> dict:
    """table -> {"Column": set of columns, "Measure": set of measures}"""
    tables = {}
    for path in sorted(MODEL.glob("*.tmdl")):
        table = None
        for line in path.read_text(encoding="utf-8").split("\n"):
            line = line.rstrip("\r")
            if line.startswith("table "):
                table = unquote(line[6:])
                tables[table] = {"Column": set(), "Measure": set()}
            elif table and (m := re.match(rf"\t(column|measure) ({NAME})( =.*)?$", line)):
                tables[table]["Column" if m.group(1) == "column" else "Measure"].add(unquote(m.group(2)))
    return tables


def literal(node) -> str:
    if "Measure" in node["expr"]:  # text that Power BI takes from a measure, so it follows the slicers
        measure = node["expr"]["Measure"]
        return f"(text from {measure['Expression']['SourceRef']['Entity']}[{measure['Property']}])"
    return node["expr"]["Literal"]["Value"].strip("'").replace("''", "'")


def walk(node, aliases, used, problems, where):
    """Collect every Column or Measure reference below node. aliases maps a filter alias to its table."""
    if isinstance(node, dict):
        if isinstance(node.get("From"), list):
            aliases = {**aliases, **{f["Name"]: f["Entity"] for f in node["From"]}}
        for kind in ("Column", "Measure"):
            ref = node.get(kind)
            if isinstance(ref, dict) and "Property" in ref and "Expression" in ref:
                src = ref["Expression"].get("SourceRef", {})
                entity = src.get("Entity") or aliases.get(src.get("Source"))
                used.append((kind, entity, ref["Property"]))
        for value in node.values():
            walk(value, aliases, used, problems, where)
    elif isinstance(node, list):
        for item in node:
            walk(item, aliases, used, problems, where)


def title_of(visual: dict) -> str:
    v = visual["visual"]
    if v["visualType"] == "textbox":
        runs = [r["value"] for p in v["objects"]["general"][0]["properties"]["paragraphs"] for r in p["textRuns"]]
        return " ".join(runs).strip()
    if v["visualType"] == "slicer":
        return literal(v["objects"]["header"][0]["properties"]["text"]) if "header" in v.get("objects", {}) else ""
    title = v.get("visualContainerObjects", {}).get("title", [{}])[0].get("properties", {})
    return literal(title["text"]) if "text" in title and literal(title.get("show", {"expr": {"Literal": {"Value": "true"}}})) == "true" else ""


def main() -> None:
    sys.stdout.reconfigure(errors="replace")  # report text may hold characters the Windows console cannot print
    problems, fields = [], model_fields()
    data = {}
    for path in sorted(REPORT.parent.rglob("*.json")) + sorted(REPORT.parent.rglob(".platform")) + [REPORT.parent / "definition.pbir"]:
        try:
            data[path] = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError) as err:
            problems.append(f"{path.relative_to(HERE)}: cannot read as JSON ({err})")
    pages_json = REPORT / "pages" / "pages.json"
    folders = sorted(p.name for p in (REPORT / "pages").iterdir() if p.is_dir())
    if pages_json in data:
        order = data[pages_json]["pageOrder"]
        if sorted(order) != folders:
            problems.append(f"pages.json lists {sorted(order)} but the page folders are {folders}")
        if data[pages_json]["activePageName"] not in order:
            problems.append("pages.json: activePageName is not in pageOrder")
    else:
        order = folders
    report_rows = {}
    for page_id in order:
        page_file = REPORT / "pages" / page_id / "page.json"
        page = data.get(page_file)
        if page is None:
            problems.append(f"page folder {page_id} has no readable page.json")
            continue
        if page["name"] != page_id:
            problems.append(f"page folder {page_id}: page.json name is {page['name']}")
        used, rows, boxes = [], [], []
        walk(page, {}, used, problems, page_id)
        ids = set()
        for vfile in sorted((REPORT / "pages" / page_id / "visuals").glob("*/visual.json")):
            v = data.get(vfile)
            if v is None:
                continue
            if v["name"] != vfile.parent.name:
                problems.append(f"{page_id}: visual folder {vfile.parent.name} but name is {v['name']}")
            ids.add(v["name"])
            local = []
            walk(v, {}, local, problems, v["name"])
            used += local
            pos = v["position"]
            x, y, w, h = pos["x"], pos["y"], pos["width"], pos["height"]
            if x < 0 or y < 0 or x + w > WIDTH or y + h > HEIGHT:
                problems.append(f"{page_id}/{v['name']}: leaves the {WIDTH} x {HEIGHT} page ({x}, {y}, {w}, {h})")
            boxes.append((v["name"], x, y, x + w, y + h))
            title = title_of(v)
            if not title:
                problems.append(f"{page_id}/{v['name']} ({v['visual']['visualType']}): no title or text")
            rows.append((y, x, v["visual"]["visualType"], title, sorted({f"{e}[{p}]" for _, e, p in local})))
        for tgt in page.get("visualInteractions", []):
            if tgt["source"] not in ids or tgt["target"] not in ids:
                problems.append(f"{page_id}: visualInteractions names an unknown visual")
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                if a[1] < b[3] and b[1] < a[3] and a[2] < b[4] and b[2] < a[4]:
                    problems.append(f"{page_id}: visuals {a[0]} and {b[0]} overlap")
        for kind, entity, prop in used:
            if entity not in fields or prop not in fields[entity][kind]:
                problems.append(f"{page_id}: {kind} {entity}[{prop}] does not exist in the model")
        report_rows[page_id] = (page["displayName"], rows)
    if problems:
        print("Report check FAILED:\n  " + "\n  ".join(dict.fromkeys(problems)))
        sys.exit(1)
    counts = ", ".join(f"{name}: {len(rows)} visuals" for name, rows in report_rows.values())
    print(f"Report check passed: {len(report_rows)} pages ({counts})")
    for name, rows in report_rows.values():
        print(f"\n{name}")
        for _, _, vtype, title, used in sorted(rows):
            print(f"  {vtype:<22}{title[:60]:<62}{', '.join(used)}"[:230])


if __name__ == "__main__":
    main()
