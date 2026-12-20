{{ config(alias='dim_funnel_step') }}

-- One row per funnel step, with the same names as mart_funnel.
select step_number, step_name
from (
    values
        (1, 'Started the course'),
        (2, 'Submitted an assignment'),
        (3, 'Stayed to the end'),
        (4, 'Passed')
) as s (step_number, step_name)
