-- One row per course run and week: how many were still enrolled, and how many left.
with weeks as (
    select run_id, generate_series(0, length_days / 7) as week_number
    from {{ ref('dim_course_run') }}
),

exits as (
    select run_id, exit_week as week_number, outcome, count(*) as students
    from {{ ref('fct_enrolment') }}
    where is_dropout
    group by run_id, exit_week, outcome
),

started as (
    select run_id, count(*) as started
    from {{ ref('fct_enrolment') }}
    where is_started
    group by run_id
),

weekly as (
    select
        w.run_id,
        w.week_number,
        s.started,
        coalesce(sum(e.students) filter (where e.outcome = 'Withdrew'), 0) as withdrew,
        coalesce(sum(e.students) filter (where e.outcome = 'Quit silently'), 0) as quit_silently
    from weeks as w
    inner join started as s using (run_id)
    left join exits as e using (run_id, week_number)
    group by w.run_id, w.week_number, s.started
)

select
    *,
    started - sum(withdrew + quit_silently)
        over (partition by run_id order by week_number) as remaining_at_week_end
from weekly
