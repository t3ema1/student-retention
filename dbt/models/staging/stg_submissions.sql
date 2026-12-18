select
    s.id_assessment::integer as assessment_id,
    a.run_id || '-' || s.id_student as enrolment_id,
    a.assessment_type,
    s.date_submitted::integer as submitted_day,
    s.is_banked = '1' as is_banked,
    ({{ clean_text('s.score') }})::numeric as score
from {{ source('raw', 'student_assessment') }} as s
left join {{ ref('stg_assessments') }} as a
    on a.assessment_id = s.id_assessment::integer
