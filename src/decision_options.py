"""Measure the options behind the Phase 1 definitions.

Usage: python src/decision_options.py data/raw/oulad
"""
import sys
from pathlib import Path

import pandas as pd

RUN = ["code_module", "code_presentation"]
ENROL = RUN + ["id_student"]


def main(folder: Path) -> None:
    def read(name):
        return pd.read_csv(folder / f"{name}.csv", na_values=["?", ""])

    m = read("studentInfo").merge(read("studentRegistration"), on=ENROL).merge(read("courses"), on=RUN)
    vle = read("studentVle")
    sa = read("studentAssessment").merge(read("assessments"), on="id_assessment")

    day = vle[vle.date >= 0].groupby(ENROL + ["date"], as_index=False).sum_click.sum()
    m = m.merge(day.groupby(ENROL).date.max().rename("last_day").reset_index(), on=ENROL, how="left")
    for label, upto in (("w1", 7), ("w2", 14), ("w4", 28)):
        d = day[day.date < upto].groupby(ENROL).date.nunique().rename(f"days_{label}").reset_index()
        m = m.merge(d, on=ENROL, how="left").fillna({f"days_{label}": 0})
    sub = sa[(sa.is_banked == 0) & (sa.assessment_type != "Exam")].groupby(ENROL).date_submitted.max()
    m = m.merge(sub.rename("last_sub").reset_index(), on=ENROL, how="left")

    print("== D1 starting population")
    early = m.date_unregistration <= 0
    print("all enrolments", len(m), "| left on/before day 0", int(early.sum()), "| started", int((~early).sum()))
    s = m[~early].copy()
    passed = s.final_result.isin(["Pass", "Distinction"])
    print("pass rate, all enrolments:", round(passed.sum() / len(m), 4), "| started:", round(passed.mean(), 4))
    print(s.final_result.value_counts().to_dict())

    print("\n== D2 silent dropouts among started enrolments that did not withdraw")
    s["last_seen"] = s[["last_day", "last_sub"]].max(axis=1)
    s["silent"] = s.module_presentation_length - s.last_seen
    formal = s.final_result == "Withdrawn"
    print("formal withdrawals:", int(formal.sum()), f"({formal.mean():.1%})")
    for d in (28, 42, 56, 70):
        quiet = s.last_seen.isna() | (s.silent >= d)
        fail = (s.final_result == "Fail") & quiet
        wrong = passed & quiet
        print(f"{d}+ days: Fail {int(fail.sum())} of {int((s.final_result == 'Fail').sum())}"
              f" ({fail.sum() / (s.final_result == 'Fail').sum():.1%}) | passers wrongly flagged {int(wrong.sum())}"
              f" ({wrong.sum() / passed.sum():.1%}) | total dropout {(formal | fail).mean():.1%}")

    print("\n== D3 what counts as active")
    for label, cond in {
        "1+ day in week 1": s.days_w1 >= 1, "2+ days in week 1": s.days_w1 >= 2, "3+ days in week 1": s.days_w1 >= 3,
        "1+ day in first 2 weeks": s.days_w2 >= 1, "3+ days in first 2 weeks": s.days_w2 >= 3,
        "4+ days in first 4 weeks": s.days_w4 >= 4,
    }.items():
        print(f"{label}: {cond.mean():.1%} active | pass rate active {passed[cond].mean():.1%} vs not {passed[~cond].mean():.1%}")

    print("\n== Timing of formal withdrawals after day 0")
    wd = s[formal & s.date_unregistration.notna()]
    print((wd.date_unregistration // 28).value_counts().sort_index().to_dict(), "(4-week blocks)")
    gap = wd.date_unregistration - wd.last_day
    print("last in-course click to withdrawal, median days:", gap.median(), "| within 7 days:", round((gap[gap.notna()] <= 7).mean(), 3), "| n", int(gap.notna().sum()))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
