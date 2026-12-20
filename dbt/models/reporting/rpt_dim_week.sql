{{ config(alias='dim_week') }}

-- One row per course week, from week 0 to the last week of the longest course.
select
    w.week_number,
    'Week ' || w.week_number as week_label,
    w.week_number between 2 and {{ var('list_last_week') }} as is_list_week
from generate_series(0, (select max(week_number) from {{ ref('mart_weekly_retention') }})) as w (week_number)
