import pandas as pd

from tools import get_engine, marquer, separer, upsert


def traiter_magasins(engine):
    # --- 1.1 : lire le fichier
    df = pd.read_excel("data/magasins.xlsx", engine="openpyxl")
    lues = len(df)
    df["raison_rejet"] = ""

    # --- 1.2 : nettoyer les identifiants et les noms
    df["store_id"] = df["store_id"].str.strip().str.upper()
    df["nom_magasin"] = df["nom_magasin"].str.strip()

    # --- 1.3 : nettoyer la superficie
    superficie = (df["superficie_m2"].astype(str)
                  .str.replace("m2", "", regex=False)
                  .str.replace("m²", "", regex=False)
                  .str.replace(" ", "", regex=False))
    df["superficie_m2"] = pd.to_numeric(superficie, errors="coerce")
    marquer(df, df["superficie_m2"].isna() | (df["superficie_m2"] <= 0), "superficie invalide")

    # --- 1.4 : découper l'adresse (code postal, département, ville)
    df["code_postal"] = df["adresse"].str.extract(r"\b(\d{5})\b", expand=False)
    df["departement"] = df["code_postal"].str[:2]
    df["ville"] = df["adresse"].str.extract(r"\d{5}\s+(.+)$", expand=False)
    marquer(df, df["code_postal"].isna(), "adresse sans code postal")

    # --- 1.5 : horaires (table de mapping des départements d'Île-de-France, sauf le 95)
    ref_hours = pd.DataFrame({
        "departement": ["75", "77", "78", "91", "92", "93", "94"],
        "heure_ouverture": 7,
        "heure_fermeture": 20,
        "jours_ouverture": "lundi-samedi",
    })
    ref_hours.to_sql("ref_hours", engine, if_exists="replace", index=False)

    horaires = df["horaires"].str.extract(r"(\d+)H-(\d+)H").apply(pd.to_numeric)
    df["heure_ouverture"], df["heure_fermeture"] = horaires[0], horaires[1]
    df = df.merge(ref_hours, on="departement", how="left", suffixes=("", "_idf"))
    df["heure_ouverture"] = df["heure_ouverture_idf"].fillna(df["heure_ouverture"])
    df["heure_fermeture"] = df["heure_fermeture_idf"].fillna(df["heure_fermeture"])
    df["jours_ouverture"] = df["jours_ouverture_idf"].fillna(df["jours_ouverture"])

    # --- 1.6 : responsable (le manager, sinon l'adjoint)
    df["responsable"] = df["manager"].fillna(df["manager_adjoint"])

    # --- 1.7 : doublons (on garde la version la plus récente)
    df["date_maj"] = pd.to_datetime(df["date_maj"])
    df = df.sort_values("date_maj")
    marquer(df, df.duplicated("store_id", keep="last"), "doublon : version plus ancienne")

    # --- 1.8 : séparer lignes valides et lignes rejetées
    valides, rejets = separer(df, "magasins.xlsx", "store_id")

    # --- 1.9 : charger en delta
    colonnes = ["store_id", "nom_magasin", "adresse", "code_postal", "departement", "ville", "description",
                "heure_ouverture", "heure_fermeture", "jours_ouverture", "manager", "manager_adjoint",
                "responsable", "superficie_m2", "date_maj"]
    valides = valides[colonnes].copy()
    for c in ["heure_ouverture", "heure_fermeture", "superficie_m2"]:
        valides[c] = valides[c].astype("Int64")
    inserees, mises_a_jour = upsert(engine, valides, "stores", ["store_id"])

    stats = {"source": "stores", "lues": lues, "rejetees": len(rejets),
             "inserees": inserees, "mises_a_jour": mises_a_jour}
    return stats, rejets











