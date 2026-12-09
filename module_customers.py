import pandas as pd
from sqlalchemy import text

from tools import DATE_REFERENCE, get_engine, marquer, separer


def traiter_clients(engine):
    # --- 2.1 : lire le fichier
    df = pd.read_csv("data/clients.csv")
    lues = len(df)
    df["raison_rejet"] = ""

    # --- 2.2 : nettoyer noms et e-mails
    df["prenom"] = df["prenom"].str.strip().str.title()
    df["nom"] = df["nom"].str.strip().str.title()
    df["email"] = df["email"].str.strip().str.lower()
    marquer(df, df["email"].isna(), "e-mail manquant")
    marquer(df, ~df["email"].fillna("").str.match(r"^[\w.+-]+@[\w-]+\.[\w.]+$"), "e-mail invalide")

    # --- 2.3 : dates de naissance (deux formats possibles dans le fichier)
    date_fr = pd.to_datetime(df["date_naissance"], format="%d/%m/%Y", errors="coerce")
    date_iso = pd.to_datetime(df["date_naissance"], format="%Y-%m-%d", errors="coerce")
    df["date_naissance"] = date_fr.fillna(date_iso)
    marquer(df, df["date_naissance"].isna(), "date de naissance invalide")

    # --- 2.4 : calculer l'âge au jour de référence, puis la tranche d'âge
    ref = pd.Timestamp(DATE_REFERENCE)
    anniversaire_passe = (df["date_naissance"].dt.month * 100 + df["date_naissance"].dt.day) <= (ref.month * 100 + ref.day)
    df["age"] = ref.year - df["date_naissance"].dt.year - (~anniversaire_passe).astype(int)
    marquer(df, (df["age"] < 16) | (df["age"] > 100), "âge invalide")
    df["tranche_age"] = pd.cut(df["age"], bins=[0, 20, 30, 45, 200], right=False,
                               labels=["moins de 20", "20-30", "30-45", "45+"])

    # --- 2.5 : doublons d'e-mail (on garde l'enregistrement le plus récent)
    df["date_maj"] = pd.to_datetime(df["date_maj"])
    df = df.sort_values("date_maj")
    marquer(df, df.duplicated("email", keep="last") & df["email"].notna(), "doublon e-mail")

    # --- 2.6 : séparer lignes valides et lignes rejetées
    valides, rejets = separer(df, "clients.csv", "client_id")

    # --- 2.7 : charger en annule et remplace
    colonnes = ["email", "client_id", "prenom", "nom", "date_naissance", "age", "tranche_age", "date_maj"]
    valides = valides[colonnes].copy()
    valides["age"] = valides["age"].astype("Int64")
    valides["tranche_age"] = valides["tranche_age"].astype(str)
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE customers"))
        valides.to_sql("customers", conn, if_exists="append", index=False)

    stats = {"source": "customers", "lues": lues, "rejetees": len(rejets),
             "inserees": len(valides), "mises_a_jour": 0}
    return stats, rejets









