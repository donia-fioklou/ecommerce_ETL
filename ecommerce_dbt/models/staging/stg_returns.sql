WITH source AS (
    SELECT
        TRIM(id_retour) AS id_retour,
        TRIM(numero_commande) AS numero_commande,
        LOWER(TRIM(motif)) AS motif,
        TO_TIMESTAMP(NULLIF(timestamp, '')::BIGINT) AS date_retour
    FROM {{ source('raw_ecommerce', 'returns') }}
),

valides AS (
    SELECT
        r.*,
        ROW_NUMBER() OVER (PARTITION BY r.numero_commande ORDER BY r.date_retour ASC) AS rn_cmd,
        ROW_NUMBER() OVER (PARTITION BY r.id_retour ORDER BY r.date_retour ASC) AS rn_id
    FROM source r
    INNER JOIN {{ ref('stg_orders') }} o ON r.numero_commande = o.numero_commande
    WHERE r.date_retour IS NOT NULL
      AND (r.date_retour AT TIME ZONE 'Europe/Paris')::DATE <= DATE '2025-03-10'
      AND r.date_retour >= o.date_commande
      AND o.statut <> 'annulée'
)

SELECT id_retour, numero_commande, motif, date_retour
FROM valides
WHERE rn_cmd = 1 AND rn_id = 1