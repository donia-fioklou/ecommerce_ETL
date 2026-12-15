SELECT categorie, taille_eu, qte, rang
FROM (
    SELECT
        categorie,
        taille_eu,
        SUM(quantite) AS qte,
        ROW_NUMBER() OVER (PARTITION BY categorie ORDER BY SUM(quantite) DESC, taille_eu) AS rang
    FROM {{ ref('orders_enriched') }}
    WHERE NOT est_annulee
      AND taille_eu IS NOT NULL
    GROUP BY categorie, taille_eu
) t
WHERE rang <= 2
ORDER BY categorie, rang