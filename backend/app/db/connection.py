import asyncio
import sqlite3
from pathlib import Path
from typing import Any

from app.config import Settings

SCHEMA_DESCRIPTION = """
Tablas disponibles en la base de datos de negocio (Retail / ERP Demo):
1. Clientes (id INT, nombre NVARCHAR, ciudad NVARCHAR, segmento NVARCHAR)
2. Productos (id INT, nombre NVARCHAR, categoria NVARCHAR, precio DECIMAL, stock INT)
3. Pedidos (id INT, cliente_id INT, fecha DATE, estado NVARCHAR, total DECIMAL)
4. DetallePedidos (id INT, pedido_id INT, producto_id INT, cantidad INT, subtotal DECIMAL)
"""

SEED_CUSTOMERS = [
    (1, "TechNova Solutions", "Madrid", "Enterprise"),
    (2, "Andes Retail SA", "Bogotá", "Mid-Market"),
    (3, "Soluciones Pacífico", "Lima", "Enterprise"),
    (4, "Vértice Digital", "Ciudad de México", "SMB"),
    (5, "Norte Logística", "Monterrey", "Mid-Market"),
]

SEED_PRODUCTS = [
    (1, "Servidor Edge AI X1", "Hardware", 2450.00, 14),
    (2, "Licencia JEV Gateway Pro", "Software", 490.00, 999),
    (3, "Sensor IoT Industrial T4", "IoT", 185.00, 82),
    (4, "Switch Gestionado 24P", "Redes", 620.00, 27),
    (5, "Módulo Analítica SQL Cloud", "Software", 350.00, 999),
    (6, "UPS Inteligente 3000VA", "Hardware", 890.00, 9),
]

SEED_ORDERS = [
    (101, 1, "2026-10-12", "Entregado", 5880.00),
    (102, 2, "2026-10-28", "Entregado", 2595.00),
    (103, 3, "2026-11-05", "Entregado", 6520.00),
    (104, 4, "2026-11-19", "En Camino", 1330.00),
    (105, 5, "2026-12-03", "Entregado", 4120.00),
    (106, 1, "2026-12-14", "Procesando", 3690.00),
]

SEED_ORDER_ITEMS = [
    (1, 101, 1, 2, 4900.00),
    (2, 101, 2, 2, 980.00),
    (3, 102, 3, 10, 1850.00),
    (4, 102, 5, 2, 700.00),
    (5, 103, 1, 2, 4900.00),
    (6, 103, 4, 2, 1240.00),
    (7, 103, 3, 2, 370.00),
    (8, 104, 2, 2, 980.00),
    (9, 104, 5, 1, 350.00),
    (10, 105, 6, 3, 2670.00),
    (11, 105, 2, 3, 1470.00),
    (12, 106, 1, 1, 2450.00),
    (13, 106, 4, 2, 1240.00),
]


def _init_sqlite(db_path: str) -> None:
    path = Path(db_path)
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS Clientes (
            id INTEGER PRIMARY KEY, nombre TEXT, ciudad TEXT, segmento TEXT
        );
        CREATE TABLE IF NOT EXISTS Productos (
            id INTEGER PRIMARY KEY, nombre TEXT, categoria TEXT, precio REAL, stock INTEGER
        );
        CREATE TABLE IF NOT EXISTS Pedidos (
            id INTEGER PRIMARY KEY, cliente_id INTEGER, fecha TEXT, estado TEXT, total REAL
        );
        CREATE TABLE IF NOT EXISTS DetallePedidos (
            id INTEGER PRIMARY KEY, pedido_id INTEGER, producto_id INTEGER, cantidad INTEGER, subtotal REAL
        );
        """
    )
    if cur.execute("SELECT COUNT(*) FROM Clientes").fetchone()[0] == 0:
        cur.executemany("INSERT INTO Clientes VALUES (?, ?, ?, ?)", SEED_CUSTOMERS)
        cur.executemany("INSERT INTO Productos VALUES (?, ?, ?, ?, ?)", SEED_PRODUCTS)
        cur.executemany("INSERT INTO Pedidos VALUES (?, ?, ?, ?, ?)", SEED_ORDERS)
        cur.executemany("INSERT INTO DetallePedidos VALUES (?, ?, ?, ?, ?)", SEED_ORDER_ITEMS)
        conn.commit()
    conn.close()


def _init_azure_sql(conn: Any) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        IF OBJECT_ID('dbo.Clientes', 'U') IS NULL
        CREATE TABLE dbo.Clientes (
            id INT PRIMARY KEY, nombre NVARCHAR(120), ciudad NVARCHAR(80), segmento NVARCHAR(50)
        );
        IF OBJECT_ID('dbo.Productos', 'U') IS NULL
        CREATE TABLE dbo.Productos (
            id INT PRIMARY KEY, nombre NVARCHAR(120), categoria NVARCHAR(60), precio DECIMAL(10,2), stock INT
        );
        IF OBJECT_ID('dbo.Pedidos', 'U') IS NULL
        CREATE TABLE dbo.Pedidos (
            id INT PRIMARY KEY, cliente_id INT, fecha DATE, estado NVARCHAR(40), total DECIMAL(12,2)
        );
        IF OBJECT_ID('dbo.DetallePedidos', 'U') IS NULL
        CREATE TABLE dbo.DetallePedidos (
            id INT PRIMARY KEY, pedido_id INT, producto_id INT, cantidad INT, subtotal DECIMAL(12,2)
        );
        """
    )
    conn.commit()
    cur.execute("SELECT COUNT(*) FROM dbo.Clientes")
    if cur.fetchone()[0] == 0:
        cur.executemany("INSERT INTO dbo.Clientes VALUES (?, ?, ?, ?)", SEED_CUSTOMERS)
        cur.executemany("INSERT INTO dbo.Productos VALUES (?, ?, ?, ?, ?)", SEED_PRODUCTS)
        cur.executemany("INSERT INTO dbo.Pedidos VALUES (?, ?, ?, ?, ?)", SEED_ORDERS)
        cur.executemany("INSERT INTO dbo.DetallePedidos VALUES (?, ?, ?, ?, ?)", SEED_ORDER_ITEMS)
        conn.commit()


def _run_sqlite_query(db_path: str, sql: str) -> tuple[list[str], list[dict[str, Any]]]:
    _init_sqlite(db_path)
    # Translate simple T-SQL TOP N to SQLite LIMIT N if needed
    sql_clean = sql.strip().rstrip(";")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(sql_clean).fetchall()
        cols = list(rows[0].keys()) if rows else []
        return cols, [dict(r) for r in rows[:50]]
    finally:
        conn.close()


def _run_azure_sql_query_sync(conn_str: str, sql: str) -> tuple[list[str], list[dict[str, Any]]]:
    import pyodbc

    conn = pyodbc.connect(conn_str, timeout=30)
    try:
        _init_azure_sql(conn)
        cur = conn.cursor()
        cur.execute(sql)
        cols = [col[0] for col in cur.description] if cur.description else []
        raw_rows = cur.fetchmany(50)
        rows = [
            {cols[i]: (float(val) if hasattr(val, "as_tuple") else str(val) if hasattr(val, "isoformat") else val) for i, val in enumerate(r)}
            for r in raw_rows
        ]
        return cols, rows
    finally:
        conn.close()


async def execute_readonly_sql(
    sql: str, settings: Settings
) -> tuple[str, list[str], list[dict[str, Any]]]:
    """Executes a validated SELECT query on Azure SQL (with Serverless retry) or local SQLite."""
    if settings.azure_sql_connection_string:
        last_err: Exception | None = None
        for attempt in range(3):
            try:
                cols, rows = await asyncio.to_thread(
                    _run_azure_sql_query_sync, settings.azure_sql_connection_string, sql
                )
                return "Azure SQL Serverless", cols, rows
            except Exception as exc:
                last_err = exc
                if attempt < 2 and ("40613" in str(exc) or "unavailable" in str(exc).lower() or "timeout" in str(exc).lower()):
                    await asyncio.sleep(4 * (attempt + 1))
                    continue
                break
        # Fallback to local SQLite if ODBC driver isn't installed on dev machine
        cols, rows = await asyncio.to_thread(_run_sqlite_query, settings.local_sqlite_path, sql)
        return f"SQLite local (fallback: {str(last_err)[:60]})", cols, rows

    cols, rows = await asyncio.to_thread(_run_sqlite_query, settings.local_sqlite_path, sql)
    return "SQLite local", cols, rows
