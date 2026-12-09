import pandas as pd

from tools import DATE_REFERENCE, get_engine, marquer, separer, upsert

STATUTS = pd.DataFrame({
    "statut_en": ["PLACED", "PAID", "SHIPPED", "DELIVERED", "CANCELLED"],
    "statut": ["commandée", "payée", "expédiée", "livrée", "annulée"],
})


def traiter_commandes(engine):
    # --- 5.1 : lire le JSON (sans conversion automatique)
    df = pd.read_json("data/commandes.json", dtype=False, convert_dates=False)
    lues = len(df)
    df["raison_rejet"] = ""

    # --- 5.2 : doublons exacts
    marquer(df, df.duplicated(keep="first"), "doublon exact")

    # --- 5.3 : retrouver le client dans le numéro de commande (prenom_nom_email_timestamp)
    parties = df["numero_commande"].str.split("_")
    format_ok = parties.str.len() == 4
    marquer(df, ~format_ok, "numéro de commande mal formé")
    df["email"] = parties.str[2].str.lower()

    # --- 5.4 : timestamp -> date ISO 8601 (UTC), puis jour Paris
    df["date_commande"] = pd.to_datetime(df["timestamp"], unit="s", utc=True)
    df["jour"] = df["date_commande"].dt.tz_convert("Europe/Paris").dt.date
    limite = (pd.Timestamp(DATE_REFERENCE) + pd.Timedelta(days=1)).date()
    marquer(df, df["jour"] >= limite, "date dans le futur")

    # --- 5.5 : statuts anglais -> français (table de mapping)
    STATUTS.to_sql("ref_statuses", engine, if_exists="replace", index=False)
    df["statut_en"] = df["statut"].str.strip().str.upper()
    df = df.drop(columns="statut").merge(STATUTS, on="statut_en", how="left")
    marquer(df, df["statut"].isna(), "statut inconnu")

    # --- 5.6 : quantité
    df["quantite"] = pd.to_numeric(df["quantite"], errors="coerce")
    marquer(df, df["quantite"].isna() | (df["quantite"] <= 0), "quantité invalide")

    # --- 5.7 : client et produit existent-ils ?
    customers = pd.read_sql("SELECT email FROM customers", engine)
    products = pd.read_sql("SELECT code_barres FROM products", engine)
    marquer(df, ~df["email"].isin(customers["email"]), "client inconnu")
    marquer(df, ~df["code_barres"].isin(products["code_barres"]), "produit inconnu")

    # --- 5.8 : séparer et charger en delta
    valides, rejets = separer(df, "commandes.json", "numero_commande")
    valides = valides[["numero_commande", "email", "code_barres", "quantite", "statut", "date_commande"]].copy()
    valides["quantite"] = valides["quantite"].astype(int)
    inserees, mises_a_jour = upsert(engine, valides, "orders", ["numero_commande"])

    stats = {"source": "orders", "lues": lues, "rejetees": len(rejets),
             "inserees": inserees, "mises_a_jour": mises_a_jour}
    return stats, rejets








