WITH source AS (
    SELECT
        UPPER(TRIM(store_id)) AS store_id,
        TRIM(code_barres) AS code_barres,
        NULLIF(quantite, '')::NUMERIC::INT AS quantite,
        date_maj::TIMESTAMP AS date_maj
    FROM {{ source('raw_ecommerce', 'stock') }}
),

dedup AS (
    SELECT
        s.*,
        ROW_NUMBER() OVER (
            PARTITION BY s.store_id, s.code_barres
            ORDER BY s.date_maj DESC
        ) AS rn
    FROM source s
    INNER JOIN {{ ref('stg_stores') }} st ON s.store_id = st.store_id
    INNER JOIN {{ ref('stg_products') }} p ON s.code_barres = p.code_barres
    WHERE s.quantite IS NOT NULL
)

SELECT store_id, code_barres, quantite, date_maj
FROM dedup
WHERE rn = 1
  AND quantite >= 0