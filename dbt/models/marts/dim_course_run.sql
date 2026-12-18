select
    r.*,
    a.first_due_day
from {{ ref('stg_course_runs') }} as r
left join (
    select run_id, min(due_day) as first_due_day
    from {{ ref('stg_assessments') }}
    where assessment_type <> 'Exam'
    group by run_id
) as a using (run_id)
