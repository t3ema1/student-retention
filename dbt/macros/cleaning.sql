{# The source marks missing values with "?" or a blank. #}
{% macro clean_text(column) -%}
    nullif(nullif(trim({{ column }}), '?'), '')
{%- endmacro %}

{% macro clean_int(column) -%}
    ({{ clean_text(column) }})::integer
{%- endmacro %}

{% macro run_id() -%}
    code_module || '-' || code_presentation
{%- endmacro %}

{% macro enrolment_id() -%}
    code_module || '-' || code_presentation || '-' || id_student
{%- endmacro %}
