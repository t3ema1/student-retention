-- Applies decisions D1, D2 and D3. One row per enrolment.
with joined as (
    select
        e.enrolment_id,
        e.run_id,
        e.final_result,
        e.unregistration_day,
        r.length_days,
        coalesce(a.active_days_at_start, 0) as active_days_at_start,
        coalesce(a.assignments_submitted, 0) as assignments_submitted,
        a.last_seen_day,
        -- D1: the funnel holds students still enrolled after day 0
        coalesce(e.unregistration_day > 0, true) as is_started
    from {{ ref('stg_enrolments') }} as e
    inner join {{ ref('stg_course_runs') }} as r using (run_id)
    left join {{ ref('int_enrolment_activity') }} as a using (enrolment_id)
),

classified as (
    select
        *,
        is_started and active_days_at_start >= {{ var('active_min_days') }} as is_active_start,
        -- D2: formal withdrawals, plus failed students silent at the end
        case
            when not is_started then 'Left before start'
            when final_result = 'Withdrawn' then 'Withdrew'
            when final_result = 'Fail'
                and coalesce(length_days - last_seen_day >= {{ var('silent_days') }}, true) then 'Quit silently'
            when final_result = 'Fail' then 'Stayed, failed'
            else 'Passed'
        end as outcome
    from joined
)

select
    enrolment_id,
    run_id,
    is_started,
    is_active_start,
    is_started and assignments_submitted > 0 as has_submitted,
    outcome,
    outcome in ('Withdrew', 'Quit silently') as is_dropout,
    outcome = 'Passed' as is_passed,
    -- Exit day: the recorded date, or the last sign of activity when there is none
    case
        when outcome in ('Withdrew', 'Quit silently')
            then greatest(0, least(length_days, coalesce(
                case when outcome = 'Withdrew' then unregistration_day end, last_seen_day, 0)))
    end as exit_day
from classified
