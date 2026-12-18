-- A later funnel step can never hold more students than the step before it.
select *
from (
    select *, lag(students) over (partition by run_id order by step_number) as previous_students
    from {{ ref('mart_funnel') }}
) as steps
where students > previous_students
