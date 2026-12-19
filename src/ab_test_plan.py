"""Sample sizes for an A/B test of the weekly contact list (decisions D7 and D8).

Usage: python src/ab_test_plan.py
Unit: a student the first time they appear on the list (marts.mart_contact_list, is_new_this_week).
Outcome: dropout (label_dropout), with no contact as the baseline. Half of the students would get the
contact and half would not. Sample sizes use a two-sided test at 5% significance and 80% power
(statsmodels NormalIndPower), for a cut in the dropout rate of 2, 3, 5 and 10 points.
A simulation checks the 5-point case with a fixed seed.
Writes reports/ab_test_sample_sizes.csv. No contacts are recorded in the data, so the baseline is
the dropout rate of listed students without any contact.
"""
import math

import numpy as np
import pandas as pd
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize

from db import ROOT, connect

QUERY = """
select r.start_year, r.start_month, count(*) as students, avg(c.label_dropout::int)::float as dropout_rate
from marts.mart_contact_list as c
inner join marts.dim_course_run as r using (run_id)
where c.is_new_this_week
group by 1, 2
order by 1, 2
"""
CUTS = (2, 3, 5, 10)  # percentage points
CHOSEN_CUT = 5
ALPHA, POWER = 0.05, 0.80
TRIALS = 10_000
SEED = 20260101


def per_group(baseline: float, cut: float, power: float = POWER) -> int:
    effect = proportion_effectsize(baseline, baseline - cut / 100)
    return math.ceil(NormalIndPower().solve_power(effect_size=effect, alpha=ALPHA, power=power, ratio=1))


def half_width(baseline: float, cut: float, n: int) -> float:
    """Expected half-width of the 95% confidence interval for the difference in rates, in points."""
    p2 = baseline - cut / 100
    return 1.96 * math.sqrt((baseline * (1 - baseline) + p2 * (1 - p2)) / n) * 100


def share_detected(rng: np.random.Generator, p_control: float, p_contact: float, n: int) -> float:
    """Share of simulated trials where a two-sided two-proportion z-test at 5% finds a difference."""
    a = rng.binomial(n, p_control, TRIALS)
    b = rng.binomial(n, p_contact, TRIALS)
    pooled = (a + b) / (2 * n)
    se = np.sqrt(pooled * (1 - pooled) * 2 / n)
    z = np.where(se > 0, (a - b) / n / se, 0.0)
    return float((np.abs(z) > 1.959964).mean())


def main() -> None:
    with connect() as conn:
        cur = conn.execute(QUERY)
        intakes = pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])
    students = int(intakes.students.sum())
    baseline = float((intakes.students * intakes.dropout_rate).sum() / students)
    print(f"Students first listed: {students:,}; baseline dropout rate {baseline:.1%}")
    print("Students per intake (start year, month):")
    print(intakes.assign(dropout_rate=(intakes.dropout_rate * 100).round(1)).to_string(index=False))
    in_2014 = intakes[intakes.start_year == 2014].set_index("start_month").students
    sizes = {"February": int(in_2014["February"]), "October": int(in_2014["October"]), "full year": int(in_2014.sum())}

    scenarios = [(f"cut {c} points", baseline, c, POWER) for c in CUTS]
    scenarios += [("cut 5 points, power 90%", baseline, CHOSEN_CUT, 0.90),
                  ("cut 5 points, baseline 5 points lower", baseline - 0.05, CHOSEN_CUT, POWER),
                  ("cut 5 points, baseline 5 points higher", baseline + 0.05, CHOSEN_CUT, POWER)]
    rows = []
    for name, base, cut, power in scenarios:
        n = per_group(base, cut, power)
        row = {"scenario": name, "baseline": round(base, 4), "cut_points": cut, "power": power, "per_group": n,
               "total": 2 * n, "ci_half_width_points": round(half_width(base, cut, n), 2)}
        row |= {f"{k}_intakes_needed": math.ceil(2 * n / v) for k, v in sizes.items()}
        rows.append(row)
    out = pd.DataFrame(rows)
    (ROOT / "reports").mkdir(exist_ok=True)
    out.to_csv(ROOT / "reports" / "ab_test_sample_sizes.csv", index=False)

    print(f"\nTwo-sided alpha {ALPHA}, equal groups. Intake sizes (2014): "
          + ", ".join(f"{k} {v:,}" for k, v in sizes.items()))
    print(out.rename(columns={"ci_half_width_points": "ci_halfwidth", "February_intakes_needed": "feb_intakes",
                              "October_intakes_needed": "oct_intakes", "full year_intakes_needed": "year_intakes"})
          .to_string(index=False))

    n = per_group(baseline, CHOSEN_CUT)
    rng = np.random.default_rng(SEED)
    hit = share_detected(rng, baseline, baseline - CHOSEN_CUT / 100, n)
    false_alarm = share_detected(rng, baseline, baseline, n)
    print(f"\nSimulation ({TRIALS:,} trials, {n:,} per group, seed {SEED}):")
    print(f"  true rates {baseline:.1%} and {baseline - CHOSEN_CUT / 100:.1%}: effect detected in {hit:.1%} of trials (target 80%)")
    print(f"  no true effect ({baseline:.1%} in both): wrongly detected in {false_alarm:.1%} of trials (target 5%)")


if __name__ == "__main__":
    main()
