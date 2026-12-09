import pandas as pd

from tools import envoyer_alerte, get_engine, marquer, separer, upsert


def traiter_stock(engine):
    # --- 4.1 : lire le fichier (tout en texte)
    df = pd.read_csv("data/stock.csv", dtype=str)
    lues = len(df)
    df["raison_rejet"] = ""

    # --- 4.2 : nettoyer les identifiants et les quantités
    df["store_id"] = df["store_id"].str.strip().str.upper()
    df["code_barres"] = df["code_barres"].str.strip()
    df["quantite"] = pd.to_numeric(df["quantite"], errors="coerce")
    df["date_maj"] = pd.to_datetime(df["date_maj"], errors="coerce")
    marquer(df, df["quantite"].isna(), "quantité invalide")

    # --- 4.3 : magasins et produits connus ?
    stores = pd.read_sql("SELECT store_id, responsable FROM stores", engine)
    products = pd.read_sql("SELECT code_barres FROM products", engine)
    marquer(df, ~df["store_id"].isin(stores["store_id"]), "magasin inconnu")
    marquer(df, ~df["code_barres"].isin(products["code_barres"]), "produit inconnu")

    # --- 4.4 : doublons (on garde la ligne la plus récente)
    df = df.sort_values("date_maj")
    marquer(df, df.duplicated(["store_id", "code_barres"], keep="last"), "doublon : version plus ancienne")

    # --- 4.5 : alertes (stock <= 0), une par magasin
    a_alerter = df[(df["raison_rejet"] == "") & (df["quantite"] <= 0)]
    nb_alertes = 0
    for store_id, groupe in a_alerter.groupby("store_id"):
        responsable = stores.loc[stores["store_id"] == store_id, "responsable"].iloc[0]
        if pd.isna(responsable):
            continue  # ni manager ni adjoint : personne à prévenir
        code = envoyer_alerte(responsable, f"Stock à zéro ou négatif - {store_id}",
                              f"{len(groupe)} références concernées")
        nb_alertes += code == 200

    # --- 4.6 : un stock négatif est une erreur : on le rejette (le zéro est valide)
    marquer(df, df["quantite"] < 0, "stock négatif")

    # --- 4.7 : séparer et charger en delta
    valides, rejets = separer(df, "stock.csv", "store_id")
    valides = valides[["store_id", "code_barres", "quantite", "date_maj"]].copy()
    valides["quantite"] = valides["quantite"].astype(int)
    inserees, mises_a_jour = upsert(engine, valides, "stock", ["store_id", "code_barres"])

    stats = {"source": "stock", "lues": lues, "rejetees": len(rejets),
             "inserees": inserees, "mises_a_jour": mises_a_jour, "alertes": int(nb_alertes)}
    return stats, rejets








