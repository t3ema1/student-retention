-- Strict funnel: a student counts in a step only after passing every earlier step.
-- "Active at the start" is a warning sign, not a step (decision D4).
-- Stores counts, not rates, so percentages stay correct at any level of detail.
select
    f.run_id,
    s.step_number,
    s.step_name,
    count(*) filter (where s.reached) as students
from {{ ref('fct_enrolment') }} as f
cross join lateral (
    values
        (1, 'Started the course', f.is_started),
        (2, 'Submitted an assignment', f.is_started and f.has_submitted),
        (3, 'Stayed to the end', f.is_started and f.has_submitted and not f.is_dropout),
        (4, 'Passed', f.is_started and f.has_submitted and f.is_passed)
) as s (step_number, step_name, reached)
group by f.run_id, s.step_number, s.step_name
