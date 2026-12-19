"""Compare ways of building a weekly contact list of students at risk of dropping out.

Usage: python src/compare_list_options.py
Each week, a support team can contact only a few students. Three ways to pick them are tested:
  R  Simple rule, no model.
  A  Behaviour only: logistic regression on what the student did before the check day.
  B  Behaviour plus personal details: A plus education, deprivation, age, gender and so on.
Every student-week ends in one of three outcomes: "stays", "leaves later, still active" (a dropout seen
again on or after the check day) or "already gone" (a dropout with no sign of life since).
Two targets are tested, each with its own rule R and its own refitted A and B:
  any     predict any dropout. Rule R: missed the latest assignment first, then longest time since last seen.
  recent  first keep only students seen in the last 14 days (days_since_last_seen <= 13), who are
          visibly still around, then rank them by dropout risk. A and B are fitted on those rows only.
          Rule R: missed the latest assignment first, then fewest active days in 14, then longest
          time since last seen. Lists hold ceil(pct x full roster) students, filled from those rows only.
The models are fitted on course runs that started in 2013 and tested on runs that started in 2014,
as in real use. Check weeks 2 to 25 (marts.mart_weekly_signals).
Writes reports/list_options_accuracy.csv, reports/list_options_groups.csv and
reports/list_options_odds_ratios.csv. These are associations in past data, not causes.
"""
import re

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import rankdata

from db import ROOT, connect

QUERY = """
select s.enrolment_id, s.run_id, s.check_week, s.never_seen, s.days_since_last_seen,
       s.active_days_last_14, s.assignments_checked, s.assignments_missed, s.missed_latest_assignment,
       s.active_days_before, s.check_day, s.label_dropout, s.label_seen_again, s.label_weeks_to_exit,
       f.highest_education, f.deprivation_band, f.age_band, f.gender, f.has_disability,
       f.previous_attempts, f.studied_credits, r.module, r.start_year
from marts.mart_weekly_signals as s
inner join marts.fct_enrolment as f using (enrolment_id)
inner join marts.dim_course_run as r on r.run_id = s.run_id
where s.check_week between 2 and 25
"""
# Ten deprivation bands become five. A low band means a more deprived area.
BANDS = {"0-10%": "0-20%", "10-20%": "0-20%", "20-30%": "20-40%", "30-40%": "20-40%", "40-50%": "40-60%",
         "50-60%": "40-60%", "60-70%": "60-80%", "70-80%": "60-80%", "80-90%": "80-100%", "90-100%": "80-100%"}
BEHAVIOUR_RECENT = ("days_since_last_seen + active_days_last_14 + active_rate + share_missed + missed_latest"
                    " + check_week + C(module)")
BEHAVIOUR = ("never_seen + days_28 + active_days_last_14 + share_missed + missed_latest + check_week"
             " + C(module)")
DETAILS = (" + C(highest_education, Treatment('A Level or Equivalent'))"
           " + C(deprivation, Treatment('80-100%')) + C(age_band, Treatment('0-35'))"
           " + C(gender, Treatment('F')) + has_disability + has_previous_attempt + credits_per_30")
CATEGORIES = ("module", "highest_education", "deprivation", "age_band", "gender")
OPTIONS = {"R": "Simple rule", "A": "Behaviour only", "B": "Behaviour + personal details"}
TARGETS = {"any": "any dropout", "recent": "dropout among students seen in the last 14 days"}
CAPACITIES = (5, 10)
WEEKS = (3, 6, 10, 15, 20)
# Student groups for the share check: name -> test on the 2014 table
GROUPS = {
    "Lower than A Level or no formal quals": lambda d: d.highest_education.isin(["Lower Than A Level", "No Formal quals"]),
    "Most deprived fifth": lambda d: d.deprivation.eq("0-20%"),
    "Has a disability": lambda d: d.has_disability.eq(1),
    "Male": lambda d: d.gender.eq("M"),
    "Previous attempt": lambda d: d.previous_attempts.gt(0),
}


def fetch(query: str) -> pd.DataFrame:
    with connect() as conn:
        cur = conn.execute(query)
        return pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in ("never_seen", "missed_latest_assignment", "has_disability", "label_dropout", "label_seen_again"):
        df[col] = df[col].astype(int)
    df["days_28"] = df.days_since_last_seen.astype(float).clip(upper=28).fillna(28)
    df["share_missed"] = (df.assignments_missed / df.assignments_checked.where(df.assignments_checked > 0)).fillna(0.0)
    df["missed_latest"] = df.missed_latest_assignment
    df["has_previous_attempt"] = (df.previous_attempts > 0).astype(int)
    df["credits_per_30"] = df.studied_credits.astype(float) / 30.0
    df["deprivation"] = df.deprivation_band.map(BANDS).fillna("Unknown")
    # The three outcomes, and the two targets
    df["outcome"] = np.select([df.label_dropout.eq(0), df.label_seen_again.eq(1)], ["stays", "later"], "gone")
    df["y_any"] = df.label_dropout
    df["y_recent"] = df.label_dropout
    df["active_rate"] = df.active_days_before / df.check_day
    # Seen in the last 14 days, known from past data only
    df["eligible"] = df.never_seen.eq(0) & df.days_since_last_seen.le(13)
    return df


def rule_any(df: pd.DataFrame) -> np.ndarray:
    """Missed the latest assignment first, then days since last seen (never seen = largest)."""
    days = np.where(df.never_seen == 1, 99999, df.days_since_last_seen.fillna(99999))
    return df.missed_latest.to_numpy() * 100000 + days


def rule_recent(df: pd.DataFrame) -> np.ndarray:
    """Missed the latest assignment first, then fewest active days in 14, then longest time since last seen."""
    return (df.missed_latest.to_numpy() * 10000 + (14 - df.active_days_last_14.to_numpy()) * 100
            + df.days_since_last_seen.fillna(0).to_numpy())


def model_scores(fit, train: pd.DataFrame, test: pd.DataFrame, label: str) -> np.ndarray:
    """Predicted risk (log-odds) on the test rows. A category level missing from training gets the
    average effect of the levels seen in training, weighted by their share of training rows."""
    test = test.copy()
    adjust = np.zeros(len(test))
    for col in CATEGORIES:
        if f"C({col}" not in fit.model.formula:
            continue
        unseen = ~test[col].isin(train[col].unique())
        if not unseen.any():
            continue
        coefs = {}
        for key, value in fit.params.items():
            m = re.match(rf"C\({col}(?:, Treatment\(.*?\))?\)\[T\.(.*)\]", key)
            if m:
                coefs[m.group(1)] = value  # the reference level has no entry, so its effect is 0
        shares = train[col].value_counts(normalize=True)
        mean_effect = sum(coefs.get(lvl, 0.0) * share for lvl, share in shares.items())
        # Score the rows as the most common training level, then swap that level's effect for the average
        mode = train[col].mode().iat[0]
        levels = sorted(test.loc[unseen, col].unique())
        adjust[unseen.to_numpy()] = mean_effect - coefs.get(mode, 0.0)
        test.loc[unseen, col] = mode
        print(f"  {label}: {col} levels {levels} are not in the 2013 runs ({int(unseen.sum()):,} test rows) "
              f"and get the average 2013 effect ({mean_effect:+.3f} log-odds)")
    return fit.predict(test, which="linear").to_numpy() + adjust


def auc(score: np.ndarray, label: np.ndarray) -> float:
    ranks = rankdata(score)  # ties get the average rank
    n_pos = label.sum()
    n_neg = len(label) - n_pos
    return float((ranks[label == 1].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def pick_list(df: pd.DataFrame, score: str, pct: int, only_eligible: bool) -> tuple[pd.Series, int]:
    """True for the top ceil(pct% of the full roster) students in each run and week. Ties go to the lower
    enrolment_id. With only_eligible, the slots are filled from eligible rows only; the second value counts
    run-weeks with fewer eligible rows than slots."""
    key = df[["run_id", "check_week", "enrolment_id", "eligible"]].assign(score=df[score])
    if only_eligible:
        key["score"] = key.score.where(key.eligible, -np.inf)
    key = key.sort_values(["run_id", "check_week", "score", "enrolment_id"], ascending=[True, True, False, True])
    grp = key.groupby(["run_id", "check_week"])
    slots = -(-pct * grp.enrolment_id.transform("size") // 100)
    chosen = (grp.cumcount() < slots) & (key.eligible if only_eligible else True)
    short = 0
    if only_eligible:
        by = [key.run_id, key.check_week]
        short = int((key.eligible.groupby(by).sum() < slots.groupby(by).first()).sum())
    return chosen.reindex(df.index), short


def accuracy_rows(test: pd.DataFrame, target: str) -> list[dict]:
    rows = []
    later = test.outcome.eq("later").to_numpy()
    hit = test[f"y_{target}"].eq(1).to_numpy()
    for week in ("all", *WEEKS):
        m = np.ones(len(test), bool) if week == "all" else test.check_week.eq(week).to_numpy()
        share = {o: float((test.outcome.eq(o).to_numpy() & m).sum() / m.sum()) for o in ("later", "gone", "stays")}
        rows.append({"target": target, "option": "random", "option_name": "Random pick (whole roster)",
                     "capacity_pct": None, "week": week, "roster": int(m.sum()), "on_list": None,
                     "share_later_active": share["later"], "share_gone": share["gone"], "share_stays": share["stays"]})
    for opt, name in OPTIONS.items():
        for pct in CAPACITIES:
            listed = test[f"list_{target}_{opt}_{pct}"].to_numpy()
            for week in ("all", *WEEKS):
                m = np.ones(len(test), bool) if week == "all" else test.check_week.eq(week).to_numpy()
                sel = listed & m
                n = int(sel.sum())
                lead = test.label_weeks_to_exit[sel & later]
                rows.append({
                    "target": target, "option": opt, "option_name": name, "capacity_pct": pct, "week": week,
                    "roster": int(m.sum()), "on_list": n,
                    "share_later_active": (sel & later).sum() / n,
                    "share_gone": (sel & test.outcome.eq("gone").to_numpy()).sum() / n,
                    "share_dropout": (sel & test.label_dropout.eq(1).to_numpy()).sum() / n,
                    "share_stays": (sel & test.outcome.eq("stays").to_numpy()).sum() / n,
                    "recall_later_active": (sel & later).sum() / (m & later).sum(),
                    "precision_target": (sel & hit).sum() / n, "recall_target": (sel & hit).sum() / (m & hit).sum(),
                    "median_weeks_to_exit": float(lead.median()) if len(lead) else np.nan})
    return rows


def group_rows(test: pd.DataFrame, target: str) -> list[dict]:
    rows = []
    elig = test.eligible if target == "recent" else pd.Series(True, index=test.index)
    hit = (test[f"y_{target}"] == 1) & elig
    for name, rule in GROUPS.items():
        g = rule(test)
        row = {"target": target, "group": name, "share_of_roster": g.mean(),
               "share_of_eligible_rows": (g & elig).sum() / elig.sum() if target == "recent" else None,
               "share_of_target_group": (g & hit).sum() / hit.sum()}
        for opt in OPTIONS:
            listed = test[f"list_{target}_{opt}_10"]
            row[f"share_of_list_{opt}"] = (g & listed).sum() / listed.sum()
        rows.append(row)
    return rows


def odds_table(fit) -> pd.DataFrame:
    ci = np.exp(fit.conf_int())
    out = pd.DataFrame({"odds_ratio": np.exp(fit.params), "low": ci[0], "high": ci[1]})
    out.index = out.index.str.replace(r"C\((\w+), Treatment\(.*?\)\)\[T\.(.*)\]", r"\1: \2", regex=True)
    out.index = out.index.str.replace(r"C\((\w+)\)\[T\.(.*)\]", r"\1: \2", regex=True)
    return out


def main() -> None:
    df = prepare(fetch(QUERY))
    train, test = df[df.start_year == 2013].copy(), df[df.start_year == 2014].copy()
    for name, d in (("2013 (fit)", train), ("2014 (test)", test)):
        print(f"{name}: {len(d):,} student-weeks, {d.enrolment_id.nunique():,} students, {d.run_id.nunique()} runs")
    elig = test.eligible
    mix = lambda d: ", ".join(f"{o} {d.outcome.eq(o).mean():.1%}" for o in ("stays", "later", "gone"))
    print(f"2014 outcomes, whole roster (random pick): {mix(test)}")
    print(f"2014 outcomes, eligible rows only (seen in last 14 days): {mix(test[elig])}")
    print(f"Eligible: {elig.mean():.1%} of the 2014 roster; {(elig & test.outcome.eq('later')).sum() / test.outcome.eq('later').sum():.1%} "
          "of all 'leaves later, still active' student-weeks (ceiling for recall_later under 'recent')")

    acc, groups, odds, aucs, short = [], [], {}, {}, {}
    for target, label in TARGETS.items():
        print(f"\nTarget '{target}' ({label})")
        recent = target == "recent"
        fit_rows = train[train.eligible] if recent else train
        test_rows = test[test.eligible] if recent else test
        test[f"score_{target}_R"] = rule_recent(test) if recent else rule_any(test)
        for opt, formula in (("A", BEHAVIOUR_RECENT if recent else BEHAVIOUR), ("B", None)):
            if formula is None:
                formula = (BEHAVIOUR_RECENT if recent else BEHAVIOUR) + DETAILS
            fit = smf.logit(f"y_{target} ~ {formula}", fit_rows).fit(disp=0, maxiter=200)
            assert fit.mle_retvals["converged"], f"Option {opt} for target {target} did not converge"
            odds[(target, opt)] = odds_table(fit)
            print(f"  Option {opt} fitted on {len(fit_rows):,} rows: pseudo R2 {fit.prsquared:.3f}")
            test[f"score_{target}_{opt}"] = pd.Series(model_scores(fit, fit_rows, test_rows, f"option {opt}"),
                                                     index=test_rows.index)
        for opt in OPTIONS:
            sc = test.loc[test_rows.index, f"score_{target}_{opt}"].to_numpy()
            aucs[(target, opt)] = auc(sc, test_rows[f"y_{target}"].to_numpy())
            for pct in CAPACITIES:
                test[f"list_{target}_{opt}_{pct}"], short[(target, opt, pct)] = pick_list(
                    test, f"score_{target}_{opt}", pct, recent)
        acc += accuracy_rows(test, target)
        groups += group_rows(test, target)

    acc, groups = pd.DataFrame(acc), pd.DataFrame(groups)
    (ROOT / "reports").mkdir(exist_ok=True)
    acc.round(4).to_csv(ROOT / "reports" / "list_options_accuracy.csv", index=False)
    groups.round(4).to_csv(ROOT / "reports" / "list_options_groups.csv", index=False)
    pd.concat(odds, names=["target", "option", "term"]).round(3).to_csv(ROOT / "reports" / "list_options_odds_ratios.csv")

    print("\nAUC on 2014 rows, against dropout (target 'any': all rows; 'recent': eligible rows only). 0.5 = chance")
    for (target, opt), value in aucs.items():
        print(f"  {target:<7}{opt} {OPTIONS[opt]:<30} {value:.3f}")
    print("Run-weeks with fewer eligible students than list slots (target 'recent'): "
          + ", ".join(f"{o} {p}%: {n}" for (t, o, p), n in short.items() if t == "recent"))
    pct_cols = ["share_stays", "share_later_active", "share_gone", "share_dropout", "recall_later_active"]
    for pct in CAPACITIES:
        for target in TARGETS:
            d = acc[(acc.target == target) & (acc.capacity_pct == pct)].copy()
            d[pct_cols] = (d[pct_cols] * 100).round(1)
            d["on_list"] = d.on_list.astype(int)
            d = d.rename(columns={"share_stays": "stays%", "share_later_active": "later%", "share_gone": "gone%",
                                  "share_dropout": "dropout%", "recall_later_active": "recall_later%",
                                  "median_weeks_to_exit": "lead_wk"})
            print(f"\nCapacity {pct}%, target '{target}': shares of the list (%), recall of 'leaves later, still active' "
                  "on the full roster (%), median weeks until they leave")
            print(d[["option", "week", "on_list", "stays%", "later%", "gone%", "dropout%", "recall_later%",
                     "lead_wk"]].to_string(index=False))
    for target in TARGETS:
        g = groups[groups.target == target].drop(columns="target").set_index("group").dropna(axis=1, how="all")
        print(f"\nGroup shares at capacity 10%, weeks 2 to 25, target '{target}' (% of student-weeks; target group = "
              + ("dropouts" if target == "any" else "eligible dropouts") + ")")
        print((g * 100).round(1).to_string())
    for (target, opt), table in odds.items():
        print(f"\nOdds ratios, target '{target}', option {opt} (fitted on 2013; above 1 means higher odds)")
        print(table.round(3).to_string())


if __name__ == "__main__":
    main()
