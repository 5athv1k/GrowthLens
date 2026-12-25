{% macro percent_change(current_val, previous_val, precision=6) -%}
    CASE
        WHEN ({{ previous_val }}) IS NULL OR ({{ previous_val }}) = 0 THEN NULL
        ELSE ROUND(
            (CAST(({{ current_val }}) AS DOUBLE) - CAST(({{ previous_val }}) AS DOUBLE))
            / ABS(CAST(({{ previous_val }}) AS DOUBLE)),
            {{ precision }}
        )
    END
{%- endmacro %}
