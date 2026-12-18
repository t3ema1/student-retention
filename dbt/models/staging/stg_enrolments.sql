-- One row per enrolment: a student on one run of one course.
select
    {{ enrolment_id() }} as enrolment_id,
    {{ run_id() }} as run_id,
    id_student::integer as student_id,
    i.gender,
    i.region,
    i.highest_education,
    -- The source writes one band as "10-20" without the percent sign.
    case when {{ clean_text('i.imd_band') }} = '10-20' then '10-20%' else {{ clean_text('i.imd_band') }} end as deprivation_band,
    i.age_band,
    i.num_of_prev_attempts::integer as previous_attempts,
    i.studied_credits::integer as studied_credits,
    i.disability = 'Y' as has_disability,
    i.final_result,
    {{ clean_int('r.date_registration') }} as registration_day,
    {{ clean_int('r.date_unregistration') }} as unregistration_day
from {{ source('raw', 'student_info') }} as i
left join {{ source('raw', 'student_registration') }} as r
    using (code_module, code_presentation, id_student)
