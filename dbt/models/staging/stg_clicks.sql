-- Rows can repeat for the same student, page and day. They are summed later (decision S2).
select
    {{ enrolment_id() }} as enrolment_id,
    id_site::integer as page_id,
    date::integer as activity_day,
    sum_click::integer as clicks
from {{ source('raw', 'student_vle') }}
