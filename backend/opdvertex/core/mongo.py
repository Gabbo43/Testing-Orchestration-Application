from pymongo import MongoClient
from pymongo.database import Database

from opdvertex.core.config import settings

_client: MongoClient = MongoClient(settings.mongo_url)


def get_mongo_db() -> Database:
    """pymongo's MongoClient is a thread-safe, long-lived singleton with its
    own connection pool - unlike SQLAlchemy's per-request Session, there's
    nothing to open/close per request here."""
    return _client[settings.mongo_db_name]
