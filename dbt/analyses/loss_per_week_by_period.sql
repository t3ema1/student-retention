-- Finding 1 check: do students leave faster before or after their first submitted assignment?
-- Counts dropouts per 100 student-weeks in each period, so a longer period does not look worse
-- only because it is longer.
-- Run: python src/run_dbt.py show --select loss_per_week_by_period
with enrolments as (
    select
        e.has_submitted,
        e.is_dropout,
        e.exit_day,
        e.first_submission_day,
        -- Last day the student was still enrolled: the exit day, or the end of the course
        case when e.is_dropout then e.exit_day else r.length_days end as end_day
    from {{ ref('fct_enrolment') }} as e
    inner join {{ ref('dim_course_run') }} as r using (run_id)
    where e.is_started
),

periods as (
    -- Every student spends time in "Before". Students who never submit stay there to the end.
    select
        '1 Before the first submitted assignment' as period,
        case when has_submitted then greatest(0, least(first_submission_day, end_day)) else end_day end as days,
        is_dropout and not has_submitted as dropped_out,
        false as exit_before_first_submission
    from enrolments

    union all

    -- Only students who submitted spend time in "After".
    select
        '2 After it' as period,
        greatest(0, end_day - greatest(first_submission_day, 0)) as days,
        is_dropout as dropped_out,
        is_dropout and exit_day < first_submission_day as exit_before_first_submission
    from enrolments
    where has_submitted
)

select
    period,
    count(*) as students,
    count(*) filter (where dropped_out) as dropouts,
    round(sum(days) / 7.0) as student_weeks,
    round(100.0 * count(*) filter (where dropped_out) / (sum(days) / 7.0), 1) as dropouts_per_100_student_weeks,
    -- Dropouts whose first submission is dated after their exit day (they add no weeks to "After")
    count(*) filter (where exit_before_first_submission) as exits_before_first_submission
from periods
group by period
order by period
