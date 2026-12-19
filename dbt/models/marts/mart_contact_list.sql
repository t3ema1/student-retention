-- The weekly contact list (decisions D5 and D6): one row per student and week on the list.
-- Eligible: seen in the last N days. Ranked: missed the latest assignment first, then fewest active
-- days in 14, then longest time since last seen. The list takes the top share of the roster of each
-- course run and week. Built from mart_weekly_signals only, so it uses nothing from after check_day.
with signals as (
    select *
    from {{ ref('mart_weekly_signals') }}
    where check_week <= {{ var('list_last_week') }}
),

roster as (
    select run_id, check_week, count(*) as roster_size
    from signals
    group by run_id, check_week
),

ranked as (
    select
        s.*,
        r.roster_size,
        row_number() over (
            partition by s.run_id, s.check_week
            order by s.missed_latest_assignment desc, s.active_days_last_14, s.days_since_last_seen desc,
                s.enrolment_id collate "C"
        ) as list_rank
    from signals as s
    inner join roster as r using (run_id, check_week)
    where not s.never_seen and s.days_since_last_seen < {{ var('list_seen_within_days') }}
),

listed as (
    select *
    from ranked
    -- The list size is rounded up. Rounding first keeps 0.10 x 100 at exactly 10.
    where list_rank <= ceil(round(roster_size * {{ var('list_share') }}::numeric, 6))
)

select
    l.enrolment_id,
    l.run_id,
    l.check_week,
    l.check_day,
    l.list_rank::integer as list_rank,
    l.missed_latest_assignment,
    l.assignments_missed,
    l.assignments_checked,
    l.active_days_last_14,
    l.days_since_last_seen,
    min(l.check_week) over (partition by l.enrolment_id) as first_listed_week,
    l.check_week = min(l.check_week) over (partition by l.enrolment_id) as is_new_this_week,
    (count(*) over (partition by l.enrolment_id order by l.check_week))::integer as weeks_listed_so_far,
    case
        when not l.label_dropout then 'Stays'
        when l.label_seen_again then 'Leaves later, still active'
        else 'Already gone'
    end as label_outcome,
    l.label_dropout,
    l.label_weeks_to_exit
from listed as l
