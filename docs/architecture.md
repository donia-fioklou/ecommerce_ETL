# Architecture du pipeline

## Vue d’ensemble

Le projet sépare le chargement des données, leur transformation analytique et
l’orchestration :

```text
Fichiers CSV / JSON / Excel
          |
          v
Airflow : charger_raw
          |
          v
PostgreSQL e-commerce : schéma raw
          |
          v
Airflow : dbt_seed
          |
          v
dbt : staging -> intermediate -> marts
          |
          v
PostgreSQL e-commerce : schémas analytics_*
```

## Composants

### Chargement EL

`extract_load.py` lit les fichiers du dossier `data/` et les écrit dans le
schéma `raw`. Le DAG exécute le script depuis `/opt/airflow`, car ses chemins
de fichiers sont relatifs. Le dossier local `data/` est monté dans le
conteneur Airflow à cet emplacement.

Le chargement utilise `if_exists="replace"` : chaque exécution remplace les
tables brutes concernées. Le schéma `raw` doit exister au préalable et le compte
de connexion doit pouvoir y créer ou remplacer des tables.

### dbt

Le projet dbt se trouve dans `ecommerce_dbt/`.

- `models/sources.yml` déclare les tables sources du schéma `raw`.
- `models/staging/` contient les modèles de nettoyage et de normalisation.
- `models/intermediate/` contient actuellement `orders_enriched`, qui assemble
  des modèles staging pour les usages analytiques.
- `models/marts/` contient les indicateurs destinés à l’analyse.
- `seeds/` contient des référentiels CSV utilisés par les modèles.

Le profil dbt utilise `analytics` comme schéma cible par défaut. Le projet
configure `+schema: staging`, `+schema: intermediate` et `+schema: marts`.
Avec la convention standard de dbt, les modèles sont normalement créés dans
`analytics_staging`, `analytics_intermediate` et `analytics_marts`.
Les seeds restent dans le schéma cible par défaut `analytics`.

Les sources définies dans `sources.yml` restent lues depuis `raw`, même si les
modèles dbt sont écrits dans d’autres schémas. Le compte PostgreSQL doit avoir
les permissions nécessaires sur les schémas sources et cibles.

### Airflow

Le DAG `ecommerce_load_raw` définit actuellement la chaîne suivante :

```text
charger_raw
  -> dbt_seed
  -> dbt_run_staging
  -> dbt_run_intermediate
  -> dbt_run_marts
```

Le DAG utilise actuellement `schedule=None` et doit être déclenché
manuellement.

Airflow utilise son propre service PostgreSQL Compose pour les métadonnées et
Redis comme broker Celery. Ces services ne remplacent pas la base e-commerce.
Les conteneurs Airflow et le conteneur e-commerce partagent le réseau Docker
`ecommerce_net` afin que le nom d’hôte `ecommerce_etl` soit résolvable depuis
les tâches.

## Dépendances et ordre

Les tâches sont séquentielles dans Airflow afin que chaque couche ne démarre
qu’après la réussite de la précédente. À l’intérieur d’une commande dbt, les
références `ref()` définissent les dépendances entre modèles.

`dbt test` n’est pas actuellement une tâche du DAG. Ajouter des tests dbt et
une tâche de test fait partie des évolutions possibles.

