
from sqlalchemy import text
from tools import get_engine
import pandas as pd

# --- 7.1 : table enrichie (une ligne par commande, prête pour le dashboard)
SQL_ENRICHIE = """
DROP TABLE IF EXISTS orders_enriched;
CREATE TABLE orders_enriched AS
SELECT c.numero_commande,
       c.date_commande,
       (c.date_commande AT TIME ZONE 'Europe/Paris')::date AS jour,
       cl.tranche_age,
       p.code_barres, p.libelle, p.categorie, p.taille_eu,
       c.quantite, c.statut,
       (c.statut = 'annulée') AS est_annulee,
       EXISTS (SELECT 1 FROM returns r WHERE r.numero_commande = c.numero_commande) AS est_retournee
FROM orders c
JOIN customers cl ON cl.email = c.email
JOIN products p ON p.code_barres = c.code_barres;
"""

# --- 7.2 : les 4 indicateurs du dashboard
KPI = {
    "orders_today": """
        SELECT COUNT(*) AS nb_commandes FROM orders_enriched
        WHERE jour = DATE '2025-03-10' AND NOT est_annulee AND NOT est_retournee""",
    "top5_by_age_group": """
        SELECT * FROM (
          SELECT tranche_age, libelle, SUM(quantite) AS qte,
                 ROW_NUMBER() OVER (PARTITION BY tranche_age ORDER BY SUM(quantite) DESC, libelle) AS rang
          FROM orders_enriched
          WHERE NOT est_annulee AND tranche_age IN ('20-30', '30-45', '45+')
          GROUP BY tranche_age, libelle) t
        WHERE rang <= 5 ORDER BY tranche_age, rang""",
    "most_returned_products": """
        SELECT libelle, COUNT(*) AS nb_retours FROM orders_enriched
        WHERE est_retournee GROUP BY libelle ORDER BY nb_retours DESC, libelle LIMIT 5""",
    "top2_sizes": """
        SELECT * FROM (
          SELECT categorie, taille_eu, SUM(quantite) AS qte,
                 ROW_NUMBER() OVER (PARTITION BY categorie ORDER BY SUM(quantite) DESC, taille_eu) AS rang
          FROM orders_enriched
          WHERE NOT est_annulee AND taille_eu IS NOT NULL
          GROUP BY categorie, taille_eu) t
        WHERE rang <= 2 ORDER BY categorie, rang""",
}


def construire_enrichie(engine):
    with engine.begin() as conn:
        for requete in SQL_ENRICHIE.split(";"):
            if requete.strip():
                conn.execute(text(requete))
        return conn.execute(text("SELECT COUNT(*) FROM orders_enriched")).scalar()


if __name__ == "__main__":
    engine = get_engine()
    print("lignes enrichies :", construire_enrichie(engine))
    for nom, sql in KPI.items():
        print("\n==", nom)
        print(pd.read_sql(sql, engine).to_string(index=False))
