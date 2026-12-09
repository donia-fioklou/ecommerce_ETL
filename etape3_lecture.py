import pandas as pd

# 1. Lecture des fichiers
commandes = pd.read_csv("data/commandes.csv")
clients = pd.read_excel("data/clients.xlsx", engine="openpyxl")
produits = pd.read_json("data/produits.json")

# 2. Affichage des lignes de chaque fichier
print("=== COMMANDES ===")
print(commandes)
print("\n=== CLIENTS ===")
print(clients)
print("\n=== PRODUITS ===")
print(produits)




