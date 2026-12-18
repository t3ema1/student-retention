"""Profile the raw OULAD files before any modelling.

Usage: python src/profile_raw.py data/raw/oulad
Prints row counts, nulls, key uniqueness, orphan rows and the facts that
decide how "active" and "dropped out" can be defined.
"""
import sys
from pathlib import Path

import pandas as pd

RUN = ["code_module", "code_presentation"]
ENROL = RUN + ["id_student"]


def load(folder: Path) -> dict[str, pd.DataFrame]:
    tables = {}
    for path in sorted(folder.glob("*.csv")):
        # Blank and "?" both appear as missing markers in copies of this dataset.
        tables[path.stem] = pd.read_csv(path, na_values=["?", ""])
    return tables


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def main(folder: Path) -> None:
    t = load(folder)

    section("Rows, columns, missing values")
    for name, df in t.items():
        nulls = {c: int(n) for c, n in df.isna().sum().items() if n}
        print(f"{name}: {len(df):,} rows x {df.shape[1]} cols | missing: {nulls or 'none'}")

    info, reg = t["studentInfo"], t["studentRegistration"]
    vle, sa = t["studentVle"], t["studentAssessment"]
    assess, courses = t["assessments"], t["courses"]

    section("Keys: duplicate rows per expected key")
    keys = {
        "courses": RUN,
        "studentInfo": ENROL,
        "studentRegistration": ENROL,
        "assessments": ["id_assessment"],
        "studentAssessment": ["id_assessment", "id_student"],
        "vle": ["id_site"],
        "studentVle": ENROL + ["id_site", "date"],
    }
    for name, key in keys.items():
        print(f"{name} {key}: {int(t[name].duplicated(key).sum()):,}")
    print(f"studentVle exact duplicate rows: {int(vle.duplicated().sum()):,}")

    section("Orphans")
    enrol_idx = pd.MultiIndex.from_frame(info[ENROL])
    vle_idx = pd.MultiIndex.from_frame(vle[ENROL].drop_duplicates())
    reg_idx = pd.MultiIndex.from_frame(reg[ENROL])
    print("registrations without info:", len(reg_idx.difference(enrol_idx)))
    print("info without registration:", len(enrol_idx.difference(reg_idx)))
    print("click enrolments without info:", len(vle_idx.difference(enrol_idx)))
    sa = sa.merge(assess, on="id_assessment", how="left", indicator=True)
    print("submissions without assessment:", int((sa["_merge"] != "both").sum()))
    sa_idx = pd.MultiIndex.from_frame(sa[ENROL].drop_duplicates())
    print("submission enrolments without info:", len(sa_idx.difference(enrol_idx)))

    section("People")
    print(f"enrolments: {len(info):,} | unique students: {info.id_student.nunique():,}")
    print(info.groupby("id_student").size().value_counts().head().to_dict(), "enrolments per student")

    section("Final result")
    print(info.final_result.value_counts().to_string())

    m = info.merge(reg, on=ENROL).merge(courses, on=RUN)
    section("Withdrawal date vs final result")
    print(pd.crosstab(m.final_result, m.date_unregistration.notna()).to_string())
    left = m[m.date_unregistration.notna()]
    print("unregistered before/on day 0:", int((left.date_unregistration <= 0).sum()))
    print("unregistered after day 0:", int((left.date_unregistration > 0).sum()))
    print("unregistered after course end:", int((left.date_unregistration > left.module_presentation_length).sum()))
    print("registered after day 0:", int((m.date_registration > 0).sum()))
    print("unregistered before registering:", int((m.date_unregistration < m.date_registration).sum()))
    print("unregistration day quantiles:", left.date_unregistration.quantile([0, .1, .25, .5, .75, .9, 1]).to_dict())

    section("Activity")
    print("click date range:", vle.date.min(), "to", vle.date.max())
    print("sum_click quantiles:", vle.sum_click.quantile([.5, .9, .99, 1]).to_dict())
    act = vle.groupby(ENROL).agg(
        first_day=("date", "min"), last_day=("date", "max"),
        active_days=("date", "nunique"), clicks=("sum_click", "sum"),
    ).reset_index()
    in_course = vle[vle.date >= 0].groupby(ENROL).agg(first_in=("date", "min")).reset_index()
    m = m.merge(act, on=ENROL, how="left").merge(in_course, on=ENROL, how="left")
    print("enrolments with no clicks at all:", int(m.clicks.isna().sum()))
    print("enrolments with no clicks from day 0 on:", int(m.first_in.isna().sum()))
    print(pd.crosstab(m.final_result, m.first_in.isna()).to_string())

    section("Silent before the recorded exit")
    w = m[(m.final_result == "Withdrawn") & (m.date_unregistration > 0) & m.last_day.notna()].copy()
    w["gap"] = w.date_unregistration - w.last_day
    print("days from last click to unregistration:", w.gap.describe(percentiles=[.1, .25, .5, .75, .9]).round(1).to_dict())
    print("share with any click AFTER unregistration:", round(float((w.gap < 0).mean()), 4))
    f = m[(m.final_result == "Fail") & m.last_day.notna()].copy()
    f["left_early"] = f.module_presentation_length - f.last_day
    for d in (14, 28, 56):
        print(f"Fail students silent for the final {d}+ days: {(f.left_early >= d).mean():.1%}")
    p = m[m.final_result.isin(["Pass", "Distinction"]) & m.last_day.notna()]
    for d in (14, 28, 56):
        print(f"Pass/Distinction silent for the final {d}+ days: {((p.module_presentation_length - p.last_day) >= d).mean():.1%}")

    section("Longest silent gap inside the course (active students)")
    days = vle.loc[vle.date >= 0, ENROL + ["date"]].drop_duplicates().sort_values(ENROL + ["date"])
    days["gap"] = days.groupby(ENROL)["date"].diff()
    longest = days.groupby(ENROL)["gap"].max().rename("longest").reset_index()
    g = m.merge(longest, on=ENROL)
    for d in (7, 14, 21, 28):
        s = g.assign(hit=g.longest > d).groupby("final_result").hit.mean().round(3).to_dict()
        print(f"had a gap of more than {d} days and came back:", s)

    section("First assessment")
    print(assess.groupby("assessment_type").agg(n=("id_assessment", "size"), no_date=("date", lambda s: int(s.isna().sum()))).to_string())
    first = (assess[assess.assessment_type != "Exam"].sort_values("date")
             .groupby(RUN).first().reset_index()[RUN + ["id_assessment", "assessment_type", "date", "weight"]])
    print(first.to_string(index=False))
    print("banked submissions:", int(sa.is_banked.sum()))
    sub = sa[(sa.is_banked == 0) & (sa.assessment_type != "Exam")][ENROL].drop_duplicates().assign(submitted=True)
    m = m.merge(sub, on=ENROL, how="left")
    m["submitted"] = m.submitted.notna()
    print(pd.crosstab(m.final_result, m.submitted).to_string())

    section("Draft funnel (all enrolments)")
    n = len(m)
    not_left = m.date_unregistration.isna() | (m.date_unregistration > 0)
    steps = {
        "registered": pd.Series(True, index=m.index),
        "still registered after day 0": not_left,
        "any click from day 0": not_left & m.first_in.notna(),
        "submitted coursework": not_left & m.first_in.notna() & m.submitted,
    }
    steps["did not withdraw"] = steps["submitted coursework"] & (m.final_result != "Withdrawn")
    steps["passed"] = steps["did not withdraw"] & m.final_result.isin(["Pass", "Distinction"])
    for k, v in steps.items():
        print(f"{k}: {int(v.sum()):,} ({v.sum() / n:.1%})")

    section("By course")
    print(m.groupby("code_module").agg(
        enrolments=("id_student", "size"),
        withdrawn=("final_result", lambda s: round((s == "Withdrawn").mean(), 3)),
        failed=("final_result", lambda s: round((s == "Fail").mean(), 3)),
        passed=("final_result", lambda s: round(s.isin(["Pass", "Distinction"]).mean(), 3)),
    ).to_string())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
