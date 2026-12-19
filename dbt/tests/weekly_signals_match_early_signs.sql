-- At check week 2 the weekly signals must flag exactly the students that mart_early_signs flags
-- as low activity (fewer than active_min_days active days in the first 14), among the same students.
with weekly as (
    select enrolment_id, active_days_last_14 < {{ var('active_min_days') }} as is_low_activity
    from {{ ref('mart_weekly_signals') }}
    where check_week = 2
),

early as (
    select enrolment_id, is_low_activity
    from {{ ref('mart_early_signs') }}
    where on_roster_week_2
)

select enrolment_id, w.is_low_activity as weekly_flag, e.is_low_activity as early_signs_flag
from weekly as w
full join early as e using (enrolment_id)
where w.is_low_activity is distinct from e.is_low_activity
