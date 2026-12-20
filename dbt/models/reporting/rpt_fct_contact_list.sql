{{ config(alias='fct_contact_list') }}

-- One row per student and week on the contact list.
-- The outcome columns (outcome, reachable_dropout, already_gone, stayed, weeks_to_exit) are
-- hindsight labels. They were not known in the list week.
select
    enrolment_id,
    run_id,
    check_week as week_number,
    list_rank,
    case when missed_latest_assignment then 'Missed the latest assignment' else 'Low activity' end as reason,
    active_days_last_14,
    days_since_last_seen,
    assignments_missed,
    is_new_this_week::integer as is_new_this_week,
    weeks_listed_so_far,
    case label_outcome
        when 'Leaves later, still active' then 'Dropped out later, could still be reached'
        when 'Already gone' then 'Dropped out, never seen again'
        else 'Stayed'
    end as outcome,
    case label_outcome when 'Leaves later, still active' then 1 when 'Already gone' then 2 else 3 end as outcome_sort,
    (label_outcome = 'Leaves later, still active')::integer as reachable_dropout,
    (label_outcome = 'Already gone')::integer as already_gone,
    (label_outcome = 'Stays')::integer as stayed,
    label_weeks_to_exit as weeks_to_exit
from {{ ref('mart_contact_list') }}
