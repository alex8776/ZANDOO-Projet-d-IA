-- =========================================================
-- ZANDO — Schéma de base de données MySQL
-- Base partagée par les 3 microservices (client / vendeur / admin)
-- Charset utf8mb4 recommandé (émojis, accents, tous alphabets)
-- =========================================================

CREATE DATABASE IF NOT EXISTS zando_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE zando_db;

-- ---------------------------------------------------------
-- 1. UTILISATEURS
-- Une seule table pour les 3 rôles (client, vendeur, admin).
-- Simplifie l'auth centralisée : un seul point de vérité
-- pour l'émission des JWT, quel que soit le service appelant.
-- ---------------------------------------------------------
CREATE TABLE users (
    id              CHAR(36)      NOT NULL PRIMARY KEY DEFAULT (UUID()),
    email           VARCHAR(255)  NOT NULL UNIQUE,
    password_hash   VARCHAR(255)  NOT NULL,   -- hash bcrypt/argon2 (sel inclus dans le hash)
    role            ENUM('client', 'vendeur', 'admin') NOT NULL DEFAULT 'client',
    nom             VARCHAR(100)  NOT NULL,
    prenom          VARCHAR(100)  NOT NULL,
    telephone       VARCHAR(20)   NULL,
    adresse         VARCHAR(255)  NULL,
    ville           VARCHAR(100)  NULL,
    pays            VARCHAR(100)  NULL,
    avatar_url      VARCHAR(500)  NULL,
    is_active       BOOLEAN       NOT NULL DEFAULT TRUE,
    is_verified     BOOLEAN       NOT NULL DEFAULT FALSE,
    created_at      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_users_role (role),
    INDEX idx_users_email (email)
) ENGINE=InnoDB;

-- Jetons de rafraîchissement JWT (permet la révocation / déconnexion propre)
CREATE TABLE refresh_tokens (
    id              CHAR(36)      NOT NULL PRIMARY KEY DEFAULT (UUID()),
    user_id         CHAR(36)      NOT NULL,
    token_hash      VARCHAR(255)  NOT NULL,   -- on stocke un hash du token, jamais le token brut
    expires_at      DATETIME      NOT NULL,
    revoked         BOOLEAN       NOT NULL DEFAULT FALSE,
    created_at      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_refresh_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_refresh_user (user_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------
-- 2. BOUTIQUES (interface vendeur)
-- ---------------------------------------------------------
CREATE TABLE boutiques (
    id              CHAR(36)      NOT NULL PRIMARY KEY DEFAULT (UUID()),
    vendeur_id      CHAR(36)      NOT NULL,
    nom             VARCHAR(150)  NOT NULL,
    description     TEXT          NULL,
    logo_url        VARCHAR(500)  NULL,
    banniere_url    VARCHAR(500)  NULL,
    adresse         VARCHAR(255)  NULL,
    telephone       VARCHAR(20)   NULL,
    statut          ENUM('en_attente', 'active', 'suspendue') NOT NULL DEFAULT 'en_attente',
    solde           DECIMAL(14,2) NOT NULL DEFAULT 0.00,   -- solde disponible pour retrait
    commission_taux DECIMAL(5,2)  NOT NULL DEFAULT 10.00,  -- % prélevé par la plateforme
    created_at      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_boutique_vendeur FOREIGN KEY (vendeur_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_boutique_vendeur (vendeur_id),
    INDEX idx_boutique_statut (statut)
) ENGINE=InnoDB;

-- ---------------------------------------------------------
-- 3. CATÉGORIES & PRODUITS (interface client + vendeur)
-- ---------------------------------------------------------
CREATE TABLE categories (
    id              INT           NOT NULL AUTO_INCREMENT PRIMARY KEY,
    nom             VARCHAR(100)  NOT NULL,
    parent_id       INT           NULL,   -- sous-catégories

    CONSTRAINT fk_categorie_parent FOREIGN KEY (parent_id) REFERENCES categories(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE produits (
    id              CHAR(36)      NOT NULL PRIMARY KEY DEFAULT (UUID()),
    boutique_id     CHAR(36)      NOT NULL,
    categorie_id    INT           NULL,
    nom             VARCHAR(200)  NOT NULL,
    description     TEXT          NULL,
    prix            DECIMAL(12,2) NOT NULL,
    stock           INT           NOT NULL DEFAULT 0,
    statut          ENUM('brouillon', 'publie', 'rupture', 'archive') NOT NULL DEFAULT 'brouillon',
    created_at      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_produit_boutique FOREIGN KEY (boutique_id) REFERENCES boutiques(id) ON DELETE CASCADE,
    CONSTRAINT fk_produit_categorie FOREIGN KEY (categorie_id) REFERENCES categories(id) ON DELETE SET NULL,
    INDEX idx_produit_boutique (boutique_id),
    INDEX idx_produit_categorie (categorie_id),
    INDEX idx_produit_statut (statut),
    FULLTEXT INDEX ft_produit_recherche (nom, description)  -- pour la recherche marketplace
) ENGINE=InnoDB;

CREATE TABLE produit_images (
    id              INT           NOT NULL AUTO_INCREMENT PRIMARY KEY,
    produit_id      CHAR(36)      NOT NULL,
    url             VARCHAR(500)  NOT NULL,
    ordre           INT           NOT NULL DEFAULT 0,

    CONSTRAINT fk_image_produit FOREIGN KEY (produit_id) REFERENCES produits(id) ON DELETE CASCADE,
    INDEX idx_image_produit (produit_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------
-- 4. PANIER (interface client)
-- ---------------------------------------------------------
CREATE TABLE paniers (
    id              CHAR(36)      NOT NULL PRIMARY KEY DEFAULT (UUID()),
    client_id       CHAR(36)      NOT NULL UNIQUE,   -- un panier actif par client
    updated_at      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_panier_client FOREIGN KEY (client_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE panier_items (
    id              INT           NOT NULL AUTO_INCREMENT PRIMARY KEY,
    panier_id       CHAR(36)      NOT NULL,
    produit_id      CHAR(36)      NOT NULL,
    quantite        INT           NOT NULL DEFAULT 1,
    added_at        DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_item_panier FOREIGN KEY (panier_id) REFERENCES paniers(id) ON DELETE CASCADE,
    CONSTRAINT fk_item_produit FOREIGN KEY (produit_id) REFERENCES produits(id) ON DELETE CASCADE,
    UNIQUE KEY uq_panier_produit (panier_id, produit_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------
-- 5. COMMANDES (interface client + vendeur + admin)
-- ---------------------------------------------------------
CREATE TABLE commandes (
    id              CHAR(36)      NOT NULL PRIMARY KEY DEFAULT (UUID()),
    numero          VARCHAR(30)   NOT NULL UNIQUE,   -- ex: ZND-2026-000123
    client_id       CHAR(36)      NOT NULL,
    montant_total   DECIMAL(14,2) NOT NULL,
    adresse_livraison VARCHAR(255) NOT NULL,
    statut          ENUM('en_attente_paiement', 'payee', 'en_preparation', 'expediee', 'livree', 'annulee')
                    NOT NULL DEFAULT 'en_attente_paiement',
    created_at      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_commande_client FOREIGN KEY (client_id) REFERENCES users(id),
    INDEX idx_commande_client (client_id),
    INDEX idx_commande_statut (statut)
) ENGINE=InnoDB;

-- Une commande peut contenir des produits de plusieurs boutiques :
-- on garde une trace (boutique_id, prix_unitaire au moment de l'achat)
CREATE TABLE commande_items (
    id              INT           NOT NULL AUTO_INCREMENT PRIMARY KEY,
    commande_id     CHAR(36)      NOT NULL,
    produit_id      CHAR(36)      NOT NULL,
    boutique_id     CHAR(36)      NOT NULL,
    nom_produit     VARCHAR(200)  NOT NULL,   -- snapshot, au cas où le produit change/disparaît
    prix_unitaire   DECIMAL(12,2) NOT NULL,   -- snapshot du prix au moment de l'achat
    quantite        INT           NOT NULL,

    CONSTRAINT fk_ci_commande FOREIGN KEY (commande_id) REFERENCES commandes(id) ON DELETE CASCADE,
    CONSTRAINT fk_ci_produit FOREIGN KEY (produit_id) REFERENCES produits(id),
    CONSTRAINT fk_ci_boutique FOREIGN KEY (boutique_id) REFERENCES boutiques(id),
    INDEX idx_ci_commande (commande_id),
    INDEX idx_ci_boutique (boutique_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------
-- 6. PAIEMENTS & RETRAITS (intégration PawaPay)
-- ---------------------------------------------------------
CREATE TABLE paiements (
    id                      CHAR(36)      NOT NULL PRIMARY KEY DEFAULT (UUID()),
    commande_id             CHAR(36)      NULL,       -- rempli si type = achat
    type                    ENUM('achat', 'retrait') NOT NULL,
    montant                 DECIMAL(14,2) NOT NULL,
    devise                  VARCHAR(10)   NOT NULL DEFAULT 'XAF',
    pawapay_deposit_id      VARCHAR(100)  NULL,       -- depositId retourné par PawaPay (achats)
    pawapay_payout_id       VARCHAR(100)  NULL,       -- payoutId retourné par PawaPay (retraits)
    numero_telephone        VARCHAR(20)   NULL,       -- mobile money utilisé
    statut                  ENUM('en_attente', 'accepte', 'reussi', 'echoue') NOT NULL DEFAULT 'en_attente',
    raw_response             JSON          NULL,       -- réponse brute PawaPay pour audit/debug
    created_at              DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at              DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_paiement_commande FOREIGN KEY (commande_id) REFERENCES commandes(id),
    INDEX idx_paiement_type (type),
    INDEX idx_paiement_statut (statut)
) ENGINE=InnoDB;

-- Historique des retraits vendeur (référence vers paiements type='retrait')
CREATE TABLE retraits (
    id              CHAR(36)      NOT NULL PRIMARY KEY DEFAULT (UUID()),
    boutique_id     CHAR(36)      NOT NULL,
    paiement_id     CHAR(36)      NOT NULL,
    montant         DECIMAL(14,2) NOT NULL,
    statut          ENUM('en_attente', 'traite', 'echoue') NOT NULL DEFAULT 'en_attente',
    created_at      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_retrait_boutique FOREIGN KEY (boutique_id) REFERENCES boutiques(id) ON DELETE CASCADE,
    CONSTRAINT fk_retrait_paiement FOREIGN KEY (paiement_id) REFERENCES paiements(id),
    INDEX idx_retrait_boutique (boutique_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------
-- 7. CONFIGURATION PLATEFORME (interface admin)
-- Utile pour calculer GMV / bénéfice global sans coder les taux en dur.
-- ---------------------------------------------------------
CREATE TABLE platform_config (
    id                      INT           NOT NULL AUTO_INCREMENT PRIMARY KEY,
    commission_taux_defaut  DECIMAL(5,2)  NOT NULL DEFAULT 10.00,
    updated_at              DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

INSERT INTO platform_config (commission_taux_defaut) VALUES (10.00);
