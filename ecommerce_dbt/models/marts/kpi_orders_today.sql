SELECT COUNT(*) AS nb_commandes
FROM {{ ref('orders_enriched') }}
WHERE jour = DATE '2025-03-10'
  AND NOT est_annulee
  AND NOT est_retournee