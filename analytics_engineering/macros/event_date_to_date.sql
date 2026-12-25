{% macro event_date_to_date(column_name) -%}
    CASE
        WHEN {{ column_name }} IS NULL OR TRIM(CAST({{ column_name }} AS VARCHAR)) = '' THEN NULL
        WHEN LENGTH(TRIM(CAST({{ column_name }} AS VARCHAR))) = 8
            THEN CAST(STRPTIME(TRIM(CAST({{ column_name }} AS VARCHAR)), '%Y%m%d') AS DATE)
        ELSE TRY_CAST({{ column_name }} AS DATE)
    END
{%- endmacro %}
