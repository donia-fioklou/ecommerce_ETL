WITH source AS (
    SELECT * FROM {{ source('raw_ecommerce', 'customers') }}
),

normalized AS (
    SELECT
        LOWER(TRIM(email)) AS email,
        TRIM(client_id) AS client_id,
        INITCAP(TRIM(prenom)) AS prenom,
        INITCAP(TRIM(nom)) AS nom,
        CASE
            WHEN date_naissance ~ '^\d{2}/\d{2}/\d{4}$' THEN
                SUBSTRING(date_naissance FROM 7 FOR 4) || '-' ||
                SUBSTRING(date_naissance FROM 4 FOR 2) || '-' ||
                SUBSTRING(date_naissance FROM 1 FOR 2)
            WHEN date_naissance ~ '^\d{4}-\d{2}-\d{2}$' THEN date_naissance
            ELSE NULL
        END AS date_naissance_iso,
        date_maj::TIMESTAMP AS date_maj
    FROM source
),

parsing AS (
    SELECT
        email,
        client_id,
        prenom,
        nom,
        CASE
            WHEN pg_input_is_valid(date_naissance_iso, 'date')
                THEN date_naissance_iso::DATE
            ELSE NULL
        END AS date_naissance,
        date_maj
    FROM normalized
),

calcul_age AS (
    SELECT
        *,
        DATE_PART('year', AGE(DATE '2025-03-10', date_naissance))::INT AS age,
        ROW_NUMBER() OVER (
            PARTITION BY email
            ORDER BY date_maj DESC
        ) AS rn
    FROM parsing
    WHERE email IS NOT NULL
      AND email ~ '^[\w.+-]+@[\w-]+\.[\w.]+$'
      AND date_naissance IS NOT NULL
)

SELECT
    email,
    client_id,
    prenom,
    nom,
    date_naissance,
    age,
    CASE
        WHEN age < 20 THEN 'moins de 20'
        WHEN age < 30 THEN '20-30'
        WHEN age < 45 THEN '30-45'
        ELSE '45+'
    END AS tranche_age,
    date_maj
FROM calcul_age
WHERE rn = 1
  AND age BETWEEN 16 AND 100