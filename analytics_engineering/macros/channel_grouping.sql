{% macro channel_grouping(source_col, medium_col) -%}
    CASE
        WHEN LOWER(COALESCE({{ source_col }}, '')) IN ('(direct)', 'direct', '')
            AND LOWER(COALESCE({{ medium_col }}, '')) IN ('(none)', 'none', '')
            THEN 'Direct'
        WHEN LOWER(COALESCE({{ medium_col }}, '')) = 'organic'
            THEN 'Organic Search'
        WHEN LOWER(COALESCE({{ medium_col }}, '')) IN ('cpc', 'ppc', 'paidsearch', 'paid_search')
            THEN 'Paid Search'
        WHEN LOWER(COALESCE({{ medium_col }}, '')) = 'referral'
            THEN 'Referral'
        WHEN LOWER(COALESCE({{ medium_col }}, '')) IN ('email', 'e-mail', 'newsletter')
            THEN 'Email'
        WHEN LOWER(COALESCE({{ medium_col }}, '')) IN ('social', 'social-network', 'social-media', 'sm')
            THEN 'Social'
        WHEN LOWER(COALESCE({{ medium_col }}, '')) = 'affiliate'
            THEN 'Affiliates'
        WHEN LOWER(COALESCE({{ medium_col }}, '')) IN ('display', 'cpm', 'banner')
            THEN 'Display'
        WHEN LOWER(COALESCE({{ source_col }}, '')) LIKE '%<other>%'
            OR LOWER(COALESCE({{ medium_col }}, '')) LIKE '%<other>%'
            OR LOWER(COALESCE({{ source_col }}, '')) = '(data deleted)'
            OR LOWER(COALESCE({{ medium_col }}, '')) = '(data deleted)'
            THEN 'Unassigned / Obfuscated'
        ELSE 'Other'
    END
{%- endmacro %}
