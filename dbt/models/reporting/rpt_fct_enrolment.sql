{{ config(alias='fct_enrolment') }}

-- One row per started enrolment. The 0/1 columns can be summed in Power BI.
-- The funnel steps follow mart_funnel: stayed_to_end and passed also need a submitted assignment.
-- The two warning signs are null where the student had already withdrawn on the check day,
-- as in mart_early_signs.
select
    f.enrolment_id,
    f.run_id,
    case when f.is_dropout then f.exit_week end as exit_week,
    f.outcome,
    1 as started,
    f.is_active_start::integer as active_at_start,
    f.has_submitted::integer as submitted_assignment,
    (f.has_submitted and not f.is_dropout)::integer as stayed_to_end,
    (f.has_submitted and f.is_passed)::integer as passed,
    f.is_dropout::integer as dropped_out,
    (f.outcome = 'Withdrew')::integer as withdrew,
    (f.outcome = 'Quit silently')::integer as quit_silently,
    f.active_days::integer as active_days,
    f.clicks::integer as clicks,
    f.assignments_submitted::integer as assignments_submitted,
    case when s.on_roster_assignment then s.missed_first_assignment::integer end as missed_first_assignment,
    case when s.on_roster_week_2 then s.is_low_activity::integer end as low_activity_at_start,
    case
        when not s.on_roster_assignment then 'Not checked'
        when s.missed_first_assignment then 'Missed'
        else 'Handed in'
    end as first_assignment,
    case
        when not s.on_roster_week_2 then 'Not checked'
        when s.is_low_activity then 'Low activity'
        else 'Active'
    end as activity_at_start
from {{ ref('fct_enrolment') }} as f
left join {{ ref('mart_early_signs') }} as s using (enrolment_id)
where f.is_started
