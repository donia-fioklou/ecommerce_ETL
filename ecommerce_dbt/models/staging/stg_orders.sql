WITH source AS (
    SELECT DISTINCT
        numero_commande,
        SPLIT_PART(numero_commande, '_', 3) AS email_brut,
        ARRAY_LENGTH(STRING_TO_ARRAY(numero_commande, '_'), 1) AS nb_parties,
        code_barres,
        quantite::NUMERIC::INT AS quantite,
        UPPER(TRIM(statut)) AS statut_en,
        TO_TIMESTAMP(timestamp::BIGINT) AS date_commande
    FROM {{ source('raw_ecommerce', 'orders') }}
)

SELECT
    s.numero_commande,
    LOWER(TRIM(s.email_brut)) AS email,
    s.code_barres,
    s.quantite,
    r.statut,
    s.date_commande
FROM source s
INNER JOIN {{ ref('ref_statuses') }} r ON s.statut_en = r.statut_en
INNER JOIN {{ ref('stg_customers') }} c ON LOWER(TRIM(s.email_brut)) = c.email
INNER JOIN {{ ref('stg_products') }} p ON s.code_barres = p.code_barres
WHERE s.nb_parties = 4
  AND s.quantite > 0
  AND (s.date_commande AT TIME ZONE 'Europe/Paris')::DATE <= DATE '2025-03-10'