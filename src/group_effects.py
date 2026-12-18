"""Which student groups drop out more, after allowing for their other differences?

Usage: python src/group_effects.py
Fits a logistic regression on students who started, controlling for course run and
region, and reports average marginal effects in percentage points. Students can
enrol more than once, so standard errors are clustered by student.
Writes reports/group_effects.csv. These are associations, not causes.
"""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from db import ROOT, connect

QUERY = """
select student_id, run_id, region, gender, age_band, highest_education, deprivation_band,
       has_disability::int as has_disability, (previous_attempts > 0)::int as has_previous_attempt,
       studied_credits / 30.0 as credits_per_30, is_dropout::int as is_dropout
from marts.fct_enrolment
where is_started
"""
# Ten deprivation bands become five. A low band means a more deprived area.
BANDS = {"0-10%": "0-20%", "10-20%": "0-20%", "20-30%": "20-40%", "30-40%": "20-40%", "40-50%": "40-60%",
         "50-60%": "40-60%", "60-70%": "60-80%", "70-80%": "60-80%", "80-90%": "80-100%", "90-100%": "80-100%"}
FORMULA = (
    "is_dropout ~ C(highest_education, Treatment('A Level or Equivalent'))"
    " + C(deprivation, Treatment('80-100%')) + C(age_band, Treatment('0-35')) + C(gender, Treatment('F'))"
    " + has_disability + has_previous_attempt + credits_per_30 + C(run_id) + C(region)"
)


def fetch(query: str) -> pd.DataFrame:
    with connect() as conn:
        cur = conn.execute(query)
        return pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])


def main() -> None:
    df = fetch(QUERY)
    df["credits_per_30"] = df.credits_per_30.astype(float)
    df["deprivation"] = df.deprivation_band.map(BANDS).fillna("Unknown")
    fit = smf.logit(FORMULA, df).fit(disp=0, maxiter=200, cov_type="cluster", cov_kwds={"groups": df.student_id})
    assert fit.mle_retvals["converged"], "The model did not converge"

    margins = fit.get_margeff(at="overall", dummy=True).summary_frame()
    margins.columns = ["effect", "se", "z", "p", "low", "high"]
    out = margins[~margins.index.str.contains(r"run_id|region")].copy()
    out[["effect", "se", "low", "high"]] *= 100
    out.index = out.index.str.replace(r"C\((\w+), Treatment\(.*?\)\)\[T\.(.*)\]", r"\1: \2", regex=True)
    out = out.rename_axis("group").round({"effect": 1, "se": 2, "z": 2, "low": 1, "high": 1})
    (ROOT / "reports").mkdir(exist_ok=True)
    out.drop(columns=["z"]).to_csv(ROOT / "reports" / "group_effects.csv")
    print(f"n = {int(fit.nobs):,} | dropout {df.is_dropout.mean():.1%} | pseudo R2 {fit.prsquared:.3f}")
    print(out.to_string(float_format=lambda v: f"{v:.3g}" if np.isfinite(v) else str(v)))

    print("\nRaw dropout rates (no adjustment)")
    for col in ("highest_education", "deprivation", "age_band", "gender", "has_disability", "has_previous_attempt"):
        g = df.groupby(col).is_dropout.agg(["size", "mean"])
        print({k: (int(r["size"]), round(r["mean"] * 100, 1)) for k, r in g.iterrows()})


if __name__ == "__main__":
    main()
