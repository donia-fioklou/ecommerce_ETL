import pandas as pd
from tools import get_engine

def charger_donnees_brutes():
    engine = get_engine()

    # 1. Magasins (Excel -> raw.stores)
    pd.read_excel("data/magasins.xlsx", engine="openpyxl").to_sql(
        "stores", engine, schema="raw", if_exists="replace", index=False
    )

    # 2. Clients (CSV -> raw.customers)
    pd.read_csv("data/clients.csv").to_sql(
        "customers", engine, schema="raw", if_exists="replace", index=False
    )

    # 3. Produits A, B, C (bruts séparés -> raw.products_a, b, c)
    pd.read_csv("data/produits_fournisseur_a.csv", sep=";", dtype=str).to_sql(
        "products_a", engine, schema="raw", if_exists="replace", index=False
    )
    pd.read_json("data/produits_fournisseur_b.json", dtype=False, convert_dates=False).to_sql(
        "products_b", engine, schema="raw", if_exists="replace", index=False
    )
    pd.read_excel("data/produits_fournisseur_c.xlsx", engine="openpyxl", dtype=str).to_sql(
        "products_c", engine, schema="raw", if_exists="replace", index=False
    )

    # 4. Stock (CSV -> raw.stock)
    pd.read_csv("data/stock.csv", dtype=str).to_sql(
        "stock", engine, schema="raw", if_exists="replace", index=False
    )

    # 5. Commandes (JSON -> raw.orders)
    pd.read_json("data/commandes.json", dtype=False, convert_dates=False).to_sql(
        "orders", engine, schema="raw", if_exists="replace", index=False
    )

    # 6. Retours (CSV -> raw.returns)
    pd.read_csv("data/retours.csv", dtype=str).to_sql(
        "returns", engine, schema="raw", if_exists="replace", index=False
    )

    print("Chargement brut (EL) terminé dans le schéma raw.")

if __name__ == "__main__":
    charger_donnees_brutes()
