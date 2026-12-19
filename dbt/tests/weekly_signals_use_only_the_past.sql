-- Signals for check weeks 5 and 20 must equal a plain recount that only looks at days before
-- check_day, and must not break basic limits. Returns the rows that disagree or break a limit.
with checked as (
    select m.*, e.unregistration_day
    from {{ ref('mart_weekly_signals') }} as m
    inner join {{ ref('stg_enrolments') }} as e using (enrolment_id)
    where m.check_week in (5, 20)
),

subs as materialized (
    select assessment_id, enrolment_id, assessment_type, submitted_day, is_banked
    from {{ ref('stg_submissions') }}
),

-- Days with clicks or new work before check_day, found by a plain filter.
seen as (
    select c.enrolment_id, c.check_week, a.activity_day as day, true as is_click
    from checked as c
    inner join {{ ref('int_daily_activity') }} as a using (enrolment_id)
    where a.activity_day >= 0 and a.activity_day < c.check_day
    union all
    select c.enrolment_id, c.check_week, s.submitted_day, false
    from checked as c
    inner join subs as s using (enrolment_id)
    where not s.is_banked and s.assessment_type <> 'Exam' and s.submitted_day < c.check_day
),

seen_counts as (
    select enrolment_id, check_week, max(day) as last_seen, count(*) filter (where is_click) as active_days_before
    from seen
    group by enrolment_id, check_week
),

last_14 as (
    select c.enrolment_id, c.check_week, count(*) as active_days_last_14
    from checked as c
    inner join {{ ref('int_daily_activity') }} as a using (enrolment_id)
    where a.activity_day >= c.check_day - 14 and a.activity_day < c.check_day
    group by c.enrolment_id, c.check_week
),

due as (
    select c.enrolment_id, c.check_week, a.assessment_id,
        coalesce(bool_or(s.is_banked or s.submitted_day < c.check_day), false) as handed_in
    from checked as c
    inner join {{ ref('stg_assessments') }} as a on a.run_id = c.run_id
    left join subs as s on s.assessment_id = a.assessment_id and s.enrolment_id = c.enrolment_id
    where a.assessment_type <> 'Exam' and a.due_day is not null
        and a.due_day + {{ var('deadline_grace_days') }} < c.check_day
    group by c.enrolment_id, c.check_week, a.assessment_id
),

due_counts as (
    select enrolment_id, check_week, count(*) as assignments_checked, count(*) filter (where not handed_in) as assignments_missed
    from due
    group by enrolment_id, check_week
),

recount as (
    select
        c.enrolment_id,
        c.check_week,
        coalesce(sc.active_days_before, 0) as active_days_before,
        coalesce(l.active_days_last_14, 0) as active_days_last_14,
        sc.last_seen,
        coalesce(d.assignments_checked, 0) as assignments_checked,
        coalesce(d.assignments_missed, 0) as assignments_missed
    from checked as c
    left join seen_counts as sc using (enrolment_id, check_week)
    left join last_14 as l using (enrolment_id, check_week)
    left join due_counts as d using (enrolment_id, check_week)
)

select c.enrolment_id, c.check_week, 'disagrees with a plain recount' as problem
from checked as c
inner join recount as r using (enrolment_id, check_week)
where c.active_days_before <> r.active_days_before
    or c.active_days_last_14 <> r.active_days_last_14
    or c.never_seen <> (r.last_seen is null)
    or c.days_since_last_seen is distinct from c.check_day - 1 - r.last_seen
    or c.assignments_checked <> r.assignments_checked
    or c.assignments_missed <> r.assignments_missed
union all
select enrolment_id, check_week, 'breaks a limit'
from {{ ref('mart_weekly_signals') }} as m
inner join {{ ref('stg_enrolments') }} as e using (enrolment_id)
where m.days_since_last_seen < 0
    or m.active_days_last_14 not between 0 and 14
    or m.assignments_missed > m.assignments_checked
    or e.unregistration_day < m.check_day
