import pandas as pd

commandes = pd.read_csv("data/commandes.csv")
clients = pd.read_excel("data/clients.xlsx", engine="openpyxl")
produits = pd.read_json("data/produits.json")

# On garde le nombre de lignes lues, utile pour le bilan final
nb_lus = {"clients": len(clients), "commandes": len(commandes), "produits": len(produits)}



###############################
# netoiyage des données clients
###############################

# On normalise l'e-mail AVANT de chercher les doublons (espaces, majuscules)
clients["email"] = clients["email"].str.strip().str.lower()

# 1. Identifier les doublons sur l'e-mail (on ignore les e-mails vides)
a_un_email = clients["email"].notna()
est_doublon = a_un_email & clients.duplicated(subset="email", keep="first")
print("Doublons e-mail :\n", clients[est_doublon])

# 2. Identifier les clients sans e-mail
print("Clients sans e-mail :\n", clients[~a_un_email])

# 3. Supprimer les doublons en gardant le premier enregistrement
clients_rejetes = clients[est_doublon].assign(motif_rejet="doublon e-mail")
clients = clients[~est_doublon].copy()

# 4. Conserver les clients sans e-mail, mais les signaler
clients["email_manquant"] = clients["email"].isna()

# 5. Uniformiser les noms de villes
clients["city"] = clients["city"].str.strip().str.title()
print(clients["city"].value_counts())

# 6. Vérifier l'unicité de l'identifiant client
print("customer_id unique ?", clients["customer_id"].is_unique)


################################
# nettoyage des données commandes
################################

# 1. Vérifier le type de la colonne amount
print("Type de amount :", commandes["amount"].dtype)  # texte, car "abc" et "45,90"

# 2. Convertir en valeurs numériques (virgule -> point, texte illisible -> NaN)
commandes["amount"] = commandes["amount"].str.replace(",", ".", regex=False)
commandes["amount"] = pd.to_numeric(commandes["amount"], errors="coerce")
commandes["order_date"] = pd.to_datetime(commandes["order_date"])

# 3. Commandes sans montant
print("Sans montant :\n", commandes[commandes["amount"].isna()])

# 4. Montants négatifs
print("Montants négatifs :\n", commandes[commandes["amount"] < 0])

# 5. Commandes dont le client n'existe pas (on compare aux clients nettoyés)
print("Clients inexistants :\n", commandes[~commandes["customer_id"].isin(clients["customer_id"])])

# 6. Séparer valides / rejetées, avec le motif du rejet
commandes["motif_rejet"] = ""
commandes.loc[commandes["amount"].isna(), "motif_rejet"] = "montant manquant ou illisible"
commandes.loc[commandes["amount"] < 0, "motif_rejet"] = "montant negatif"
commandes.loc[~commandes["customer_id"].isin(clients["customer_id"]), "motif_rejet"] = "client inexistant"
commandes.loc[commandes.duplicated(subset="order_id", keep="first"), "motif_rejet"] = "doublon order_id"

commandes_valides = commandes[commandes["motif_rejet"] == ""].drop(columns="motif_rejet")
commandes_rejetees = commandes[commandes["motif_rejet"] != ""]
print("Valides :", len(commandes_valides), "| Rejetées :", len(commandes_rejetees))
print(commandes_rejetees)


#####################################
# transformer et enrichir les données
######################################

# 5. (à faire en premier) Associer les infos clients aux commandes
commandes_enrichies = commandes_valides.merge(clients, on="customer_id", how="left")
print(commandes_enrichies)

# 1, 2, 3. Nombre de commandes, total dépensé, panier moyen par client
stats_clients = commandes_valides.groupby("customer_id").agg(
    nb_commandes=("order_id", "count"),
    total_depense=("amount", "sum"),
    panier_moyen=("amount", "mean"),
).round(2)
print(stats_clients)

# 4. Chiffre d'affaires par ville
ca_par_ville = commandes_enrichies.groupby("city")["amount"].sum().round(2)
print(ca_par_ville)


##################################
# Transformer les données produits
##################################

# 1. Vérifier que les prix sont numériques
print("Type de price :", produits["price"].dtype)  # object : il y a du texte
prix_numeriques = pd.to_numeric(produits["price"], errors="coerce")
print("Prix illisibles :\n", produits[prix_numeriques.isna() & produits["price"].notna()])
produits["price"] = prix_numeriques

# 2. Prix manquants
print("Prix manquants :\n", produits[produits["price"].isna()])

# 3. Prix négatifs
print("Prix négatifs :\n", produits[produits["price"] < 0])

# 4 et 5. Prix TTC (TVA 20 %)
produits["price_with_tax"] = (produits["price"] * 1.20).round(2)

# Séparer valides / rejetés (règle métier : prix renseigné et >= 0, product_id unique)
produits["motif_rejet"] = ""
produits.loc[produits["price"].isna(), "motif_rejet"] = "prix manquant ou illisible"
produits.loc[produits["price"] < 0, "motif_rejet"] = "prix negatif"
produits.loc[produits.duplicated(subset="product_id", keep="first"), "motif_rejet"] = "doublon product_id"

produits_valides = produits[produits["motif_rejet"] == ""].drop(columns="motif_rejet")
produits_rejetes = produits[produits["motif_rejet"] != ""]
print(produits_valides)
print(produits_valides["price"].describe())


###########
# Chargement des données dans la base PostgreSQL
############

from sqlalchemy import create_engine, text

# Adaptez le mot de passe à celui choisi lors de l'installation
engine = create_engine("postgresql+psycopg2://postgres:12345678@localhost:5433/ecommerce_etl")

## Création des tables dans la base de données
SQL_TABLES = """
DROP TABLE IF EXISTS commandes;
DROP TABLE IF EXISTS produits;
DROP TABLE IF EXISTS clients;

CREATE TABLE clients (
    customer_id     VARCHAR(10) PRIMARY KEY,
    first_name      VARCHAR(50),
    last_name       VARCHAR(50),
    email           VARCHAR(100),
    city            VARCHAR(50),
    email_manquant  BOOLEAN NOT NULL
);

CREATE TABLE produits (
    product_id      VARCHAR(10) PRIMARY KEY,
    name            VARCHAR(100),
    category        VARCHAR(50),
    price           NUMERIC(10,2) NOT NULL,
    price_with_tax  NUMERIC(10,2) NOT NULL
);

CREATE TABLE commandes (
    order_id     VARCHAR(10) PRIMARY KEY,
    customer_id  VARCHAR(10) NOT NULL REFERENCES clients(customer_id),
    product_id   VARCHAR(10) REFERENCES produits(product_id),
    order_date   DATE,
    amount       NUMERIC(10,2) NOT NULL,
    status       VARCHAR(20)
);
"""

with engine.begin() as conn:  # begin() = validation automatique (commit)
    conn.execute(text(SQL_TABLES))
print("Tables créées")





clients.to_sql("clients", engine, if_exists="append", index=False)
produits_valides.to_sql("produits", engine, if_exists="append", index=False)
commandes_valides.to_sql("commandes", engine, if_exists="append", index=False)
print("Données chargées")


#####
# Reuete Analytique
#####


requetes = {
    "Nombre de lignes par table": """
        SELECT 'clients' AS table_name, COUNT(*) AS nb FROM clients
        UNION ALL SELECT 'commandes', COUNT(*) FROM commandes
        UNION ALL SELECT 'produits', COUNT(*) FROM produits
    """,
    "Aperçu des commandes avec le client": """
        SELECT o.order_id, o.order_date, o.amount, c.first_name, c.last_name, c.city
        FROM commandes o JOIN clients c ON c.customer_id = o.customer_id
        ORDER BY o.order_id
    """,
    "Chiffre d'affaires par ville": """
        SELECT c.city, COUNT(*) AS nb_commandes, SUM(o.amount) AS chiffre_affaires
        FROM commandes o JOIN clients c ON c.customer_id = o.customer_id
        GROUP BY c.city ORDER BY chiffre_affaires DESC
    """,
    "Panier moyen par client": """
        SELECT customer_id, COUNT(*) AS nb_commandes, ROUND(AVG(amount), 2) AS panier_moyen
        FROM commandes GROUP BY customer_id ORDER BY panier_moyen DESC
    """,
    "Clients sans e-mail": """
        SELECT customer_id, first_name, last_name FROM clients WHERE email_manquant
    """,
    "Clients sans commande": """
        SELECT c.customer_id, c.first_name, c.last_name
        FROM clients c LEFT JOIN commandes o ON o.customer_id = c.customer_id
        WHERE o.order_id IS NULL
    """,
    "Produits les plus vendus": """
        SELECT p.name, COUNT(*) AS nb_ventes, SUM(o.amount) AS ca
        FROM commandes o JOIN produits p ON p.product_id = o.product_id
        GROUP BY p.name ORDER BY nb_ventes DESC
    """,
}

for titre, sql in requetes.items():
    print(f"\n--- {titre} ---")
    print(pd.read_sql(text(sql), engine))





# =====================================================
# 6.1 - Contrôles qualité : chaque requête compte les anomalies (attendu = 0)
# =====================================================
import os

controles = {
    "Identifiants clients uniques": """
        SELECT COUNT(*) FROM (
            SELECT customer_id FROM clients GROUP BY customer_id HAVING COUNT(*) > 1
        ) t""",
    "Identifiants commandes uniques": """
        SELECT COUNT(*) FROM (
            SELECT order_id FROM commandes GROUP BY order_id HAVING COUNT(*) > 1
        ) t""",
    "Montants commandes sans NULL ni négatif": """
        SELECT COUNT(*) FROM commandes WHERE amount IS NULL OR amount < 0""",
    "Clients des commandes existants": """
        SELECT COUNT(*) FROM commandes o
        LEFT JOIN clients c ON c.customer_id = o.customer_id
        WHERE c.customer_id IS NULL""",
    "Prix produits positifs ou nuls": """
        SELECT COUNT(*) FROM produits WHERE price IS NULL OR price < 0""",
}

resultats = []
for nom, sql in controles.items():
    nb_anomalies = int(pd.read_sql(text(sql), engine).iloc[0, 0])
    resultats.append({"controle": nom, "anomalies": nb_anomalies,
                      "resultat": "OK" if nb_anomalies == 0 else "KO"})

# Cohérence entre les données validées (DataFrames) et les données en base
attendu = {"clients": clients, "commandes": commandes_valides, "produits": produits_valides}
for table, df in attendu.items():
    nb_base = int(pd.read_sql(text(f"SELECT COUNT(*) FROM {table}"), engine).iloc[0, 0])
    resultats.append({"controle": f"Données chargées : {table} ({len(df)} attendues)",
                      "anomalies": abs(nb_base - len(df)),
                      "resultat": "OK" if nb_base == len(df) else "KO"})

ca_base = pd.read_sql(text("SELECT COALESCE(SUM(amount), 0) FROM commandes"), engine).iloc[0, 0]
ecart_ca = abs(float(ca_base) - commandes_valides["amount"].sum())
resultats.append({"controle": "Données chargées : chiffre d'affaires identique",
                  "anomalies": 0 if ecart_ca < 0.01 else 1,
                  "resultat": "OK" if ecart_ca < 0.01 else "KO"})

print("\n=== CONTROLES QUALITE ===")
print(pd.DataFrame(resultats).to_string(index=False))


####
# bilan rejets
####

nb_rejetes = {"clients": len(clients_rejetes),
              "commandes": len(commandes_rejetees),
              "produits": len(produits_rejetes)}

bilan = pd.DataFrame({
    "lignes_lues": nb_lus,
    "lignes_rejetees": nb_rejetes,
    "lignes_chargees": {"clients": len(clients), "commandes": len(commandes_valides),
                        "produits": len(produits_valides)},
})
bilan["taux_rejet_%"] = (bilan["lignes_rejetees"] / bilan["lignes_lues"] * 100).round(1)
print("\n=== BILAN DU TRAITEMENT ===")
print(bilan)

# Détail des rejets par motif
rejets = pd.concat([
    clients_rejetes.assign(source="clients")[["source", "customer_id", "motif_rejet"]]
        .rename(columns={"customer_id": "id"}),
    commandes_rejetees.assign(source="commandes")[["source", "order_id", "motif_rejet"]]
        .rename(columns={"order_id": "id"}),
    produits_rejetes.assign(source="produits")[["source", "product_id", "motif_rejet"]]
        .rename(columns={"product_id": "id"}),
])
print("\n=== REJETS PAR MOTIF ===")
print(rejets.groupby(["source", "motif_rejet"]).size().reset_index(name="nb"))

# Sauvegarde pour traçabilité
os.makedirs("rejets", exist_ok=True)
rejets.to_csv("rejets/rejets.csv", index=False)
bilan.to_csv("rejets/bilan.csv")







