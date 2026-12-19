-- The contact list must follow the rule in decisions D5 and D6. Each row returned is a problem.
-- The rule is written out again here from mart_weekly_signals, so the model is checked, not copied.
with signals as (
    select *, (not never_seen and days_since_last_seen < {{ var('list_seen_within_days') }}) as is_eligible
    from {{ ref('mart_weekly_signals') }}
    where check_week <= {{ var('list_last_week') }}
),

run_weeks as (
    select run_id, check_week, count(*) as roster_size, count(*) filter (where is_eligible) as eligible
    from signals
    group by run_id, check_week
),

list_sizes as (
    select run_id, check_week, count(*) as listed, max(list_rank) as top_rank, count(distinct list_rank) as ranks
    from {{ ref('mart_contact_list') }}
    group by run_id, check_week
),

-- The last student on each list. Nobody eligible and not listed may outrank them.
last_listed as (
    select l.run_id, l.check_week, l.missed_latest_assignment, l.active_days_last_14, l.days_since_last_seen, l.enrolment_id
    from {{ ref('mart_contact_list') }} as l
    inner join list_sizes as z on z.run_id = l.run_id and z.check_week = l.check_week and l.list_rank = z.top_rank
)

select run_id, check_week, 'list size is wrong' as problem
from run_weeks as w
left join list_sizes as z using (run_id, check_week)
where coalesce(z.listed, 0) <> least(w.eligible, ceil(round(w.roster_size * {{ var('list_share') }}::numeric, 6)))
union all
select run_id, check_week, 'ranks are not 1 to n without gaps'
from list_sizes
where top_rank <> listed or ranks <> listed
union all
select l.run_id, l.check_week, 'listed student is not eligible'
from {{ ref('mart_contact_list') }} as l
inner join signals as s using (enrolment_id, check_week)
where not s.is_eligible
union all
select s.run_id, s.check_week, 'unlisted eligible student outranks a listed one'
from signals as s
inner join last_listed as l on l.run_id = s.run_id and l.check_week = s.check_week
left join {{ ref('mart_contact_list') }} as c on c.enrolment_id = s.enrolment_id and c.check_week = s.check_week
where s.is_eligible and c.enrolment_id is null
    and (-s.missed_latest_assignment::int, s.active_days_last_14, -s.days_since_last_seen, s.enrolment_id collate "C")
        < (-l.missed_latest_assignment::int, l.active_days_last_14, -l.days_since_last_seen, l.enrolment_id collate "C")
