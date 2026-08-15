from core.db import get_conn, is_sqlite

DEFAULT_LANGUAGE = "en"
LANGUAGE_OPTIONS = [
    ("en", "English"),
    ("fr", "Français"),
]

DEFAULT_RESTAURANT_MODE = False

TRANSLATIONS = {
    "en": {
        "Home": "Home",
        "Cashier": "Cashier",
        "Reports": "Reports",
        "Stock": "Stock",
        "Bills": "Bills",
        "Tables": "Tables",
        "Loans": "Loans",
        "Settings": "Settings",
        "Log out": "Log out",
        "Refresh": "Refresh",
        "Start day": "Start day",
        "End shift": "End shift",
        "Shift started": "Shift started",
        "Shift ended": "Shift ended",
        "Language": "Language",
        "Logo": "Logo",
        "Company details": "Company details",
        "Company name": "Company name",
        "Fiscal ID": "Fiscal ID",
        "Save settings": "Save settings",
        "Select logo": "Select logo",
        "Remove logo": "Remove logo",
        "Today": "Today",
        "Week": "Week",
        "Shift": "Shift",
        "Sales": "Sales",
        "Revenue": "Revenue",
        "Avg basket": "Avg basket",
        "Tax": "Tax",
        "Recent sales": "Recent sales",
        "Recent bills": "Recent bills",
        "Inventory": "Inventory",
        "Current Order": "Current Order",
        "Clear all": "Clear all",
        "Pay Now": "Pay Now",
        "Sub Total": "Sub Total",
        "Amount due": "Amount due",
        "Cash": "Cash",
        "Card": "Card",
        "Confirm Payment": "Confirm Payment",
        "Cancel": "Cancel",
        "Search or scan barcode…  (F2)": "Search or scan barcode…  (F2)",
        "Product Catalog": "Product Catalog",
        "Choose Product": "Choose Product",
        "Sale #": "Sale #",
        "Bill #": "Bill #",
        "Product": "Product",
        "Date": "Date",
        "Cashier": "Cashier",
        "Method": "Method",
        "Total": "Total",
        "Qty:": "Qty:",
        "Sort by name": "Sort by name",
        "Current Order": "Current Order",
        "Clear all": "Clear all",
        "Total products": "Total products",
        "In stock": "In stock",
        "Low stock": "Low stock",
        "Out of stock": "Out of stock",
        "Products": "Products",
        "Product Management": "Product Management",
        "Search products…": "Search products…",
        "+ Add Product": "+ Add Product",
        "Edit": "Edit",
        "Delete": "Delete",
        "Delete product": "Delete product",
        "Add Product": "Add Product",
        "Edit Product": "Edit Product",
        "Add Category": "Add Category",
        "Create Category": "Create Category",
        "Select Category": "Select Category",
        "Category name": "Category name",
        "No category": "No category",
        "Choose image…": "Choose image…",
        "Remove": "Remove",
        "Generate": "Generate",
        "Name *": "Name *",
        "Barcode": "Barcode",
        "Price": "Price",
        "Purchase Price": "Purchase Price",
        "Supplier": "Supplier",
        "Stock": "Stock",
        "Unit": "Unit",
        "Category": "Category",
        "Save product": "Save product",
        "Could not save image:": "Could not save image:",
        "Error": "Error",
        "Saved": "Saved",
        "Settings updated.": "Settings updated.",
        "Day started": "Day started",
        "Shift start saved.": "Shift start saved.",
        "Restaurant Mode": "Restaurant Mode",
        "Enable Restaurant Mode": "Enable Restaurant Mode",
        "Tables": "Tables",
        "Categories": "Categories",
        "Analytics": "Analytics",
        "Restaurant Analytics": "Restaurant Analytics",
        "Food Categories": "Food Categories",
        "Table Map": "Table Map",
        "Restaurant mode enabled.": "Restaurant mode enabled.",
        "Restaurant mode disabled.": "Restaurant mode disabled.",
        "Export Data": "Export Data",
        "Import Data": "Import Data",
        "Export": "Export",
        "Import": "Import",
        "Backup file (*.posbak)": "Backup file (*.posbak)",
        "Export successful": "Export successful",
        "Import successful": "Import successful",
        "Data exported successfully.": "Data exported successfully.",
        "Data imported successfully.": "Data imported successfully.",
        "Select backup file to import": "Select backup file to import",
        "Choose export location": "Choose export location",
        "Export failed": "Export failed",
        "Import failed": "Import failed",
        "The selected file is not a valid POS backup archive.": "The selected file is not a valid POS backup archive.",
        "Unrecognised backup format.": "Unrecognised backup format.",
        "Export SQLite Database": "Export SQLite Database",
        "Import SQLite Database": "Import SQLite Database",
        "SQLite Database (*.db)": "SQLite Database (*.db)",
        "SQLite DB exported successfully.": "SQLite DB exported successfully.",
        "SQLite DB imported successfully.": "SQLite DB imported successfully.",
        "SQLite export failed": "SQLite export failed",
        "SQLite import failed": "SQLite import failed",
        "SQLite backup only available in SQLite mode.": "SQLite backup only available in SQLite mode.",
        "This will replace ALL data for ALL businesses!": "This will replace ALL data for ALL businesses!",
        "Suppliers": "Suppliers",
        "Supplier": "Supplier",
        "Add Supplier": "Add Supplier",
        "Edit Supplier": "Edit Supplier",
        "Supplier name": "Supplier name",
        "Telephone": "Telephone",
        "Address": "Address",
        "Email": "Email",
        "Create Supplier": "Create Supplier",
        "Initial Stock": "Initial Stock",
        "Sub Category": "Sub Category",
        "Sub Categories": "Sub Categories",
        "Add Sub Category": "Add Sub Category",
        "Sub Category name": "Sub Category name",
        "Filter": "Filter",
        "Filter by supplier": "Filter by supplier",
        "Filter by category": "Filter by category",
        "Min price": "Min price",
        "Max price": "Max price",
        "Min stock": "Min stock",
        "Max stock": "Max stock",
        "All": "All",
        "All suppliers": "All suppliers",
        "All categories": "All categories",
        "All Suppliers": "All Suppliers",
        "All Categories": "All Categories",
        "All Sub-Categories": "All Sub-Categories",
        "Sub-Categories": "Sub-Categories",
        "Filter by sub-category": "Filter by sub-category",
    },
    "fr": {
        "Home": "Accueil",
        "Cashier": "Caisse",
        "Reports": "Rapports",
        "Stock": "Stock",
        "Bills": "Factures",
        "Tables": "Tables",
        "Loans": "Prêts",
        "Settings": "Paramètres",
        "Log out": "Déconnexion",
        "Refresh": "Actualiser",
        "Start day": "Démarrer la journée",
        "End shift": "Terminer le service",
        "Shift started": "Service démarré",
        "Shift ended": "Service terminé",
        "Language": "Langue",
        "Logo": "Logo",
        "Company details": "Détails de l'entreprise",
        "Company name": "Nom de l'entreprise",
        "Fiscal ID": "Matricule fiscale",
        "Save settings": "Enregistrer",
        "Select logo": "Choisir un logo",
        "Remove logo": "Supprimer le logo",
        "Today": "Aujourd'hui",
        "Week": "Semaine",
        "Shift": "Service",
        "Sales": "Ventes",
        "Revenue": "Chiffre d'affaires",
        "Avg basket": "Panier moyen",
        "Tax": "Taxe",
        "Recent sales": "Ventes récentes",
        "Recent bills": "Factures récentes",
        "Inventory": "Inventaire",
        "Current Order": "Commande en cours",
        "Clear all": "Tout effacer",
        "Pay Now": "Payer",
        "Sub Total": "Sous-total",
        "Amount due": "Montant dû",
        "Cash": "Espèces",
        "Card": "Carte",
        "Confirm Payment": "Confirmer le paiement",
        "Cancel": "Annuler",
        "Search or scan barcode…  (F2)": "Rechercher ou scanner un code-barres…  (F2)",
        "Product Catalog": "Catalogue produits",
        "Choose Product": "Choisir un produit",
        "Sale #": "N° vente",
        "Bill #": "N° facture",
        "Product": "Produit",
        "Date": "Date",
        "Cashier": "Caissier",
        "Method": "Méthode",
        "Total": "Total",
        "Qty:": "Qté :",
        "Sort by name": "Trier par nom",
        "Current Order": "Commande en cours",
        "Clear all": "Tout effacer",
        "Total products": "Produits total",
        "In stock": "En stock",
        "Low stock": "Stock faible",
        "Out of stock": "Rupture de stock",
        "Products": "Produits",
        "Product Management": "Gestion des produits",
        "Search products…": "Rechercher des produits…",
        "+ Add Product": "+ Ajouter un produit",
        "Edit": "Modifier",
        "Delete": "Supprimer",
        "Delete product": "Supprimer le produit",
        "Add Product": "Ajouter un produit",
        "Edit Product": "Modifier le produit",
        "Add Category": "Ajouter une catégorie",
        "Create Category": "Créer une catégorie",
        "Select Category": "Sélectionner une catégorie",
        "Category name": "Nom de la catégorie",
        "No category": "Aucune catégorie",
        "Choose image…": "Choisir une image…",
        "Remove": "Retirer",
        "Generate": "Générer",
        "Name *": "Nom *",
        "Barcode": "Code-barres",
        "Price": "Prix",
        "Purchase Price": "Prix d'achat",
        "Supplier": "Fournisseur",
        "Stock": "Stock",
        "Unit": "Unité",
        "Category": "Catégorie",
        "Save product": "Enregistrer le produit",
        "Could not save image:": "Impossible d'enregistrer l'image :",
        "Error": "Erreur",
        "Saved": "Enregistré",
        "Settings updated.": "Paramètres mis à jour.",
        "Day started": "Journée démarrée",
        "Shift start saved.": "Début de service enregistré.",
        "Restaurant Mode": "Mode Restaurant",
        "Enable Restaurant Mode": "Activer le mode restaurant",
        "Tables": "Tables",
        "Categories": "Catégories",
        "Analytics": "Analytiques",
        "Restaurant Analytics": "Analytiques Restaurant",
        "Food Categories": "Catégories alimentaires",
        "Table Map": "Plan des tables",
        "Restaurant mode enabled.": "Mode restaurant activé.",
        "Restaurant mode disabled.": "Mode restaurant désactivé.",
        "Export Data": "Exporter les données",
        "Import Data": "Importer les données",
        "Export": "Exporter",
        "Import": "Importer",
        "Backup file (*.posbak)": "Fichier de sauvegarde (*.posbak)",
        "Export successful": "Exportation réussie",
        "Import successful": "Importation réussie",
        "Data exported successfully.": "Données exportées avec succès.",
        "Data imported successfully.": "Données importées avec succès.",
        "Select backup file to import": "Sélectionner le fichier de sauvegarde à importer",
        "Choose export location": "Choisir l'emplacement d'exportation",
        "Export failed": "Échec de l'exportation",
        "Import failed": "Échec de l'importation",
        "The selected file is not a valid POS backup archive.": "Le fichier sélectionné n'est pas une archive de sauvegarde POS valide.",
        "Unrecognised backup format.": "Format de sauvegarde non reconnu.",
        "Export SQLite Database": "Exporter la base SQLite",
        "Import SQLite Database": "Importer la base SQLite",
        "SQLite Database (*.db)": "Base SQLite (*.db)",
        "SQLite DB exported successfully.": "Base SQLite exportée avec succès.",
        "SQLite DB imported successfully.": "Base SQLite importée avec succès.",
        "SQLite export failed": "Échec de l'exportation SQLite",
        "SQLite import failed": "Échec de l'importation SQLite",
        "SQLite backup only available in SQLite mode.": "Sauvegarde SQLite disponible uniquement en mode SQLite.",
        "This will replace ALL data for ALL businesses!": "Cela remplacera TOUTES les données de TOUTES les entreprises !",
        "Suppliers": "Fournisseurs",
        "Supplier": "Fournisseur",
        "Add Supplier": "Ajouter un fournisseur",
        "Edit Supplier": "Modifier le fournisseur",
        "Supplier name": "Nom du fournisseur",
        "Telephone": "Téléphone",
        "Address": "Adresse",
        "Email": "E-mail",
        "Create Supplier": "Créer le fournisseur",
        "Initial Stock": "Stock initial",
        "Sub Category": "Sous-catégorie",
        "Sub Categories": "Sous-catégories",
        "Add Sub Category": "Ajouter une sous-catégorie",
        "Sub Category name": "Nom de la sous-catégorie",
        "Filter": "Filtrer",
        "Filter by supplier": "Filtrer par fournisseur",
        "Filter by category": "Filtrer par catégorie",
        "Min price": "Prix min",
        "Max price": "Prix max",
        "Min stock": "Stock min",
        "Max stock": "Stock max",
        "All": "Tous",
        "All suppliers": "Tous les fournisseurs",
        "All categories": "Toutes les catégories",
        "All Suppliers": "Tous les fournisseurs",
        "All Categories": "Toutes les catégories",
        "All Sub-Categories": "Toutes les sous-catégories",
        "Sub-Categories": "Sous-catégories",
        "Filter by sub-category": "Filtrer par sous-catégorie",
    },
}


def _ensure_schema():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS app_settings (
                    business_id INTEGER PRIMARY KEY,
                    company_name TEXT,
                    fiscal_id TEXT,
                    tax REAL NOT NULL DEFAULT 0,
                    language TEXT NOT NULL DEFAULT 'en',
                    logo_path TEXT,
                    day_started_at TIMESTAMP,
                    restaurant_mode INTEGER NOT NULL DEFAULT 0,
                    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(business_id) REFERENCES businesses(id) ON DELETE CASCADE
                )
            """)
            # Add columns if upgrading existing DB (check existing columns first)
            cur.execute("PRAGMA table_info('app_settings')")
            existing = {r[1] for r in cur.fetchall()}
            if 'company_name' not in existing:
                try:
                    cur.execute("ALTER TABLE app_settings ADD COLUMN company_name TEXT")
                except Exception:
                    pass
            if 'fiscal_id' not in existing:
                try:
                    cur.execute("ALTER TABLE app_settings ADD COLUMN fiscal_id TEXT")
                except Exception:
                    pass
            if 'tax' not in existing:
                try:
                    cur.execute("ALTER TABLE app_settings ADD COLUMN tax REAL NOT NULL DEFAULT 0")
                except Exception:
                    pass
            if 'restaurant_mode' not in existing:
                try:
                    cur.execute("ALTER TABLE app_settings ADD COLUMN restaurant_mode INTEGER NOT NULL DEFAULT 0")
                except Exception:
                    pass


def get_settings(business_id):
    _ensure_schema()
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT business_id, company_name, fiscal_id, tax, language, logo_path, day_started_at, restaurant_mode, updated_at
                FROM app_settings
                WHERE business_id = %s
                """,
                (business_id,),
            )
            row = cur.fetchone()
            if row:
                cols = [d[0] for d in cur.description]
                return dict(zip(cols, row))

            if is_sqlite():
                cur.execute(
                    """
                    INSERT OR IGNORE INTO app_settings (business_id, company_name, fiscal_id, tax, language)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (business_id, None, None, 0.0, DEFAULT_LANGUAGE),
                )
                cur.execute(
                    """
                    SELECT business_id, company_name, fiscal_id, tax, language, logo_path, day_started_at, restaurant_mode, updated_at
                    FROM app_settings
                    WHERE business_id = %s
                    """,
                    (business_id,),
                )
                row = cur.fetchone()
                cols = [d[0] for d in cur.description]
                return dict(zip(cols, row))

            cur.execute(
                """
                INSERT INTO app_settings (business_id, company_name, fiscal_id, tax, language)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING business_id, company_name, fiscal_id, tax, language, logo_path, day_started_at, restaurant_mode, updated_at
                """,
                (business_id, None, None, 0.0, DEFAULT_LANGUAGE),
            )
            cols = [d[0] for d in cur.description]
            return dict(zip(cols, cur.fetchone()))


def update_settings(business_id, **fields):
    _ensure_schema()
    allowed = {"company_name", "fiscal_id", "language", "logo_path", "day_started_at", "restaurant_mode", "tax"}
    values = {key: value for key, value in fields.items() if key in allowed}
    if not values:
        return False

    current = get_settings(business_id)
    current.update(values)

    with get_conn() as conn:
        with conn.cursor() as cur:
            if is_sqlite():
                cur.execute(
                    """
                    INSERT INTO app_settings (business_id, company_name, fiscal_id, tax, language, logo_path, day_started_at, restaurant_mode, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                    ON CONFLICT(business_id) DO UPDATE SET
                        company_name = excluded.company_name,
                        fiscal_id = excluded.fiscal_id,
                        tax = excluded.tax,
                        language = excluded.language,
                        logo_path = excluded.logo_path,
                        day_started_at = excluded.day_started_at,
                        restaurant_mode = excluded.restaurant_mode,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (
                        business_id,
                        current.get("company_name"),
                        current.get("fiscal_id"),
                        float(current.get("tax") or 0.0),
                        current.get("language") or DEFAULT_LANGUAGE,
                        current.get("logo_path"),
                        current.get("day_started_at"),
                        1 if current.get("restaurant_mode") else 0,
                    ),
                )
            else:
                cur.execute(
                    """
                    INSERT INTO app_settings (business_id, company_name, fiscal_id, tax, language, logo_path, day_started_at, restaurant_mode, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
                    ON CONFLICT (business_id) DO UPDATE SET
                        company_name = EXCLUDED.company_name,
                        fiscal_id = EXCLUDED.fiscal_id,
                        tax = EXCLUDED.tax,
                        language = EXCLUDED.language,
                        logo_path = EXCLUDED.logo_path,
                        day_started_at = EXCLUDED.day_started_at,
                        restaurant_mode = EXCLUDED.restaurant_mode,
                        updated_at = NOW()
                    """,
                    (
                        business_id,
                        current.get("company_name"),
                        current.get("fiscal_id"),
                        float(current.get("tax") or 0.0),
                        current.get("language") or DEFAULT_LANGUAGE,
                        current.get("logo_path"),
                        current.get("day_started_at"),
                        bool(current.get("restaurant_mode")),
                    ),
                )
    return True


def get_language(business_id):
    return (get_settings(business_id).get("language") or DEFAULT_LANGUAGE).lower()


def get_logo_path(business_id):
    return get_settings(business_id).get("logo_path")


def get_company_name(business_id):
    settings = get_settings(business_id)
    value = (settings.get("company_name") or get_business_name(business_id) or "").strip()
    return value


def get_fiscal_id(business_id):
    return (get_settings(business_id).get("fiscal_id") or "").strip()


def get_tax(business_id):
    try:
        return float(get_settings(business_id).get("tax", 0.0) or 0.0)
    except Exception:
        return 0.0


def set_tax(business_id, tax):
    try:
        update_settings(business_id, tax=float(tax))
        return True
    except Exception:
        return False


def get_day_started_at(business_id):
    return get_settings(business_id).get("day_started_at")


def start_day(business_id):
    from datetime import datetime

    now = datetime.now()
    update_settings(business_id, day_started_at=now)
    return now


def end_shift(business_id):
    update_settings(business_id, day_started_at=None)
    return None


def set_language(business_id, language):
    language = (language or DEFAULT_LANGUAGE).lower()
    update_settings(business_id, language=language)


def set_logo_path(business_id, logo_path):
    update_settings(business_id, logo_path=logo_path)


def set_company_name(business_id, company_name):
    update_settings(business_id, company_name=company_name)


def set_fiscal_id(business_id, fiscal_id):
    update_settings(business_id, fiscal_id=fiscal_id)


def clear_logo_path(business_id):
    update_settings(business_id, logo_path=None)


def get_business_name(business_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT name FROM businesses WHERE id = %s", (business_id,))
            row = cur.fetchone()
            return row[0] if row else None


def get_restaurant_mode(business_id):
    return bool(get_settings(business_id).get("restaurant_mode", False))


def set_restaurant_mode(business_id, enabled):
    """Enable/disable restaurant mode. Runs DB migration on first enable."""
    if enabled:
        from modules.restaurant.db import run_migration
        run_migration()
    update_settings(business_id, restaurant_mode=enabled)


def tr(key, business_id=None, language=None):
    lang = (language or (get_language(business_id) if business_id is not None else DEFAULT_LANGUAGE)).lower()
    return TRANSLATIONS.get(lang, TRANSLATIONS[DEFAULT_LANGUAGE]).get(key, key)


def export_data(business_id, file_path):
    """Export all business data to a .posbak file."""
    from core.data_transfer import export_business_data
    return export_business_data(business_id, file_path)


def import_data(business_id, file_path):
    """Import business data from a .posbak file."""
    from core.data_transfer import import_business_data
    return import_business_data(business_id, file_path)


def export_sqlite_db(file_path):
    """Export the raw SQLite database file."""
    from core.data_transfer import export_sqlite_db as _export_sqlite_db
    return _export_sqlite_db(file_path)


def import_sqlite_db(file_path):
    """Import a raw SQLite database file."""
    from core.data_transfer import import_sqlite_db as _import_sqlite_db
    return _import_sqlite_db(file_path)
