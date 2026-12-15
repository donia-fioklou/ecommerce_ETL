# Pipeline ETL e-commerce

## Objectif
Ce projet a pour objet la création d’un référentiel unique pour centraliser les données e-commerce et produire des indicateurs fiables sur les ventes, les retours, les stocks, les produits et les clients afin d’aider à la prise de décision.
Ce projet charge des données e-commerce fournies en CSV, JSON et Excel dans
PostgreSQL, puis les transforme avec dbt. Airflow orchestre les étapes du
pipeline.

## Architecture en bref

```text
Fichiers du dossier data/
          |
          v
Airflow : charger_raw
          |
          v
PostgreSQL e-commerce : raw
          |
          v
Airflow : dbt_seed
          |
          v
dbt : staging -> intermediate -> marts
          |
          v
PostgreSQL : analytics_staging, analytics_intermediate, analytics_marts
```

Le PostgreSQL e-commerce est distinct du PostgreSQL interne d’Airflow, qui
stocke les métadonnées et l’état des exécutions.

## Technologies

- Python, pandas et SQLAlchemy pour le chargement EL
- PostgreSQL pour les données
- dbt-postgres pour les transformations
- Airflow et Docker Compose pour l’orchestration

## Prérequis

- Docker Desktop et Docker Compose
- Le conteneur PostgreSQL e-commerce démarré
- Le réseau Docker externe `ecommerce_net` créé, avec le conteneur de base
  e-commerce connecté
- Un fichier `.env` local contenant les variables requises par Compose

Ne placez aucun mot de passe ou secret dans la documentation. Ne commitez pas
le fichier `.env` ni un profil dbt contenant des identifiants réels.

## Démarrage

Depuis la racine du dépôt :

```powershell
docker compose up airflow-init
docker compose up -d
docker compose ps
```

L’interface Airflow est disponible à <http://localhost:8080>. Le DAG
`ecommerce_load_raw` utilise actuellement `schedule=None` : il se déclenche
manuellement depuis l’interface.

## Connexions aux bases

- Depuis les conteneurs Airflow, la base e-commerce est joignable par son nom
  réseau Docker `ecommerce_etl` et son port PostgreSQL interne `5432`.
- Depuis Windows, utiliser `localhost` et le port publié par Docker. Dans la
  configuration actuelle, le port hôte observé est `5433`; vérifier le mapping
  courant avec `docker ps`.
- Le service Compose `postgres` est réservé aux métadonnées Airflow; ce n’est
  pas la base e-commerce.

Les connexions et mots de passe sont configurés localement et ne sont pas
documentés ici.

## Documentation

- [Architecture](docs/architecture.md)
- [Données et modèles dbt](docs/data-dictionary.md)
- [Exploitation et dépannage](docs/operations.md)

