{% macro safe_divide(numerator, denominator, precision=6) -%}
    CASE
        WHEN ({{ denominator }}) IS NULL OR ({{ denominator }}) = 0 THEN NULL
        ELSE ROUND(
            CAST(({{ numerator }}) AS DOUBLE) / CAST(({{ denominator }}) AS DOUBLE),
            {{ precision }}
        )
    END
{%- endmacro %}
