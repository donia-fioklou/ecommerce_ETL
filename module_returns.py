import pandas as pd

from tools import DATE_REFERENCE, get_engine, marquer, separer, upsert


def traiter_retours(engine):
    # --- 6.1 : lire le fichier
    df = pd.read_csv("data/retours.csv", dtype=str)
    lues = len(df)
    df["raison_rejet"] = ""

    # --- 6.2 : nettoyer motif et date
    df["motif"] = df["motif"].str.strip().str.lower()
    df["date_retour"] = pd.to_datetime(pd.to_numeric(df["timestamp"], errors="coerce"), unit="s", utc=True)
    marquer(df, df["date_retour"].isna(), "date invalide")
    limite = pd.Timestamp(DATE_REFERENCE, tz="Europe/Paris") + pd.Timedelta(days=1)
    marquer(df, df["date_retour"] >= limite, "date dans le futur")

    # --- 6.3 : la commande existe-t-elle ?
    orders = pd.read_sql("SELECT numero_commande, statut, date_commande FROM orders", engine)
    df = df.merge(orders, on="numero_commande", how="left")
    marquer(df, df["statut"].isna(), "commande inconnue")

    # --- 6.4 : règles métier : pas de retour avant la commande, ni sur commande annulée
    marquer(df, df["date_retour"] < df["date_commande"], "retour avant la commande")
    marquer(df, df["statut"] == "annulée", "commande annulée")

    # --- 6.5 : un seul retour par commande (parmi les lignes encore valides)
    deja_ok = df[df["raison_rejet"] == ""].sort_values("date_retour")
    doublons = deja_ok[deja_ok.duplicated("numero_commande", keep="first")].index
    marquer(df, df.index.isin(doublons), "retour en double")
    marquer(df, df.duplicated("id_retour", keep="first"), "doublon id_retour")

    # --- 6.6 : séparer et charger en delta
    valides, rejets = separer(df, "retours.csv", "id_retour")
    valides = valides[["id_retour", "numero_commande", "motif", "date_retour"]].copy()
    inserees, mises_a_jour = upsert(engine, valides, "returns", ["id_retour"])

    stats = {"source": "returns", "lues": lues, "rejetees": len(rejets),
             "inserees": inserees, "mises_a_jour": mises_a_jour}
    return stats, rejets







