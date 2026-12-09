-- 1. Supprimer les tables de la veille
DROP TABLE IF EXISTS commandes, clients, produits CASCADE;

-- 2. Supprimer les tables de ce TP (pour pouvoir relancer le script)
DROP TABLE IF EXISTS orders_enriched, returns, orders, stock, customers, products, stores CASCADE;
DROP TABLE IF EXISTS ref_hours, ref_sizes_us_eu, ref_statuses CASCADE;

-- 3. Créer les nouvelles tables
CREATE TABLE stores (
    store_id         VARCHAR(10) PRIMARY KEY,
    nom_magasin      VARCHAR(100),
    adresse          VARCHAR(200),
    code_postal      VARCHAR(5),
    departement      VARCHAR(2),
    ville            VARCHAR(80),
    description      TEXT,
    heure_ouverture  INT,
    heure_fermeture  INT,
    jours_ouverture  VARCHAR(20),
    manager          VARCHAR(100),
    manager_adjoint  VARCHAR(100),
    responsable      VARCHAR(100),
    superficie_m2    INT,
    date_maj         DATE
);

CREATE TABLE products (
    code_barres     VARCHAR(13) PRIMARY KEY,
    libelle         VARCHAR(150),
    marque          VARCHAR(50),
    categorie       VARCHAR(20),
    taille_eu       INT,
    prix_catalogue  NUMERIC(8,2),
    en_remise       BOOLEAN,
    taux_remise     NUMERIC(5,2),
    prix_remise     NUMERIC(8,2),
    fournisseur     VARCHAR(1)
);

CREATE TABLE stock (
    store_id     VARCHAR(10),
    code_barres  VARCHAR(13),
    quantite     INT,
    date_maj     TIMESTAMP,
    PRIMARY KEY (store_id, code_barres)
);

CREATE TABLE customers (
    email           VARCHAR(150) PRIMARY KEY,
    client_id       VARCHAR(10),
    prenom          VARCHAR(80),
    nom             VARCHAR(80),
    date_naissance  DATE,
    age             INT,
    tranche_age     VARCHAR(15),
    date_maj        TIMESTAMP
);

CREATE TABLE orders (
    numero_commande  VARCHAR(250) PRIMARY KEY,
    email            VARCHAR(150),
    code_barres      VARCHAR(13),
    quantite         INT,
    statut           VARCHAR(20),
    date_commande    TIMESTAMPTZ
);

CREATE TABLE returns (
    id_retour        VARCHAR(15) PRIMARY KEY,
    numero_commande  VARCHAR(250),
    motif            VARCHAR(30),
    date_retour      TIMESTAMPTZ
);
