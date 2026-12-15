# Dictionnaire des données

## Tables sources chargées par l’EL

Les tables sont écrites dans le schéma PostgreSQL `raw`.

| Fichier | Format | Table cible |
|---|---|---|
| `data/magasins.xlsx` | Excel | `raw.stores` |
| `data/clients.csv` | CSV | `raw.customers` |
| `data/produits_fournisseur_a.csv` | CSV (séparateur `;`) | `raw.products_a` |
| `data/produits_fournisseur_b.json` | JSON | `raw.products_b` |
| `data/produits_fournisseur_c.xlsx` | Excel | `raw.products_c` |
| `data/stock.csv` | CSV | `raw.stock` |
| `data/commandes.json` | JSON | `raw.orders` |
| `data/retours.csv` | CSV | `raw.returns` |

Le script EL remplace les tables à chaque exécution. Il ne s’agit pas d’un
chargement incrémental.

## Seeds dbt

| Seed | Rôle |
|---|---|
| `ref_hours.csv` | Référentiel d’horaires par département |
| `ref_sizes_us_eu.csv` | Correspondance des tailles US et EU |
| `ref_statuses.csv` | Correspondance entre les statuts source et les statuts métier |

Les seeds sont chargés par la tâche `dbt_seed` avant les modèles qui les
référencent.

## Modèles de staging

Les modèles staging lisent les tables sources `raw`, puis nettoient,
normalisent, dédupliquent ou filtrent les données.

| Modèle | Source principale |
|---|---|
| `stg_stores` | `raw.stores` et seed `ref_hours` |
| `stg_customers` | `raw.customers` |
| `stg_products` | `raw.products_a`, `raw.products_b`, `raw.products_c` et seed `ref_sizes_us_eu` |
| `stg_stock` | `raw.stock`, `stg_stores` et `stg_products` |
| `stg_orders` | `raw.orders`, `stg_customers`, `stg_products` et seed `ref_statuses` |
| `stg_returns` | `raw.returns` et `stg_orders` |

## Modèle intermédiaire

| Modèle | Rôle |
|---|---|
| `orders_enriched` | Joint commandes, clients et produits; ajoute le jour de commande et les indicateurs d’annulation et de retour |

## Modèles marts

| Modèle | Description |
|---|---|
| `kpi_orders_today` | Compte les commandes de la date de référence, hors commandes annulées ou retournées |
| `kpi_most_returned_products` | Classe les produits selon leur nombre de retours |
| `kpi_top2_sizes` | Identifie les deux tailles les plus vendues par catégorie |
| `kpi_top5_by_age_group` | Identifie les cinq produits les plus vendus pour chaque tranche d’âge sélectionnée |

Les modèles KPI dépendent de `orders_enriched`. Certains modèles utilisent
actuellement la date fixe `2025-03-10`; cette règle doit être réexaminée si le
pipeline est planifié pour un usage quotidien.

