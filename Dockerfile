FROM apache/airflow:3.4.1

# Passage en utilisateur airflow pour installer les paquets Python
USER airflow

# Copie et installation de tes dépendances actuelles + dbt-postgres
COPY requirements.txt /requirements.txt
RUN pip install --no-cache-dir -r /requirements.txt \
    && pip install --no-cache-dir dbt-postgres