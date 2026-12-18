{{ config(indexes=[{'columns': ['enrolment_id', 'activity_day'], 'unique': true}]) }}

-- One row per enrolment and day with any clicks.
select
    enrolment_id,
    activity_day,
    sum(clicks) as clicks,
    count(distinct page_id) as pages
from {{ ref('stg_clicks') }}
group by enrolment_id, activity_day
