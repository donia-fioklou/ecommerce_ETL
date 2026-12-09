import pandas as pd

from tools import get_engine, marquer, separer, upsert

COLONNES = ["code_barres", "libelle", "marque", "categorie", "taille_eu", "prix_catalogue",
            "en_remise", "taux_remise", "prix_remise", "fournisseur"]


def lire_fournisseur_a():
    # --- 3.1 : lire le fichier (tout en texte pour ne rien casser)
    df = pd.read_csv("data/produits_fournisseur_a.csv", sep=";", dtype=str)
    df["raison_rejet"] = ""

    # --- 3.2 : nettoyer les textes
    df["code_barres"] = df["code_barres"].str.strip()
    df["libelle"] = df["libelle"].str.strip().str.lower().str.capitalize()
    df["categorie"] = df["categorie"].str.strip().str.lower()
    marquer(df, df["libelle"].isna(), "libellé manquant")

    # --- 3.3 : code-barres (exactement 13 chiffres)
    code_ok = df["code_barres"].str.fullmatch(r"\d{13}").fillna(False).astype(bool)
    marquer(df, ~code_ok, "code-barres invalide")

    # --- 3.4 : prix (virgule ou point)
    df["prix_catalogue"] = pd.to_numeric(df["prix"].str.replace(",", ".", regex=False), errors="coerce")
    marquer(df, df["prix_catalogue"].isna() | (df["prix_catalogue"] <= 0), "prix invalide")

    # --- 3.5 : remise (oui/non + taux "30%")
    df["en_remise"] = df["remise"].str.strip().str.lower().map({"oui": True, "non": False})
    taux_brut = df["taux_remise"].str.replace("%", "", regex=False).str.strip()
    df["taux_remise"] = pd.to_numeric(taux_brut, errors="coerce")
    taux_invalide = (taux_brut.notna() & df["taux_remise"].isna()) | (df["taux_remise"] < 0) | (df["taux_remise"] > 80)
    marquer(df, taux_invalide, "taux de remise invalide")
    df["prix_remise"] = (df["prix_catalogue"] * (1 - df["taux_remise"] / 100)).round(2)

    # --- 3.6 : taille EU (les accessoires n'ont pas de taille)
    df["taille_eu"] = pd.to_numeric(df["taille"], errors="coerce")
    marquer(df, df["taille_eu"].isna() & (df["categorie"] != "accessoires"), "taille invalide")

    # --- 3.7 : doublons dans le fichier (on garde la première ligne)
    marquer(df, df.duplicated("code_barres", keep="first"), "doublon dans le fichier")
    df["fournisseur"] = "A"
    return df

def traiter_produits(engine):
    # --- 3.8 : séparer lignes valides et lignes rejetées
    df = lire_fournisseur_a()
    lues = len(df)
    valides, rejets = separer(df, "produits_fournisseur_a.csv", "code_barres")

    # --- 3.9 : charger en delta
    valides = valides[COLONNES].copy()
    valides["taille_eu"] = valides["taille_eu"].astype("Int64")
    valides["en_remise"] = valides["en_remise"].astype(bool)
    inserees, mises_a_jour = upsert(engine, valides, "products", ["code_barres"])

    stats = {"source": "products", "lues": lues, "rejetees": len(rejets),
             "inserees": inserees, "mises_a_jour": mises_a_jour}
    return stats, rejets


def lire_fournisseur_b():
    # --- B.1 : lire le JSON et renommer les colonnes
    df = pd.read_json("data/produits_fournisseur_b.json", dtype=False, convert_dates=False)
    df = df.rename(columns={"ean": "code_barres", "name": "libelle", "category": "categorie"})
    df["raison_rejet"] = ""

    # --- B.2 : textes (libellé, catégorie sans accent -> avec accent)
    df["code_barres"] = df["code_barres"].str.strip()
    df["libelle"] = df["libelle"].str.strip().str.lower().str.capitalize()
    df["categorie"] = df["categorie"].str.strip().str.lower().replace({"vetements": "vêtements"})
    marquer(df, df["libelle"].fillna("") == "", "libellé manquant")
    code_ok = df["code_barres"].str.fullmatch(r"\d{13}").fillna(False).astype(bool)
    marquer(df, ~code_ok, "code-barres invalide")

    # --- B.3 : prix et remise dans la même colonne ("139€ (-20%)")
    prix_texte = df["price"].astype(str)
    montant = prix_texte.str.extract(r"(-?\d+[.,]?\d*)", expand=False).str.replace(",", ".", regex=False)
    df["prix_catalogue"] = pd.to_numeric(montant, errors="coerce")
    df["taux_remise"] = pd.to_numeric(prix_texte.str.extract(r"\(-(\d+)%\)", expand=False), errors="coerce")
    df["prix_remise"] = (df["prix_catalogue"] * (1 - df["taux_remise"] / 100)).round(2)
    df["en_remise"] = df["on_sale"].astype(bool)
    marquer(df, df["prix_catalogue"].isna() | (df["prix_catalogue"] <= 0), "prix invalide")

    # --- B.4 : taille, doublons, colonnes manquantes
    df["taille_eu"] = pd.to_numeric(df["size_eu"], errors="coerce")
    marquer(df, df["taille_eu"].isna() & (df["categorie"] != "accessoires"), "taille invalide")
    marquer(df, df.duplicated("code_barres", keep="first"), "doublon dans le fichier")
    df["marque"] = None          # ce fournisseur ne transmet pas la marque
    df["fournisseur"] = "B"
    return df

def lire_fournisseur_c():
    # --- C.1 : lire le fichier Excel et renommer les colonnes
    df = pd.read_excel("data/produits_fournisseur_c.xlsx", engine="openpyxl", dtype=str)
    df = df.rename(columns={"EAN": "code_barres", "Désignation": "libelle", "Marque": "marque",
                            "Famille": "categorie", "Taille US": "taille_us", "PVC": "prix", "Promo": "promo"})
    df["raison_rejet"] = ""
    df["code_barres"] = df["code_barres"].str.strip()
    df["libelle"] = df["libelle"].str.strip().str.lower().str.capitalize()
    df["categorie"] = df["categorie"].str.strip().str.lower()
    marquer(df, df["libelle"].isna(), "libellé manquant")
    code_ok = df["code_barres"].str.fullmatch(r"\d{13}").fillna(False).astype(bool)
    marquer(df, ~code_ok, "code-barres invalide")

    # --- C.2 : prix, promo (1/0), pas de taux de remise
    df["prix_catalogue"] = pd.to_numeric(df["prix"].str.replace(",", ".", regex=False), errors="coerce")
    marquer(df, df["prix_catalogue"].isna() | (df["prix_catalogue"] <= 0), "prix invalide")
    df["en_remise"] = df["promo"] == "1"
    df["taux_remise"] = None
    df["prix_remise"] = None

    # --- C.3 : tailles US -> UE avec une table de mapping
    ref_tailles = pd.DataFrame({
        "categorie": ["chaussures"] * 12 + ["vêtements"] * 8,
        "taille_us": list(range(3, 15)) + list(range(2, 18, 2)),
        "taille_eu": list(range(36, 48)) + list(range(34, 50, 2)),
    })
    ref_tailles.to_sql("ref_sizes_us_eu", get_engine(), if_exists="replace", index=False)
    df["taille_us"] = pd.to_numeric(df["taille_us"].str.extract(r"(\d+)", expand=False))
    df = df.merge(ref_tailles, on=["categorie", "taille_us"], how="left")
    marquer(df, df["taille_eu"].isna() & (df["categorie"] != "accessoires"), "taille US inconnue")

    # --- C.4 : doublons
    marquer(df, df.duplicated("code_barres", keep="first"), "doublon dans le fichier")
    df["fournisseur"] = "C"
    return df
def consolider(a, b, c):
    # --- B.5 : regrouper les 3 fournisseurs, une ligne par code-barres
    tous = pd.concat([a, b, c], ignore_index=True)
    valides = tous[tous["raison_rejet"] == ""].copy()
    # règle métier : si les tailles diffèrent entre fournisseurs, on garde la plus grande
    valides["taille_eu"] = valides.groupby("code_barres")["taille_eu"].transform("max")
    # pour le reste : fournisseur prioritaire A, puis B, puis C
    valides = valides.sort_values("fournisseur").drop_duplicates("code_barres", keep="first")
    return tous, valides


def traiter_produits_complet(engine):
    # --- B.6 : traiter les 3 fournisseurs, rejeter, charger
    a, b, c = lire_fournisseur_a(), lire_fournisseur_b(), lire_fournisseur_c()
    tous, valides = consolider(a, b, c)
    rejets = pd.concat([
        separer(a, "produits_fournisseur_a.csv", "code_barres")[1],
        separer(b, "produits_fournisseur_b.json", "code_barres")[1],
        separer(c, "produits_fournisseur_c.xlsx", "code_barres")[1],
    ])
    valides = valides[COLONNES].copy()
    valides["taille_eu"] = valides["taille_eu"].astype("Int64")
    valides["en_remise"] = valides["en_remise"].astype(bool)
    inserees, mises_a_jour = upsert(engine, valides, "products", ["code_barres"])
    stats = {"source": "products", "lues": len(tous), "rejetees": len(rejets),
             "inserees": inserees, "mises_a_jour": mises_a_jour}
    return stats, rejets










