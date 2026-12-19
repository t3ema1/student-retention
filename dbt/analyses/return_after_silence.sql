-- Check behind the contact list: how often does a silent student come back, and how many of them
-- are already gone? Student-weeks of check weeks 2 to 25, grouped by days since last seen.
-- "Leaves later, still active" = dropout seen again on or after the check day; "already gone" = dropout not seen again.
-- Run: python src/run_dbt.py show --select return_after_silence --limit 10
select
    case
        when never_seen then 'never seen'
        when days_since_last_seen < 7 then '0-6 days'
        when days_since_last_seen < 14 then '7-13 days'
        when days_since_last_seen < 21 then '14-20 days'
        when days_since_last_seen < 28 then '21-27 days'
        else '28+ days'
    end as silent_for,
    count(*) as student_weeks,
    round(100.0 * avg(label_seen_again::int), 1) as pct_seen_again,
    round(100.0 * avg(label_dropout::int), 1) as pct_dropout,
    round(100.0 * avg((label_dropout and label_seen_again)::int), 1) as pct_leaves_later_still_active,
    round(100.0 * avg((label_dropout and not label_seen_again)::int), 1) as pct_already_gone
from {{ ref('mart_weekly_signals') }}
where check_week between 2 and 25
group by 1
order by min(case when never_seen then 1000 else days_since_last_seen end)
