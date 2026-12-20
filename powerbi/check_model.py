"""Check the Power BI semantic model files against the reporting schema in PostgreSQL.

Usage: python powerbi/check_model.py
Reads the TMDL files in powerbi/StudentRetention.SemanticModel and stops with a list of problems if:
a table or sourceColumn does not exist in the reporting schema, a reporting column is missing from the
model, a relationship or sortByColumn names a missing column, a measure uses a measure or column that
does not exist, two lineageTags are equal, or a file is indented with spaces.
Then it runs the SQL equivalent of each base measure, so the values can be compared with Power BI.
Connects with the usual PGHOST, PGPORT, PGUSER, PGPASSWORD and PGDATABASE variables.
"""
import os
import re
import sys
from pathlib import Path

import psycopg

MODEL = Path(__file__).resolve().parent / "StudentRetention.SemanticModel" / "definition"
NAME = r"'[^']+'|[A-Za-z_][\w]*"

# Base measures: name -> SQL that should give the same value in Power BI with no filters
CHECKS = [
    ("Students", "select sum(started) from reporting.fct_enrolment", "{:,.0f}"),
    ("Dropouts", "select sum(dropped_out) from reporting.fct_enrolment", "{:,.0f}"),
    ("Dropout rate", "select avg(dropped_out::numeric) from reporting.fct_enrolment", "{:.1%}"),
    ("Withdrawals", "select sum(withdrew) from reporting.fct_enrolment", "{:,.0f}"),
    ("Silent quits", "select sum(quit_silently) from reporting.fct_enrolment", "{:,.0f}"),
    ("Submitted an assignment", "select sum(submitted_assignment) from reporting.fct_enrolment", "{:,.0f}"),
    ("Stayed to the end", "select sum(stayed_to_end) from reporting.fct_enrolment", "{:,.0f}"),
    ("Passed", "select sum(passed) from reporting.fct_enrolment", "{:,.0f}"),
    ("Names on list", "select count(*) from reporting.fct_contact_list", "{:,.0f}"),
    ("Students listed", "select count(distinct enrolment_id) from reporting.fct_contact_list", "{:,.0f}"),
    ("Reachable dropouts", "select sum(reachable_dropout) from reporting.fct_contact_list", "{:,.0f}"),
    ("Dropouts listed in time",
     "select sum(reachable_dropout) from reporting.fct_contact_list where is_new_this_week = 1", "{:,.0f}"),
    ("Future dropouts (week 2 roster)",
     "select sum(future_dropouts) from reporting.fct_weekly_roster where week_number = 2", "{:,.0f}"),
    ("Share of dropouts listed in time",
     ("select (select sum(reachable_dropout) from reporting.fct_contact_list where is_new_this_week = 1)::numeric"
      " / (select sum(future_dropouts) from reporting.fct_weekly_roster where week_number = 2)"), "{:.1%}"),
]


def unquote(name: str) -> str:
    return name.strip().strip("'")


def parse() -> tuple[dict, list, list, list, list]:
    """Returns tables, relationships, lineage tags (with file), indentation problems and expressions."""
    tables, rels, tags, indent = {}, [], [], []
    for path in sorted(MODEL.rglob("*.tmdl")):
        if path.parent.name == "cultures":  # written by Power BI itself (search terms as JSON), not part of the model we check
            continue
        text = path.read_text(encoding="utf-8")
        in_source, table = False, None
        for number, line in enumerate(text.split("\n"), 1):
            line = line.rstrip("\r")
            if not line.strip():
                in_source = False
                continue
            if in_source:  # the M query is indented with tabs, then spaces
                if m := re.search(r'Item="([^"]+)"', line):
                    tables[table]["item"] = m.group(1)
                continue
            if line.startswith(" ") or re.match(r"\t+ ", line):
                indent.append(f"{path.name}:{number} indented with spaces")
            s = line.strip()
            if m := re.match(r"lineageTag: (\S+)", s):
                tags.append((m.group(1), path.name))
            if s == "source =":
                in_source = True
            if line.startswith("table "):
                table = unquote(line[6:])
                tables[table] = {"columns": {}, "measures": {}, "item": None}
            elif table and (m := re.match(rf"column ({NAME})\s*$", s)) and line.startswith("\tcolumn"):
                col = {"source": None, "sort": None}
                tables[table]["columns"][unquote(m.group(1))] = col
                current = col
            elif table and (m := re.match(rf"measure ({NAME}) = (.*)$", s)) and line.startswith("\tmeasure"):
                tables[table]["measures"][unquote(m.group(1))] = m.group(2)
            elif table and (m := re.match(r"sourceColumn: (.*)$", s)):
                current["source"] = m.group(1)
            elif table and (m := re.match(rf"sortByColumn: ({NAME})$", s)):
                current["sort"] = unquote(m.group(1))
            if path.name == "relationships.tmdl" and (m := re.match(rf"(fromColumn|toColumn): ({NAME})\.({NAME})$", s)):
                end = (unquote(m.group(2)), unquote(m.group(3)))
                if m.group(1) == "fromColumn":
                    rels.append({"from": end})
                else:
                    rels[-1]["to"] = end
    return tables, rels, tags, indent


def main() -> None:
    tables, rels, tags, indent = parse()
    problems = list(indent)
    with psycopg.connect(host=os.getenv("PGHOST", "localhost"), port=os.getenv("PGPORT", "5432"),
                         user=os.getenv("PGUSER", "postgres"), password=os.getenv("PGPASSWORD") or None,
                         dbname=os.getenv("PGDATABASE", "student_retention")) as conn:
        db = {}
        for t, c in conn.execute("select table_name, column_name from information_schema.columns where table_schema = 'reporting'"):
            db.setdefault(t, set()).add(c)
        for name, t in tables.items():
            if t["item"] not in db:
                problems.append(f"Table '{name}': reporting.{t['item']} does not exist")
                continue
            used = set()
            for cname, c in t["columns"].items():
                used.add(c["source"])
                if c["source"] not in db[t["item"]]:
                    problems.append(f"Column '{name}'[{cname}]: sourceColumn {c['source']} is not in reporting.{t['item']}")
                if c["sort"] and c["sort"] not in t["columns"]:
                    problems.append(f"Column '{name}'[{cname}]: sortByColumn {c['sort']} is not a column of '{name}'")
            for missing in sorted(db[t["item"]] - used):
                problems.append(f"Table '{name}': reporting column {t['item']}.{missing} is not in the model")
        for r in rels:
            for end in ("from", "to"):
                tab, column = r[end]
                if tab not in tables or column not in tables[tab]["columns"]:
                    problems.append(f"Relationship {end}Column {tab}.{column} does not exist")
        all_measures = {m for t in tables.values() for m in t["measures"]}
        # Power BI refuses a measure named like a column of its own table, or like another measure (case ignored)
        measure_home = {}
        for name, t in tables.items():
            column_names = {c.lower() for c in t["columns"]}
            for mname in t["measures"]:
                if mname.lower() in column_names:
                    problems.append(f"Measure [{mname}] has the same name as a column of '{name}'")
                if mname.lower() in measure_home:
                    problems.append(f"Measure [{mname}] exists in both '{measure_home[mname.lower()]}' and '{name}'")
                measure_home[mname.lower()] = name
        for name, t in tables.items():
            for mname, dax in t["measures"].items():
                for tab, ref in re.findall(rf"({NAME})?\[([^\]]+)\]", dax):
                    if tab:
                        tab = unquote(tab)
                        if tab not in tables or (ref not in tables[tab]["columns"] and ref not in tables[tab]["measures"]):
                            problems.append(f"Measure [{mname}]: {tab}[{ref}] does not exist")
                    elif ref not in all_measures and not ref.startswith("@"):  # [@name] is a temporary column inside a formula
                        problems.append(f"Measure [{mname}]: [{ref}] is not a measure")
        seen = {}
        for tag, filename in tags:
            if tag in seen:
                problems.append(f"lineageTag {tag} is used in {seen[tag]} and {filename}")
            seen[tag] = filename
        if problems:
            print("Model check FAILED:\n  " + "\n  ".join(problems))
            sys.exit(1)
        print(f"Model check passed: {len(tables)} tables, {sum(len(t['columns']) for t in tables.values())} columns, "
              f"{sum(len(t['measures']) for t in tables.values())} measures, {len(rels)} relationships, {len(tags)} lineage tags")
        print("\nBase measure values (no filters) to compare in Power BI")
        for name, sql, fmt in CHECKS:
            print(f"  {name:<34}{fmt.format(float(conn.execute(sql).fetchone()[0]))}")


if __name__ == "__main__":
    main()
