SELECT libelle, COUNT(*) AS nb_retours
FROM {{ ref('orders_enriched') }}
WHERE est_retournee
GROUP BY libelle
ORDER BY nb_retours DESC, libelle
LIMIT 5