import os
from functools import lru_cache
from typing import List, Type, Optional

from pymongo import AsyncMongoClient
from beanie import Document, init_beanie


@lru_cache(maxsize=1)
def build_mongo_uri() -> str:
    mode = os.getenv("MODE", "dev")
    host = "localhost" if mode == "dev" else os.getenv("MONGO_HOST", "mongo")
    port = os.getenv("MONGO_PORT", "27017")
    user = os.getenv("MONGO_INITDB_ROOT_USERNAME", "astro")
    password = os.getenv("MONGO_INITDB_ROOT_PASSWORD", "astro")
    return f"mongodb://{user}:{password}@{host}:{port}/?authSource=admin"


_mongo_client: Optional[AsyncMongoClient] = None


async def get_mongo_client() -> AsyncMongoClient:
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = AsyncMongoClient(build_mongo_uri())
    return _mongo_client


async def init_beanie_client(document_models: List[Type[Document]]) -> None:
    client = await get_mongo_client()
    db_name = os.getenv("MONGO_DB_NAME", "astro")
    await init_beanie(database=client[db_name], document_models=document_models)

