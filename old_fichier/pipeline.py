import time
from datetime import datetime

import pandas as pd

from tools import get_engine
from module_stores import traiter_magasins
from module_customers import traiter_clients
from module_products import traiter_produits,traiter_produits_complet          # bonus : traiter_produits_complet
from module_stock import traiter_stock
from module_orders import traiter_commandes
from module_returns import traiter_retours
from tend_analytics import construire_enrichie

# --- 8.1 : l'ordre compte (magasins, produits, clients avant stock, commandes, retours)
ETAPES = [traiter_magasins, traiter_produits_complet, traiter_clients,
          traiter_stock, traiter_commandes, traiter_retours]


def lancer_pipeline():
    engine = get_engine()
    debut = time.time()
    statut, stats_all, rejets_all = "success", [], []

    # --- 8.2 : exécuter chaque étape, sans s'arrêter à la première erreur
    for etape in ETAPES:
        try:
            stats, rejets = etape(engine)
            stats_all.append(stats)
            rejets_all.append(rejets)
        except Exception as erreur:
            statut = "failed"
            stats_all.append({"source": etape.__name__, "lues": 0, "rejetees": 0, "inserees": 0,
                              "mises_a_jour": 0, "erreur": str(erreur)[:100]})
    if statut == "success":
        construire_enrichie(engine)

    # --- 8.3 : fichier de rejets
    if rejets_all:
        pd.concat(rejets_all).to_csv("rejects.csv", index=False, encoding="utf-8")

    # --- 8.4 : fichier de log
    duree = round(time.time() - debut, 1)
    lues = sum(s["lues"] for s in stats_all)
    inserees = sum(s["inserees"] for s in stats_all)
    with open("pipeline_log.txt", "a", encoding="utf-8") as log:
        log.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} | {statut} | durée {duree}s | "
                  f"lignes lues {lues} | lignes insérées {inserees}\n")
        for s in stats_all:
            log.write(f"    {s['source']}: lues {s['lues']}, rejetées {s['rejetees']}, "
                      f"insérées {s['inserees']}, mises à jour {s['mises_a_jour']}\n")
    print(statut, duree, "s")


if __name__ == "__main__":
    lancer_pipeline()
