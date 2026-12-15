SELECT
    c.numero_commande,
    c.date_commande,
    (c.date_commande AT TIME ZONE 'Europe/Paris')::DATE AS jour,
    cl.tranche_age,
    p.code_barres,
    p.libelle,
    p.categorie,
    p.taille_eu,
    c.quantite,
    c.statut,
    (c.statut = 'annulée') AS est_annulee,
    EXISTS (
        SELECT 1
        FROM {{ ref('stg_returns') }} r
        WHERE r.numero_commande = c.numero_commande
    ) AS est_retournee
FROM {{ ref('stg_orders') }} c
INNER JOIN {{ ref('stg_customers') }} cl ON cl.email = c.email
INNER JOIN {{ ref('stg_products') }} p ON p.code_barres = c.code_barres