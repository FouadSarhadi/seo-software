"""Sherlock, local SEO analysis and research."""
from importlib.metadata import version

PRODUCT_NAME = "Sherlock"
# Keep the installed distribution identity stable for in-place upgrades.
__version__ = version("seo-analysis")
SCHEMA_VERSION = "2"  # Format of the inherited crawl and analysis manifests.
