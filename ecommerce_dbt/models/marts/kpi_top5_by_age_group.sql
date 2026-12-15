SELECT tranche_age, libelle, qte, rang
FROM (
    SELECT
        tranche_age,
        libelle,
        SUM(quantite) AS qte,
        ROW_NUMBER() OVER (PARTITION BY tranche_age ORDER BY SUM(quantite) DESC, libelle) AS rang
    FROM {{ ref('orders_enriched') }}
    WHERE NOT est_annulee
      AND tranche_age IN ('20-30', '30-45', '45+')
    GROUP BY tranche_age, libelle
) t
WHERE rang <= 5
ORDER BY tranche_age, rang