{{ config(alias='dim_student') }}

-- One row per started enrolment, with readable labels and sort columns for Power BI.
select
    enrolment_id,
    student_id,
    case gender when 'M' then 'Men' when 'F' then 'Women' end as gender,
    case age_band when '0-35' then 'Up to 35' when '35-55' then '35 to 55' when '55<=' then 'Over 55' end as age_band,
    case age_band when '0-35' then 1 when '35-55' then 2 when '55<=' then 3 end as age_band_sort,
    region,
    case highest_education
        when 'No Formal quals' then 'No formal qualifications'
        when 'Lower Than A Level' then 'Below A level'
        when 'A Level or Equivalent' then 'A level or equivalent'
        when 'HE Qualification' then 'Higher education qualification'
        when 'Post Graduate Qualification' then 'Postgraduate qualification'
    end as education,
    case highest_education
        when 'No Formal quals' then 1
        when 'Lower Than A Level' then 2
        when 'A Level or Equivalent' then 3
        when 'HE Qualification' then 4
        when 'Post Graduate Qualification' then 5
    end as education_sort,
    deprivation_band,
    case deprivation_band when 'Unknown' then 11 else left(deprivation_band, strpos(deprivation_band, '-') - 1)::integer / 10 + 1 end
        as deprivation_sort,
    case
        when deprivation_band in ('0-10%', '10-20%') then 'Most deprived fifth'
        when deprivation_band = 'Unknown' then 'Unknown'
        else 'Other areas'
    end as deprivation_group,
    case when has_disability then 'Declared a disability' else 'No disability declared' end as disability,
    case when previous_attempts = 0 then 'First attempt' else 'Repeating' end as attempt,
    case
        when studied_credits <= 60 then 'Up to 60 credits'
        when studied_credits <= 120 then '61 to 120'
        else 'More than 120'
    end as credits_band,
    case when studied_credits <= 60 then 1 when studied_credits <= 120 then 2 else 3 end as credits_band_sort
from {{ ref('fct_enrolment') }}
where is_started
