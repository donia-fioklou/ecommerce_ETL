WITH prod_a AS (
    SELECT
        TRIM(code_barres) AS code_barres,
        INITCAP(LOWER(TRIM(libelle))) AS libelle,
        marque,
        LOWER(TRIM(categorie)) AS categorie,
        CASE
            WHEN TRIM(taille) ~ '^\d+(\.\d+)?$' THEN TRIM(taille)::NUMERIC::INT
            ELSE NULL
        END AS taille_eu,
        NULLIF(REPLACE(prix, ',', '.'), '')::NUMERIC(8,2) AS prix_catalogue,
        CASE LOWER(TRIM(remise)) WHEN 'oui' THEN TRUE WHEN 'non' THEN FALSE END AS en_remise,
        CASE
            WHEN NULLIF(TRIM(REPLACE(taux_remise, '%', '')), '') ~ '^[+-]?[0-9]+([.][0-9]+)?$'
                THEN NULLIF(TRIM(REPLACE(taux_remise, '%', '')), '')::NUMERIC(5,2)
            ELSE NULL
        END AS taux_remise,
        'A' AS fournisseur,
        ROW_NUMBER() OVER (PARTITION BY TRIM(code_barres) ORDER BY ctid) AS rn
    FROM {{ source('raw_ecommerce', 'products_a') }}
),

prod_b AS (
    SELECT
        TRIM(ean) AS code_barres,
        INITCAP(LOWER(TRIM(name))) AS libelle,
        NULL::VARCHAR AS marque,
        REPLACE(LOWER(TRIM(category)), 'vetements', 'vêtements') AS categorie,
        CASE
            WHEN size_eu::text ~ '^\d+(\.\d+)?$' THEN size_eu::text::NUMERIC::INT
            ELSE NULL
        END AS taille_eu,
        NULLIF(REPLACE(SUBSTRING(price::text FROM '(-?\d+[.,]?\d*)'), ',', '.'), '')::NUMERIC(8,2) AS prix_catalogue,
        on_sale::BOOLEAN AS en_remise,
        NULLIF(SUBSTRING(price::text FROM '\(-(\d+)%\)'), '')::NUMERIC(5,2) AS taux_remise,
        'B' AS fournisseur,
        ROW_NUMBER() OVER (PARTITION BY TRIM(ean) ORDER BY ctid) AS rn
    FROM {{ source('raw_ecommerce', 'products_b') }}
),

prod_c AS (
    SELECT
        TRIM(c."EAN") AS code_barres,
        INITCAP(LOWER(TRIM(c."Désignation"))) AS libelle,
        c."Marque" AS marque,
        LOWER(TRIM(c."Famille")) AS categorie,
        r.taille_eu::INT AS taille_eu,
        NULLIF(REPLACE(c."PVC", ',', '.'), '')::NUMERIC(8,2) AS prix_catalogue,
        (c."Promo" = '1') AS en_remise,
        NULL::NUMERIC(5,2) AS taux_remise,
        'C' AS fournisseur,
        ROW_NUMBER() OVER (PARTITION BY TRIM(c."EAN") ORDER BY c.ctid) AS rn
    FROM {{ source('raw_ecommerce', 'products_c') }} c
    LEFT JOIN {{ ref('ref_sizes_us_eu') }} r
        ON LOWER(TRIM(c."Famille")) = r.categorie
       AND NULLIF(SUBSTRING(c."Taille US" FROM '(\d+)'), '')::INT = r.taille_us
),

union_valides AS (
    SELECT * FROM prod_a WHERE rn = 1
    UNION ALL
    SELECT * FROM prod_b WHERE rn = 1
    UNION ALL
    SELECT * FROM prod_c WHERE rn = 1
),

filtres AS (
    SELECT
        code_barres,
        libelle,
        marque,
        categorie,
        MAX(taille_eu) OVER (PARTITION BY code_barres) AS taille_eu,
        prix_catalogue,
        en_remise,
        taux_remise,
        ROUND(prix_catalogue * (1 - COALESCE(taux_remise, 0) / 100.0), 2) AS prix_remise,
        fournisseur,
        ROW_NUMBER() OVER (PARTITION BY code_barres ORDER BY fournisseur ASC) AS priorite
    FROM union_valides
    WHERE code_barres ~ '^\d{13}$'
      AND COALESCE(libelle, '') <> ''
      AND prix_catalogue > 0
      AND (taux_remise IS NULL OR taux_remise BETWEEN 0 AND 100)
      AND (taille_eu IS NOT NULL OR categorie = 'accessoires')
)

SELECT
    code_barres, libelle, marque, categorie, taille_eu,
    prix_catalogue, en_remise, taux_remise, prix_remise, fournisseur
FROM filtres
WHERE priorite = 1