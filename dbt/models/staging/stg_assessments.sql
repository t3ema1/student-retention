select
    id_assessment::integer as assessment_id,
    {{ run_id() }} as run_id,
    assessment_type,
    {{ clean_int('date') }} as due_day,
    weight::numeric as weight
from {{ source('raw', 'assessments') }}
