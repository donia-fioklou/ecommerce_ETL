"""Fonctions fournies : connexion, marquage des rejets, chargement delta, alerte simulée."""
import pandas as pd
from sqlalchemy import URL, create_engine, text
import os
# Adaptez le mot de passe à celui choisi lors de l'installation
DB_URL = "postgresql+psycopg2://postgres:12345678@ecommerce_etl:5432/ecommerce_etl"

# Jour traité : fixe, pour que toute la classe obtienne les mêmes chiffres
DATE_REFERENCE = "2025-03-10"


def get_engine():
    url = URL.create(
        "postgresql+psycopg2",
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=int(os.environ.get("DB_PORT", "5432")),
        database=os.environ["DB_NAME"],
    )
    return create_engine(url)


def marquer(df, masque, raison):
    """Donne une raison de rejet aux lignes qui vérifient le masque (si elles n'en ont pas déjà une)."""
    df.loc[masque & (df["raison_rejet"] == ""), "raison_rejet"] = raison


def separer(df, fichier, cle):
    """Sépare les lignes valides des lignes rejetées.
    Retourne (valides, rejets) ; rejets = fichier, cle, raison, valeurs."""
    rejetees = df[df["raison_rejet"] != ""]
    valides = df[df["raison_rejet"] == ""].drop(columns="raison_rejet")
    if rejetees.empty:
        return valides, pd.DataFrame(columns=["fichier", "cle", "raison", "valeurs"])
    rejets = pd.DataFrame({
        "fichier": fichier,
        "cle": rejetees[cle].astype(str),
        "raison": rejetees["raison_rejet"],
        "valeurs": rejetees.drop(columns="raison_rejet").apply(
            lambda ligne: " | ".join("" if pd.isna(v) else str(v) for v in ligne), axis=1),
    })
    return valides, rejets


def upsert(engine, df, table, cle):
    """Chargement DELTA : insère les nouvelles lignes, met à jour celles qui ont changé,
    ignore les lignes identiques. Retourne (nb_inserees, nb_mises_a_jour)."""
    stg = f"stg_{table}"
    df.to_sql(stg, engine, if_exists="replace", index=False)
    colonnes = list(df.columns)
    autres = [c for c in colonnes if c not in cle]
    sql = f"""
        INSERT INTO {table} ({", ".join(colonnes)})
        SELECT {", ".join(colonnes)} FROM {stg}
        ON CONFLICT ({", ".join(cle)}) DO UPDATE
        SET {", ".join(f"{c} = EXCLUDED.{c}" for c in autres)}
        WHERE ({", ".join(f"{table}.{c}" for c in autres)})
              IS DISTINCT FROM ({", ".join(f"EXCLUDED.{c}" for c in autres)})
        RETURNING (xmax = 0) AS insere
    """
    with engine.begin() as conn:
        resultat = conn.execute(text(sql)).fetchall()
        conn.execute(text(f"DROP TABLE {stg}"))
    inserees = sum(1 for ligne in resultat if ligne[0])
    return inserees, len(resultat) - inserees


def envoyer_alerte(destinataire, sujet, message):
    """API simulée : n'appelle rien et retourne toujours 200 (OK)."""
    return 200
