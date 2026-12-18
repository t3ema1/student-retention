{{ config(indexes=[{'columns': ['enrolment_id'], 'unique': true}]) }}

-- The main table: one row per enrolment, with who they are and how it ended.
select
    e.enrolment_id,
    e.run_id,
    e.student_id,
    e.gender,
    e.age_band,
    e.region,
    e.highest_education,
    coalesce(e.deprivation_band, 'Unknown') as deprivation_band,
    e.has_disability,
    e.previous_attempts,
    e.studied_credits,
    e.registration_day,
    e.final_result,
    o.is_started,
    o.is_active_start,
    o.has_submitted,
    o.is_dropout,
    o.is_passed,
    o.outcome,
    o.exit_day,
    o.exit_day / 7 as exit_week,
    coalesce(a.active_days_at_start, 0) as active_days_at_start,
    coalesce(a.active_days, 0) as active_days,
    coalesce(a.clicks, 0) as clicks,
    coalesce(a.assignments_submitted, 0) as assignments_submitted,
    a.first_submission_day,
    a.last_seen_day
from {{ ref('stg_enrolments') }} as e
inner join {{ ref('int_enrolment_outcomes') }} as o using (enrolment_id)
left join {{ ref('int_enrolment_activity') }} as a using (enrolment_id)
