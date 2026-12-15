# Exploitation et dépannage

## Démarrer Airflow

Depuis la racine du dépôt :

```powershell
docker compose up airflow-init
docker compose up -d
docker compose ps
```

L’interface est disponible à <http://localhost:8080>. Le DAG
`ecommerce_load_raw` est actuellement déclenché manuellement.

## Déclencher et suivre le pipeline

Dans l’interface Airflow, ouvrir `ecommerce_load_raw` et déclencher une
exécution. Les tâches doivent réussir dans cet ordre :

```text
charger_raw
  -> dbt_seed
  -> dbt_run_staging
  -> dbt_run_intermediate
  -> dbt_run_marts
```

Ouvrir les logs de la tâche en échec avant de relancer le DAG. Cela permet de
localiser si le problème vient du chargement, de la connexion dbt ou d’une
couche de modèles.

## Vérifier la connexion dbt

Depuis le conteneur worker :

```powershell
docker compose exec airflow-worker dbt debug --project-dir /opt/airflow/ecommerce_dbt --profiles-dir /opt/airflow/ecommerce_dbt
```

Lister les modèles d’une couche :

```powershell
docker compose exec airflow-worker dbt ls --select path:models/staging --project-dir /opt/airflow/ecommerce_dbt --profiles-dir /opt/airflow/ecommerce_dbt
docker compose exec airflow-worker dbt ls --select path:models/intermediate --project-dir /opt/airflow/ecommerce_dbt --profiles-dir /opt/airflow/ecommerce_dbt
docker compose exec airflow-worker dbt ls --select path:models/marts --project-dir /opt/airflow/ecommerce_dbt --profiles-dir /opt/airflow/ecommerce_dbt
```

## Consulter les logs et erreurs DAG

État des services :

```powershell
docker compose ps
```

Erreurs d’import des DAGs :

```powershell
docker compose exec airflow-dag-processor airflow dags list-import-errors
```

Logs récents du processeur de DAG et du worker :

```powershell
docker compose logs --tail=100 airflow-dag-processor airflow-worker
```

Les logs détaillés d’une exécution de tâche sont accessibles depuis l’interface
Airflow.

## Pannes fréquentes

### Le DAG n’apparaît pas

Vérifier que le fichier est présent dans `dags/`, puis consulter la commande
`airflow dags list-import-errors`. Vérifier également l’état du service
`airflow-dag-processor`.

### Le nom `ecommerce_etl` ne se résout pas

Vérifier que le conteneur de la base e-commerce est démarré et connecté au
réseau Docker externe `ecommerce_net`. Le nom réseau est utilisé depuis les
conteneurs; depuis Windows, se connecter via `localhost` et le port publié.

### Le chargement EL échoue sur le schéma `raw`

Vérifier que le schéma `raw` existe dans la base e-commerce et que l’utilisateur
de connexion peut y créer ou remplacer des tables. Le chargement EL ne crée
pas explicitement ce schéma.

### dbt échoue en créant un schéma

Vérifier le profil utilisé avec `dbt debug`, le schéma cible configuré, et les
permissions PostgreSQL nécessaires pour créer et utiliser les schémas dbt.
Les sources métier doivent toujours être déclarées dans `raw`.

## Sécurité de configuration

Ne pas ajouter les mots de passe, clés Fernet ou autres secrets à cette
documentation. Conserver les valeurs sensibles dans une configuration locale
ou un gestionnaire de secrets et éviter de committer les fichiers qui les
contiennent.

