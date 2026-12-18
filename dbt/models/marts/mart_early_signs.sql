-- One row per student who started, with warning signs the support team could have seen
-- at the time. Each sign uses only data up to its check day, and the matching
-- "on_roster" flag keeps only students who had not withdrawn by then.
with first_assignment as (
    select a.run_id, a.assessment_id, r.first_due_day
    from {{ ref('stg_assessments') }} as a
    inner join {{ ref('dim_course_run') }} as r
        on r.run_id = a.run_id and r.first_due_day = a.due_day
    where a.assessment_type <> 'Exam'
),

handed_in as (
    -- A banked score counts here: the student did not need to submit again.
    select distinct s.enrolment_id
    from {{ ref('stg_submissions') }} as s
    inner join first_assignment as f using (assessment_id)
    where s.is_banked or s.submitted_day <= f.first_due_day + {{ var('deadline_grace_days') }}
)

select
    f.enrolment_id,
    f.run_id,
    f.is_dropout,
    f.exit_day,
    -- Check 1: activity in the first two weeks
    coalesce(e.unregistration_day >= {{ var('active_window_days') }}, true) as on_roster_week_2,
    not f.is_active_start as is_low_activity,
    f.active_days_at_start,
    -- Check 2: first assignment
    r.first_due_day + {{ var('deadline_grace_days') }} as assignment_check_day,
    coalesce(e.unregistration_day > r.first_due_day + {{ var('deadline_grace_days') }}, true) as on_roster_assignment,
    h.enrolment_id is null as missed_first_assignment
from {{ ref('fct_enrolment') }} as f
inner join {{ ref('stg_enrolments') }} as e using (enrolment_id)
inner join {{ ref('dim_course_run') }} as r on r.run_id = f.run_id
left join handed_in as h on h.enrolment_id = f.enrolment_id
where f.is_started
