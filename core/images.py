import os
import shutil
import uuid

# All product images live under <project_root>/assets/products
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(PROJECT_ROOT, "assets", "products")
LOGOS_DIR = os.path.join(PROJECT_ROOT, "assets", "logos")


def ensure_assets_dir():
    os.makedirs(ASSETS_DIR, exist_ok=True)


def ensure_logos_dir():
    os.makedirs(LOGOS_DIR, exist_ok=True)


def save_product_image(source_path):
    """
    Copy an image picked by the user into the app's asset folder and
    return a path *relative to the project root* (e.g. "assets/products/xxx.png")
    so it can be stored safely in the database.
    """
    if not source_path:
        return None

    ensure_assets_dir()
    ext = os.path.splitext(source_path)[1].lower() or ".png"
    filename = f"{uuid.uuid4().hex}{ext}"
    dest_path = os.path.join(ASSETS_DIR, filename)
    shutil.copyfile(source_path, dest_path)
    return os.path.join("assets", "products", filename)


def save_logo_image(source_path):
    if not source_path:
        return None

    ensure_logos_dir()
    ext = os.path.splitext(source_path)[1].lower() or ".png"
    filename = f"{uuid.uuid4().hex}{ext}"
    dest_path = os.path.join(LOGOS_DIR, filename)
    shutil.copyfile(source_path, dest_path)
    return os.path.join("assets", "logos", filename)


def resolve_image_path(relative_path):
    """Turn a relative path stored in the DB back into an absolute path."""
    if not relative_path:
        return None
    full = os.path.join(PROJECT_ROOT, relative_path)
    return full if os.path.exists(full) else None
