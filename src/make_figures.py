"""Draw the figures from the marts tables into reports/figures.

Usage: python src/make_figures.py   (run src/group_effects.py and src/list_size_options.py first)
Figure 4 reads reports/group_effects.csv and figure 7 reads reports/list_size_options.csv.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch
from matplotlib.ticker import PercentFormatter

from db import ROOT, connect

OUT = ROOT / "reports" / "figures"
BLUE, ORANGE, GREY = "#257de0", "#f47230", "#b8b8b8"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 11, "text.color": INK, "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.left": False, "axes.axisbelow": True, "xtick.major.size": 0, "ytick.major.size": 0,
})


def fetch(query: str) -> pd.DataFrame:
    with connect() as conn:
        cur = conn.execute(query)
        return pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])


def save(fig, title: str, subtitle: str, name: str, top: float = 0.82) -> None:
    fig.subplots_adjust(top=top)
    fig.text(0.02, 0.965, title, fontsize=15, fontweight="bold", va="top")
    fig.text(0.02, 0.895, subtitle, fontsize=10.5, color=MUTED, va="top")
    fig.savefig(OUT / name, dpi=160, facecolor="white")
    plt.close(fig)


def funnel() -> None:
    d = fetch("select step_name, sum(students)::int as n from marts.mart_funnel group by step_number, step_name order by step_number")
    fig, ax = plt.subplots(figsize=(9, 4.2))
    fig.subplots_adjust(left=0.23, right=0.95, bottom=0.05)
    ax.barh(d.step_name, d.n, color=BLUE, height=0.55)
    for i, n in enumerate(d.n):
        lost = "" if i == 0 else f"   −{d.n[i - 1] - n:,}"
        ax.text(n + 350, i, f"{n:,} ({n / d.n[0]:.0%}){lost}", va="center")
    ax.set_xlim(0, d.n[0] * 1.2)
    ax.invert_yaxis()
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", labelcolor=INK)
    save(fig, "Two in three dropouts leave after handing in an assignment",
         "Students reaching each step, share of those who started, and number lost since the step before", "01_funnel.png")


def weekly_loss() -> None:
    # A course run has rows only for its own weeks, so each week's rate uses the runs still going.
    d = fetch("""select week_number, sum(withdrew)::float as w, sum(quit_silently)::float as q,
                 sum(remaining_at_week_end + withdrew + quit_silently)::float as at_risk
                 from marts.mart_weekly_retention group by 1 order by 1""")
    w, q = d.w / d.at_risk, d.q / d.at_risk
    last_week = int(d.week_number.max())
    fig, ax = plt.subplots(figsize=(9, 4.8))
    fig.subplots_adjust(left=0.07, right=0.97, bottom=0.13)
    ax.bar(d.week_number, w, color=BLUE, width=0.75, label="Withdrew", edgecolor="white", linewidth=0.8)
    ax.bar(d.week_number, q, bottom=w, color=ORANGE, width=0.75, label="Quit silently", edgecolor="white", linewidth=0.8)
    ax.annotate("723 students were withdrawn on one day\nin October 2014 courses: looks administrative", xy=(1.5, 0.038),
                xytext=(4.2, 0.036), va="center", color=MUTED, fontsize=10, arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.8})
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_yticks([0, 0.01, 0.02, 0.03, 0.04])
    ax.set_xlabel("Week of the course")
    # The shortest course ends in week 33; mark the weeks only the longer ones reach
    ax.plot([33.6, last_week + 0.4], [0.0095, 0.0095], color=MUTED, linewidth=0.8)
    ax.text(last_week + 0.4, 0.0105, "From week 34, only the longer\ncourses are still running", ha="right", va="bottom",
            color=MUTED, fontsize=10)
    ax.set_xlim(-0.6, last_week + 0.6)
    ax.legend(frameon=False, loc="upper right", ncols=2)
    save(fig, "After an early spike, students leave steadily until about week 25",
         "Share of remaining students lost each week. Courses run 33 to 38 weeks; "
         "no silent quit can fall in a course's last 8 weeks", "02_weekly_loss.png")


def retention_by_course() -> None:
    d = fetch("""select c.module, w.week_number, sum(w.remaining_at_week_end)::float / sum(w.started) as kept
                 from marts.mart_weekly_retention w join marts.dim_course_run c using (run_id)
                 where w.week_number <= 33 group by 1, 2 order by 1, 2""")
    p = d.pivot(index="week_number", columns="module", values="kept")
    end = p.iloc[-1].sort_values()
    colors = {end.index[-1]: BLUE, end.index[0]: ORANGE}
    fig, ax = plt.subplots(figsize=(9, 4.8))
    fig.subplots_adjust(left=0.08, right=0.83, bottom=0.13)
    for module in p:
        ax.plot(p.index, p[module], color=colors.get(module, GREY), linewidth=2, zorder=3 if module in colors else 2)
    # Nudge end labels apart so none overlap
    last = 0.0
    for module, value in end.items():
        last = max(value, last + 0.032)
        ax.text(33.5, last, f"{module}  {value:.0%}", va="center", color=INK if module in colors else MUTED,
                fontweight="bold" if module in colors else "normal")
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_ylim(0.4, 1.0)
    ax.set_xlim(0, 33)
    ax.set_xlabel("Week of the course")
    save(fig, f"Course {end.index[0]} loses almost half its students; course {end.index[-1]} loses a fifth",
         "Students remaining at the end of each week, by course. The axis starts at 40%; "
         "weeks stop at 33, when the shortest course ends", "03_retention_by_course.png")


def groups() -> None:
    d = pd.read_csv(ROOT / "reports" / "group_effects.csv", index_col="group")
    rows = [
        ("No formal qualifications  (vs A Level)", "highest_education: No Formal quals"),
        ("Below A Level  (vs A Level)", "highest_education: Lower Than A Level"),
        ("Most deprived fifth of areas  (vs least)", "deprivation: 0-20%"),
        ("Repeating the course  (vs first attempt)", "has_previous_attempt"),
        ("Disability declared  (vs not)", "has_disability"),
        ("Each extra 30 credits studied", "credits_per_30"),
        ("Men  (vs women)", "gender: M"),
        ("Aged 35–55  (vs under 35)", "age_band: 35-55"),
    ]
    fig, ax = plt.subplots(figsize=(9, 5))
    fig.subplots_adjust(left=0.36, right=0.95, bottom=0.12)
    for i, (_, key) in enumerate(rows):
        r = d.loc[key]
        ax.plot([r.low, r.high], [i, i], color=BLUE, linewidth=2)
        ax.plot(r.effect, i, "o", color=BLUE, markersize=9, markeredgecolor="white", markeredgewidth=1.5)
        ax.text(r.high + 0.6, i, f"{r.effect:+.0f}".replace("-", "−"), va="center")
    ax.axvline(0, color=MUTED, linewidth=1)
    ax.set_yticks(range(len(rows)), [label for label, _ in rows], color=INK)
    ax.invert_yaxis()
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_xlabel("Difference in dropout rate, percentage points (line = 95% confidence interval)")
    save(fig, "Earlier education and area deprivation show the biggest gaps",
         "Difference after allowing for course, region and the other factors. These are links, not proven causes", "04_groups.png", 0.83)


def early_signs() -> None:
    d = fetch("""
        select 1 as o, is_low_activity as flagged, count(*)::int as n, avg(is_dropout::int)::float as rate
        from marts.mart_early_signs where on_roster_week_2 group by 2
        union all
        select 2, missed_first_assignment, count(*)::int, avg(is_dropout::int)::float
        from marts.mart_early_signs where on_roster_assignment group by 2 order by 1, 2 desc""")
    names = ["Missed the first assignment", "Handed it in", "Active on fewer than 3 days in weeks 1–2", "Active on 3+ days"]
    d = pd.concat([d[d.o == 2], d[d.o == 1]]).reset_index(drop=True)
    y = [0, 1, 2.6, 3.6]
    fig, ax = plt.subplots(figsize=(9, 4.4))
    fig.subplots_adjust(left=0.36, right=0.95, bottom=0.04)
    ax.barh(y, d.rate, color=[ORANGE if f else GREY for f in d.flagged], height=0.7)
    for yi, r in zip(y, d.itertuples()):
        ax.text(r.rate + 0.01, yi, f"{r.rate:.0%} of {r.n:,}", va="center")
    ax.set_yticks(y, names, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    save(fig, "Missing the first assignment is the strongest early sign",
         "Dropout rate by warning sign, among students who had not withdrawn when the sign was checked", "05_early_signs.png")


def return_after_silence() -> None:
    # Same buckets as dbt/analyses/return_after_silence.sql; students never seen are left out
    d = fetch("""
        select case when days_since_last_seen < 7 then '0–6' when days_since_last_seen < 14 then '7–13'
                    when days_since_last_seen < 21 then '14–20' when days_since_last_seen < 28 then '21–27'
                    else '28+' end as silent_for,
               min(days_since_last_seen) as first_day, avg(label_seen_again::int)::float as seen_again
        from marts.mart_weekly_signals
        where check_week between 2 and 25 and not never_seen
        group by 1 order by 2""")
    fig, ax = plt.subplots(figsize=(9, 4.6))
    fig.subplots_adjust(left=0.07, right=0.97, bottom=0.15)
    colors = [BLUE] * (len(d) - 1) + [ORANGE]
    ax.bar(d.silent_for, d.seen_again, color=colors, width=0.62)
    for i, v in enumerate(d.seen_again):
        ax.text(i, v + 0.015, f"{v:.1%}", ha="center", fontweight="bold" if i == len(d) - 1 else "normal")
    ax.set_ylim(0, 1.1)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_xlabel("Days since the student was last seen")
    ax.tick_params(axis="x", labelcolor=INK)
    save(fig, "After four silent weeks, three in four students never come back",
         "Share of students seen again later, by how long they had been silent. Weeks 2 to 25; never-seen students left out",
         "06_return_after_silence.png")


def list_sizes() -> None:
    d = pd.read_csv(ROOT / "reports" / "list_size_options.csv").dropna(subset=["share_pct"])
    parts = [("Dropped out later, but could still be reached", "student_weeks_Leaves later, still active", BLUE),
             ("Dropped out, and was never seen again", "student_weeks_Already gone", ORANGE),
             ("Would have stayed anyway", "student_weeks_Stays", GREY)]
    left_edge, right_edge = 0.2, 0.7
    fig, ax = plt.subplots(figsize=(9, 5.8))
    fig.subplots_adjust(left=left_edge, right=right_edge, bottom=0.12)
    y = range(len(d))
    left = pd.Series(0.0, index=d.index)
    for label, col, color in parts:
        ax.barh(y, d[col], left=left, color=color, height=0.62, edgecolor="white", linewidth=1.2)
        for i in d.index:
            if d[col][i] >= 0.07:
                ax.text(left[i] + d[col][i] / 2, i, f"{d[col][i]:.0%}", ha="center", va="center",
                        color=INK if color == GREY else "white", fontweight="bold")
        left += d[col]
    for i in d.index:
        chosen = d.share_pct[i] == 5
        ax.text(1.05, i, f"{d.dropouts_first_listed_still_active[i]:.0%}", va="center", color=INK,
                fontsize=13 if chosen else 12, fontweight="bold" if chosen else "normal",
                transform=ax.get_yaxis_transform())
    ax.set_yticks(list(y), [f"{int(p)}% of students\n{n:.0f} names a week"
                            for p, n in zip(d.share_pct, d.students_on_list_per_run_week)])
    for tick, p in zip(ax.get_yticklabels(), d.share_pct):
        tick.set_color(INK)
        tick.set_fontweight("bold" if p == 5 else "normal")
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    # A heading over each of the three columns, so the chart can be read without the report
    heads = {"fontsize": 10.5, "fontweight": "bold", "color": INK, "va": "top"}
    fig.text(left_edge - 0.012, 0.825, "Size of the\nweekly list", ha="right", **heads)
    fig.text(left_edge, 0.825, "Out of every 100 names on the list", **heads)
    fig.text(right_edge + 0.025, 0.825, "Future dropouts\nlisted in time", **heads)
    fig.legend(handles=[Patch(color=c, label=label) for label, _, c in parts], loc="upper left",
               bbox_to_anchor=(left_edge - 0.008, 0.795), ncols=1, frameon=False, handlelength=1.2, labelspacing=0.35,
               handletextpad=0.6, fontsize=10)
    fig.text(0.02, 0.025, "Future dropouts listed in time = of all students who later drop out, the share first put on the list "
             "while still active.\nAn average course run has about 1,160 students.", fontsize=9, color=MUTED,
             linespacing=1.4)
    save(fig, "A bigger list finds more students who will leave, but includes more who would stay",
         "Five possible sizes for the weekly contact list. The chosen size is in bold. All course runs, weeks 2 to 25",
         "07_list_sizes.png", 0.645)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for draw in (funnel, weekly_loss, retention_by_course, groups, early_signs, return_after_silence, list_sizes):
        draw()
    print("Figures written to", OUT)
