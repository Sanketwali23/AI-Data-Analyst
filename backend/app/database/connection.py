"""SQL Server connection factory."""
from __future__ import annotations
import os
from functools import lru_cache
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, URL

def _build_url() -> URL | str:
    explicit = os.getenv("SQLSERVER_CONNECTION_URL")
    if explicit:
        return explicit
    host = os.getenv("SQLSERVER_HOST", "localhost")
    database = os.getenv("SQLSERVER_DATABASE", "Olist")
    driver = os.getenv("SQLSERVER_DRIVER", "ODBC Driver 18 for SQL Server")
    trusted = os.getenv("SQLSERVER_TRUSTED_CONNECTION", "true").lower() in {"1","true","yes","y"}
    query = {"driver": driver, "TrustServerCertificate": "yes"}
    username, password = os.getenv("SQLSERVER_USERNAME"), os.getenv("SQLSERVER_PASSWORD")
    if trusted:
        query["trusted_connection"] = "yes"
        username = password = None
    elif not username or not password:
        raise RuntimeError("Set SQLSERVER_USERNAME and SQLSERVER_PASSWORD, or enable SQLSERVER_TRUSTED_CONNECTION.")
    return URL.create("mssql+pyodbc", username=username, password=password, host=host, database=database, query=query)

@lru_cache(maxsize=1)
def get_engine() -> Engine:
    return create_engine(_build_url(), pool_pre_ping=True, pool_recycle=1800, connect_args={"timeout": 15})
