-- The models must keep every enrolment and every click from the raw files.
select 'enrolments' as check_name, raw_total, model_total
from (select count(*) as raw_total from {{ source('raw', 'student_info') }}) as r
cross join (select count(*) as model_total from {{ ref('fct_enrolment') }}) as m
where raw_total <> model_total
union all
select 'clicks', raw_total, model_total
from (select sum(sum_click::bigint) as raw_total from {{ source('raw', 'student_vle') }}) as r
cross join (select sum(clicks) as model_total from {{ ref('int_daily_activity') }}) as m
where raw_total <> model_total
