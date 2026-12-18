-- Students remaining in the final week must equal those who never dropped out.
with final_week as (
    select distinct on (run_id) run_id, remaining_at_week_end
    from {{ ref('mart_weekly_retention') }}
    order by run_id, week_number desc
),

stayed as (
    select run_id, count(*) as students
    from {{ ref('fct_enrolment') }}
    where is_started and not is_dropout
    group by run_id
)

select *
from final_week
full join stayed using (run_id)
where remaining_at_week_end is distinct from students
