-- The reporting tables must give the same totals as the marts. Each row returned is a mismatch.
with funnel as (
    select
        run_id,
        sum(students) filter (where step_number = 1) as started,
        sum(students) filter (where step_number = 2) as submitted,
        sum(students) filter (where step_number = 3) as stayed,
        sum(students) filter (where step_number = 4) as passed
    from {{ ref('mart_funnel') }}
    group by run_id
),

enrolments as (
    select run_id, sum(started) as started, sum(submitted_assignment) as submitted, sum(stayed_to_end) as stayed,
        sum(passed) as passed, sum(dropped_out) as dropped_out, sum(withdrew) as withdrew, sum(quit_silently) as quit_silently
    from {{ ref('rpt_fct_enrolment') }}
    group by run_id
),

marts_dropouts as (
    select run_id, count(*) filter (where is_dropout) as dropped_out,
        count(*) filter (where outcome = 'Withdrew') as withdrew, count(*) filter (where outcome = 'Quit silently') as quit_silently
    from {{ ref('fct_enrolment') }}
    where is_started
    group by run_id
)

select e.run_id, 'funnel steps' as problem
from enrolments as e
inner join funnel as f using (run_id)
where (e.started, e.submitted, e.stayed, e.passed) is distinct from (f.started, f.submitted, f.stayed, f.passed)
union all
select e.run_id, 'dropout counts'
from enrolments as e
inner join marts_dropouts as m using (run_id)
where (e.dropped_out, e.withdrew, e.quit_silently) is distinct from (m.dropped_out, m.withdrew, m.quit_silently)
union all
select null, 'contact list rows or reachable dropouts'
from (select count(*) as n, count(*) filter (where label_outcome = 'Leaves later, still active') as reachable
      from {{ ref('mart_contact_list') }}) as m
cross join (select count(*) as n, coalesce(sum(reachable_dropout), 0) as reachable from {{ ref('rpt_fct_contact_list') }}) as r
where (m.n, m.reachable) is distinct from (r.n, r.reachable)
union all
select r.run_id, 'weekly roster size'
from {{ ref('rpt_fct_weekly_roster') }} as r
full join (
    select run_id, check_week, count(*) as n
    from {{ ref('mart_weekly_signals') }}
    where check_week <= {{ var('list_last_week') }}
    group by run_id, check_week
) as s on s.run_id = r.run_id and s.check_week = r.week_number
where r.roster_size is distinct from s.n
union all
select r.run_id, 'weekly retention sums'
from (
    select run_id, sum(started) as started, sum(withdrew) as withdrew, sum(quit_silently) as quit_silently,
        sum(remaining_at_week_end) as remaining
    from {{ ref('rpt_fct_weekly_retention') }}
    group by run_id
) as r
inner join (
    select run_id, sum(started) as started, sum(withdrew) as withdrew, sum(quit_silently) as quit_silently,
        sum(remaining_at_week_end) as remaining
    from {{ ref('mart_weekly_retention') }}
    group by run_id
) as m using (run_id)
where (r.started, r.withdrew, r.quit_silently, r.remaining) is distinct from (m.started, m.withdrew, m.quit_silently, m.remaining)
