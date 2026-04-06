"""Database module for telecom SQLite database."""

from .schema import create_database, get_connection
from .seed_data import seed_database

__all__ = ["create_database", "get_connection", "seed_database"]
