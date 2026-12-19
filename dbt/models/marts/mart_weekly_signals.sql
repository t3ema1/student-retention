{{ config(indexes=[{'columns': ['enrolment_id', 'check_week'], 'unique': true}]) }}

-- One row per started enrolment and check week: what a support team could have known at the
-- start of that week, plus what happened afterwards. Signals use only days before check_day.
-- Columns starting with label_ use the future and must never be used as inputs.
-- Clicks are bucketed by week first, so the 10.6M click rows are read once, not once per week.
with spine as (
    select
        e.enrolment_id,
        e.run_id,
        s.check_week,
        s.check_week * 7 as check_day,
        e.unregistration_day
    from {{ ref('stg_enrolments') }} as e
    inner join {{ ref('fct_enrolment') }} as f using (enrolment_id)
    inner join {{ ref('dim_course_run') }} as r on r.run_id = e.run_id
    cross join lateral generate_series(1, (r.length_days - 1) / 7) as s (check_week)
    where f.is_started
),

-- Per enrolment and week: days with clicks, and the latest day with a click or a submission.
-- Banked scores are not new work (decision S3). Submissions before day 0 go in week 0.
click_weeks as (
    select enrolment_id, activity_day / 7 as week_number, count(*) as active_days, max(activity_day) as last_day
    from {{ ref('int_daily_activity') }}
    where activity_day >= 0
    group by enrolment_id, activity_day / 7
),

submission_weeks as (
    select enrolment_id, greatest(0, floor(submitted_day / 7.0)::integer) as week_number, max(submitted_day) as last_day
    from {{ ref('stg_submissions') }}
    where not is_banked and assessment_type <> 'Exam'
    group by enrolment_id, greatest(0, floor(submitted_day / 7.0)::integer)
),

weekly as (
    select
        enrolment_id,
        week_number,
        coalesce(c.active_days, 0) as active_days,
        greatest(c.last_day, s.last_day) as last_day
    from click_weeks as c
    full join submission_weeks as s using (enrolment_id, week_number)
),

-- Row for check week w carries the bucket of week w - 1, the last full week before check_day.
-- Running totals over the rows therefore cover days 0 to check_day - 1 and nothing later.
activity as (
    select
        sp.enrolment_id,
        sp.run_id,
        sp.check_week,
        sp.check_day,
        sp.unregistration_day,
        coalesce(w.active_days, 0) as active_days_week,
        coalesce(lag(w.active_days) over (partition by sp.enrolment_id order by sp.check_week), 0) as active_days_previous_week,
        sum(coalesce(w.active_days, 0)) over (partition by sp.enrolment_id order by sp.check_week) as active_days_before,
        max(w.last_day) over (partition by sp.enrolment_id order by sp.check_week) as last_seen_before
    from spine as sp
    left join weekly as w on w.enrolment_id = sp.enrolment_id and w.week_number = sp.check_week - 1
),

-- Assignments (not exams) with a deadline, and the first day each student had handed one in.
-- A banked score counts as handed in from the start.
assignments as (
    select assessment_id, run_id, due_day, due_day + {{ var('deadline_grace_days') }} as missed_day
    from {{ ref('stg_assessments') }}
    where assessment_type <> 'Exam' and due_day is not null
),

handed_in as (
    select
        enrolment_id,
        assessment_id,
        min(case when is_banked then -1000000 else submitted_day end) as handed_in_day
    from {{ ref('stg_submissions') }}
    where assessment_type <> 'Exam'
    group by enrolment_id, assessment_id
),

-- Per run and check week: how many assignments were due, and the latest deadline among them.
run_weeks as (
    select
        sp.run_id,
        sp.check_week,
        count(*) as assignments_checked,
        max(a.due_day) as latest_due_day
    from (select distinct run_id, check_week, check_day from spine) as sp
    inner join assignments as a on a.run_id = sp.run_id and a.missed_day < sp.check_day
    group by sp.run_id, sp.check_week
),

missed as (
    select
        sp.enrolment_id,
        sp.check_week,
        count(*) filter (where h.handed_in_day is null or h.handed_in_day >= sp.check_day) as assignments_missed,
        coalesce(bool_or(a.due_day = rw.latest_due_day and (h.handed_in_day is null or h.handed_in_day >= sp.check_day)), false)
            as missed_latest_assignment
    from spine as sp
    inner join run_weeks as rw on rw.run_id = sp.run_id and rw.check_week = sp.check_week
    inner join assignments as a on a.run_id = sp.run_id and a.missed_day < sp.check_day
    left join handed_in as h on h.enrolment_id = sp.enrolment_id and h.assessment_id = a.assessment_id
    where sp.check_week >= 2 and coalesce(sp.unregistration_day >= sp.check_day, true)
    group by sp.enrolment_id, sp.check_week
)

select
    a.enrolment_id,
    a.run_id,
    a.check_week,
    a.check_day,
    a.last_seen_before is null as never_seen,
    a.check_day - 1 - a.last_seen_before as days_since_last_seen,
    (a.active_days_week + a.active_days_previous_week)::integer as active_days_last_14,
    a.active_days_before::integer as active_days_before,
    coalesce(rw.assignments_checked, 0)::integer as assignments_checked,
    coalesce(m.assignments_missed, 0)::integer as assignments_missed,
    coalesce(m.missed_latest_assignment, false) as missed_latest_assignment,
    f.is_dropout as label_dropout,
    coalesce(f.last_seen_day >= a.check_day, false) as label_seen_again,
    case when f.is_dropout then f.exit_week - a.check_week end as label_weeks_to_exit
from activity as a
inner join {{ ref('fct_enrolment') }} as f using (enrolment_id)
left join run_weeks as rw on rw.run_id = a.run_id and rw.check_week = a.check_week
left join missed as m on m.enrolment_id = a.enrolment_id and m.check_week = a.check_week
where a.check_week >= 2
    and coalesce(a.unregistration_day >= a.check_day, true)
