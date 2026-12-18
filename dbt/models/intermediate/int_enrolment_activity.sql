-- One row per enrolment that did anything. Days before the course starts are ignored
-- for activity, because pages open before day 0.
with clicks as (
    select
        enrolment_id,
        min(activity_day) as first_active_day,
        max(activity_day) as last_active_day,
        count(*) as active_days,
        count(*) filter (where activity_day < {{ var('active_window_days') }}) as active_days_at_start,
        sum(clicks) as clicks
    from {{ ref('int_daily_activity') }}
    where activity_day >= 0
    group by enrolment_id
),

submissions as (
    -- Banked scores come from an earlier attempt, so they are not new work (decision S3).
    select
        enrolment_id,
        count(*) as assignments_submitted,
        min(submitted_day) as first_submission_day,
        max(submitted_day) as last_submission_day
    from {{ ref('stg_submissions') }}
    where not is_banked and assessment_type <> 'Exam'
    group by enrolment_id
)

select
    enrolment_id,
    c.first_active_day,
    c.last_active_day,
    coalesce(c.active_days, 0) as active_days,
    coalesce(c.active_days_at_start, 0) as active_days_at_start,
    coalesce(c.clicks, 0) as clicks,
    coalesce(s.assignments_submitted, 0) as assignments_submitted,
    s.first_submission_day,
    -- greatest() ignores nulls in PostgreSQL
    greatest(c.last_active_day, s.last_submission_day) as last_seen_day
from clicks as c
full join submissions as s using (enrolment_id)
