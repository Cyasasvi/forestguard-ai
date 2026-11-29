"""
app/database.py  –  MongoDB + in-memory fallback
"""
from __future__ import annotations
import logging
from typing import Any, Dict, List, Optional
from datetime import datetime

log = logging.getLogger("forestguard.db")

# ── In-memory store (used when MONGO_URL is not set) ─────────────────────────
_store: Dict[str, List[Dict]] = {
    "users":          [],
    "forest_records": [],
    "predictions":    [],
    "indicators":     [],
}


class InMemoryCollection:
    def __init__(self, name: str):
        self.name = name

    def _col(self) -> List[Dict]:
        return _store[self.name]

    async def insert_one(self, doc: Dict) -> None:
        doc.setdefault("_id", str(len(self._col()) + 1))
        doc.setdefault("created_at", datetime.utcnow().isoformat())
        self._col().append(doc)

    async def find_one(self, query: Dict) -> Optional[Dict]:
        for doc in self._col():
            if all(doc.get(k) == v for k, v in query.items()):
                return doc
        return None

    async def find(self, query: Dict = None, limit: int = 100) -> List[Dict]:
        query = query or {}
        results = []
        for doc in self._col():
            if all(doc.get(k) == v for k, v in query.items()):
                results.append(doc)
            if len(results) >= limit:
                break
        return results

    async def create_index(self, *args, **kwargs) -> None:
        pass  # no-op for in-memory


class InMemoryDB:
    def __getitem__(self, name: str) -> InMemoryCollection:
        if name not in _store:
            _store[name] = []
        return InMemoryCollection(name)

    def __getattr__(self, name: str) -> InMemoryCollection:
        return self[name]


# ── MongoDB (motor) ───────────────────────────────────────────────────────────
_mongo_client = None
_db: Any = None


async def init_db(mongo_url: Optional[str], db_name: str) -> Any:
    global _mongo_client, _db

    if not mongo_url:
        log.warning("MONGO_URL not set – using in-memory store (data lost on restart)")
        _db = InMemoryDB()
        return _db

    try:
        from motor.motor_asyncio import AsyncIOMotorClient  # type: ignore
        _mongo_client = AsyncIOMotorClient(mongo_url, serverSelectionTimeoutMS=5000)
        # Ping to verify connection
        await _mongo_client.admin.command("ping")
        _db = _mongo_client[db_name]

        # Create indexes
        await _db["users"].create_index("email", unique=True)
        await _db["forest_records"].create_index(
            [("location", "2dsphere")], background=True
        )
        await _db["predictions"].create_index("user_id")

        log.info(f"Connected to MongoDB at {mongo_url}")
        return _db

    except Exception as e:
        log.error(f"MongoDB connection failed ({e}) – using in-memory store")
        _db = InMemoryDB()
        return _db


def get_db() -> Any:
    if _db is None:
        raise RuntimeError("Database not initialised – call init_db first")
    return _db
