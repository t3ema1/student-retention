-- Finding 2 check: when are silent quitters last seen, and how many never showed up at all?
-- A silent quit is dated to the last click or submission. Students with neither are dated to day 0.
-- Run: python src/run_dbt.py show --select silent_quit_dating
select
    count(*) as silent_quitters,
    count(*) filter (where e.exit_week < 8) as last_seen_in_first_8_weeks,
    count(*) filter (where e.exit_week = 0) as dated_to_week_0,
    count(*) filter (where e.exit_week = 0 and e.last_seen_day is null) as week_0_never_seen,
    min(r.length_days - e.last_seen_day) as shortest_silence_days,
    percentile_cont(0.5) within group (order by r.length_days - e.last_seen_day) as median_silence_days,
    -- Half of the students who submit an assignment do so by this day (used in finding 1)
    (
        select percentile_cont(0.5) within group (order by s.first_submission_day)
        from {{ ref('fct_enrolment') }} as s
        where s.is_started and s.has_submitted
    ) as median_first_submission_day
from {{ ref('fct_enrolment') }} as e
inner join {{ ref('dim_course_run') }} as r using (run_id)
where e.outcome = 'Quit silently'
