select
    {{ run_id() }} as run_id,
    code_module as module,
    code_presentation as presentation,
    left(code_presentation, 4)::integer as start_year,
    case right(code_presentation, 1) when 'B' then 'February' when 'J' then 'October' end as start_month,
    {{ clean_int('module_presentation_length') }} as length_days
from {{ source('raw', 'courses') }}
