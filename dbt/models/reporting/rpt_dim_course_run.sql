{{ config(alias='dim_course_run') }}

-- One row per course run. Descriptions for slicing, plus how many students started.
select
    r.run_id,
    r.module,
    r.presentation,
    r.start_year,
    r.start_month,
    r.start_month || ' ' || r.start_year as intake,
    r.start_year * 100 + case r.start_month when 'February' then 2 when 'October' then 10 end as intake_sort,
    r.length_days,
    r.length_days / 7 as length_weeks,
    coalesce(s.students_started, 0) as students_started
from {{ ref('dim_course_run') }} as r
left join (
    select run_id, count(*)::integer as students_started
    from {{ ref('fct_enrolment') }}
    where is_started
    group by run_id
) as s using (run_id)
