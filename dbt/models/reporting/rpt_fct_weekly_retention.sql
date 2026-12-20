{{ config(alias='fct_weekly_retention') }}

-- One row per course run and week: students who started, left that week, and still remaining.
select
    run_id,
    week_number,
    started::integer as started,
    withdrew::integer as withdrew,
    quit_silently::integer as quit_silently,
    remaining_at_week_end::integer as remaining_at_week_end,
    (remaining_at_week_end + withdrew + quit_silently)::integer as remaining_at_week_start
from {{ ref('mart_weekly_retention') }}
