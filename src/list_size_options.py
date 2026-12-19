"""Show what different contact list sizes give.

Usage: python src/list_size_options.py
Applies the list rule from decisions D5 and D6 to marts.mart_weekly_signals (not to the list model),
for lists of 2%, 5%, 10%, 15% and 20% of the roster of each course run and week, check weeks 2 to 25.
Rule: only students seen in the last 14 days; missed the latest assignment first, then fewest active
days in 14, then longest time since last seen; ties go to the lower enrolment_id.
The rule has no fitted parts, so it is applied to all course runs and needs no 2013/2014 split.
Writes reports/list_size_options.csv. These are associations in past data: no contacts are recorded,
so the data cannot show whether contacting a student helps.
"""
import numpy as np
import pandas as pd

from db import ROOT, connect

QUERY = """
select s.enrolment_id, s.run_id, s.check_week, s.never_seen, s.days_since_last_seen, s.active_days_last_14,
       s.missed_latest_assignment, s.label_dropout, s.label_seen_again, s.label_weeks_to_exit, r.start_year
from marts.mart_weekly_signals as s
inner join marts.dim_course_run as r using (run_id)
where s.check_week between 2 and 25
"""
SHARES = (2, 5, 10, 15, 20)  # percent of the roster
SEEN_WITHIN_DAYS = 14
OUTCOMES = ("Stays", "Leaves later, still active", "Already gone")


def fetch(query: str) -> pd.DataFrame:
    with connect() as conn:
        cur = conn.execute(query)
        return pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["eligible"] = ~df.never_seen & (df.days_since_last_seen.fillna(9999) < SEEN_WITHIN_DAYS)
    df["outcome"] = np.select([~df.label_dropout, df.label_seen_again], OUTCOMES[:2], OUTCOMES[2])
    # Higher score = contacted first
    df["score"] = (df.missed_latest_assignment.astype(int) * 10000 + (14 - df.active_days_last_14) * 100
                   + df.days_since_last_seen.fillna(0))
    return df


def make_list(df: pd.DataFrame, pct: int | None) -> pd.DataFrame:
    """Rows on the list: the top pct% of each run and week's roster, from eligible students only.
    With pct None, every eligible student-week."""
    elig = df[df.eligible].sort_values(["run_id", "check_week", "score", "enrolment_id"], ascending=[True, True, False, True])
    if pct is None:
        return elig
    size = df.groupby(["run_id", "check_week"]).size().rename("roster")
    elig = elig.join(size, on=["run_id", "check_week"])
    return elig[elig.groupby(["run_id", "check_week"]).cumcount() < -(-pct * elig.roster // 100)]


def summarise(df: pd.DataFrame, listed: pd.DataFrame, label: str) -> dict:
    run_weeks = len(df.groupby(["run_id", "check_week"]))
    first = listed.sort_values("check_week").groupby("enrolment_id").first()  # the week each student was first listed
    week2 = df[df.check_week == 2]
    week2_drop = week2[week2.label_dropout]
    first_active = first[first.outcome == OUTCOMES[1]]
    row = {
        "list": label,
        "students_on_list_per_run_week": len(listed) / run_weeks,
        "new_names_per_run_week": len(first) / run_weeks,
        "distinct_students_listed": len(first),
        "share_of_week2_roster": len(first) / len(week2),
        "listed_who_drop_out": first.label_dropout.mean(),
        "listed_who_drop_out_still_active_at_first_listing": (first.outcome == OUTCOMES[1]).mean(),
        "dropouts_ever_listed": week2_drop.enrolment_id.isin(first.index).mean(),
        "dropouts_first_listed_still_active": week2_drop.enrolment_id.isin(first_active.index).mean(),
        "median_weeks_first_listing_to_exit": first_active.label_weeks_to_exit.median(),
    }
    for o in OUTCOMES:
        row[f"student_weeks_{o}"] = (listed.outcome == o).mean()
    return row


def main() -> None:
    df = prepare(fetch(QUERY))
    print(f"{len(df):,} student-weeks, {df.enrolment_id.nunique():,} students, {df.run_id.nunique()} course runs, "
          f"check weeks 2 to 25; {df.eligible.mean():.1%} of student-weeks are eligible (seen in the last 14 days)")
    rows = []
    for pct in SHARES:
        listed = make_list(df, pct)
        rows.append({"share_pct": pct, **summarise(df, listed, f"{pct}%")})
        if pct == 10:
            l14 = listed[listed.start_year == 2014]
            shares = [(l14.outcome == o).mean() for o in OUTCOMES]
            print(f"Cross-check, 10% list, 2014 runs: {len(l14):,} rows, dropout {l14.label_dropout.mean():.1%}, "
                  f"leaves later still active {shares[1]:.1%}, already gone {shares[2]:.1%}")
            assert len(l14) == 34970 and round(l14.label_dropout.mean() * 100, 1) == 42.6
            assert round(shares[1] * 100, 1) == 31.1 and round(shares[2] * 100, 1) == 11.4
    rows.append({"share_pct": None, **summarise(df, make_list(df, None), "all eligible")})
    out = pd.DataFrame(rows)
    (ROOT / "reports").mkdir(exist_ok=True)
    out.round(4).to_csv(ROOT / "reports" / "list_size_options.csv", index=False)

    pct_cols = [c for c in out.columns if c.startswith(("share_of", "listed_", "dropouts_", "student_weeks_"))]
    show = out.drop(columns="share_pct").set_index("list")
    show[pct_cols] = (show[pct_cols] * 100).round(1)
    show = show.round(1).rename(columns={
        "students_on_list_per_run_week": "on_list/run-wk", "new_names_per_run_week": "new/run-wk",
        "distinct_students_listed": "students", "share_of_week2_roster": "%week2",
        "listed_who_drop_out": "%drop", "listed_who_drop_out_still_active_at_first_listing": "%drop_active",
        "dropouts_ever_listed": "cov_any", "dropouts_first_listed_still_active": "cov_active",
        "median_weeks_first_listing_to_exit": "lead_wk", "student_weeks_Stays": "sw_stays",
        "student_weeks_Leaves later, still active": "sw_later", "student_weeks_Already gone": "sw_gone"})
    print("\nOf distinct listed students: %drop = drop out; %drop_active = drop out and still active when first listed."
          "\ncov_any / cov_active = share of week 2 roster dropouts ever listed / first listed while still active."
          "\nsw_* = outcome shares of listed student-weeks (%); lead_wk = median weeks from first listing to exit.")
    print(show.T.to_string())


if __name__ == "__main__":
    main()
