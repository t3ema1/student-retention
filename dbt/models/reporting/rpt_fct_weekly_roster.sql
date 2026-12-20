{{ config(alias='fct_weekly_roster') }}

-- One row per course run and check week: the roster, who was eligible for the list, and the
-- hindsight count of students who go on to drop out (future_dropouts*, not known in that week).
select
    run_id,
    check_week as week_number,
    count(*)::integer as roster_size,
    (count(*) filter (where not never_seen and days_since_last_seen < {{ var('list_seen_within_days') }}))::integer as eligible_students,
    (count(*) filter (where label_dropout))::integer as future_dropouts,
    (count(*) filter (where label_dropout and label_seen_again))::integer as future_dropouts_still_active
from {{ ref('mart_weekly_signals') }}
where check_week between 2 and {{ var('list_last_week') }}
group by run_id, check_week
