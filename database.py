# database.py
import os
import pyodbc
from typing import Optional, Dict, Any

def _build_conn_str() -> str:
    # Fetch RDS credentials from environment variables
    server = os.environ.get("DB_SERVER", "ioss.c9suwi2ku226.ap-south-1.rds.amazonaws.com")
    port = os.environ.get("DB_PORT", "1433")
    database = os.environ.get("DB_NAME", "URLShortenerDB")
    user = os.environ.get("DB_USER", "admin")
    password = os.environ.get("DB_PASSWORD", "Hemanth2002")
    driver = os.environ.get("ODBC_DRIVER", "ODBC Driver 17 for SQL Server")

    # SQL Authentication for RDS
    return f"DRIVER={{{driver}}};SERVER={server},{port};DATABASE={database};UID={user};PWD={password}"

def get_connection():
    conn_str = _build_conn_str()
    return pyodbc.connect(conn_str, autocommit=False)

def init_db():
    """Create the urls table if it doesn't exist."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='urls' AND xtype='U')
    CREATE TABLE urls (
        id INT IDENTITY(1,1) PRIMARY KEY,
        code VARCHAR(64) NOT NULL UNIQUE,
        long_url NVARCHAR(MAX) NOT NULL,
        clicks INT DEFAULT 0,
        created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(), 
        expires_at DATETIME2 NULL
    );
    """)
    conn.commit()
    cur.close()
    conn.close()

def insert_url(code: str, long_url: str, expires_at: Optional[str] = None) -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO urls (code, long_url, clicks, created_at, expires_at) VALUES (?, ?, 0, SYSUTCDATETIME(), ?)",
        (code, long_url, expires_at)
    )
    conn.commit()
    cur.close()
    conn.close()

def get_by_code(code: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, code, long_url, clicks, created_at, expires_at FROM urls WHERE code = ?", (code,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        return None
    return {
        "id": row[0],
        "code": row[1],
        "long_url": row[2],
        "clicks": row[3],
        "created_at": row[4],
        "expires_at": row[5],
    }

def increment_clicks(code: str) -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE urls SET clicks = clicks + 1 WHERE code = ?", (code,))
    conn.commit()
    cur.close()
    conn.close()

def is_code_taken(code: str) -> bool:
    return get_by_code(code) is not None
