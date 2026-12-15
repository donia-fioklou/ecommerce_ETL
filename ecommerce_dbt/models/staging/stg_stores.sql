WITH source AS (
    SELECT * FROM {{ source('raw_ecommerce', 'stores') }}
),

nettoyage AS (
    SELECT
        UPPER(TRIM(store_id)) AS store_id,
        TRIM(nom_magasin) AS nom_magasin,
        adresse,
        SUBSTRING(adresse FROM '\m(\d{5})\M') AS code_postal,
        LEFT(SUBSTRING(adresse FROM '\m(\d{5})\M'), 2) AS departement,
        TRIM(SUBSTRING(adresse FROM '\d{5}\s+(.+)$')) AS ville,
        description,
        NULLIF(REGEXP_REPLACE(horaires, '^(\d+)H-\d+H$', '\1'), horaires)::INT AS heure_ouv_brut,
        NULLIF(REGEXP_REPLACE(horaires, '^\d+H-(\d+)H$', '\1'), horaires)::INT AS heure_ferm_brut,
        jours_ouverture,
        manager,
        manager_adjoint,
        COALESCE(manager, manager_adjoint) AS responsable,
        NULLIF(REGEXP_REPLACE(superficie_m2::text, '[^0-9.-]', '', 'g'), '')::NUMERIC::INT AS superficie_m2,
        date_maj::DATE AS date_maj,
        ROW_NUMBER() OVER (
            PARTITION BY UPPER(TRIM(store_id))
            ORDER BY date_maj::DATE DESC
        ) AS rn
    FROM source
)

SELECT
    n.store_id,
    n.nom_magasin,
    n.adresse,
    n.code_postal,
    n.departement,
    n.ville,
    n.description,
    COALESCE(h.heure_ouverture, n.heure_ouv_brut) AS heure_ouverture,
    COALESCE(h.heure_fermeture, n.heure_ferm_brut) AS heure_fermeture,
    COALESCE(h.jours_ouverture, n.jours_ouverture) AS jours_ouverture,
    n.manager,
    n.manager_adjoint,
    n.responsable,
    n.superficie_m2,
    n.date_maj
FROM nettoyage n
LEFT JOIN {{ ref('ref_hours') }} h
    ON n.departement = h.departement::text
WHERE n.rn = 1
  AND n.code_postal IS NOT NULL
  AND n.superficie_m2 > 0