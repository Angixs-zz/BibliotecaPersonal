import sqlite3
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "biblioteca.db"

def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db(enable_sample_data: bool = False) -> None:
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS libros (
                id TEXT PRIMARY KEY,
                titulo TEXT NOT NULL,
                autor TEXT NOT NULL,
                paginas INTEGER NOT NULL,
                fecha_registro TEXT NOT NULL,
                leido INTEGER NOT NULL DEFAULT 0,
                notas TEXT NOT NULL DEFAULT ''
            );
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_libros_titulo ON libros(titulo);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_libros_autor ON libros(autor);")
        conn.commit()

        if enable_sample_data:
            cur = conn.execute("SELECT COUNT(*) AS c FROM libros;")
            count = int(cur.fetchone()["c"])
            if count == 0:
                now = datetime.now().isoformat(timespec="seconds")
                samples = [
                    ("sample-1", "Cien años de soledad", "Gabriel García Márquez", 471, now, 1, "Clásico imperdible."),
                    ("sample-2", "El principito", "Antoine de Saint-Exupéry", 96, now, 1, "Relectura rápida."),
                    ("sample-3", "Rayuela", "Julio Cortázar", 736, now, 0, ""),
                ]
                conn.executemany("""
                    INSERT INTO libros (id, titulo, autor, paginas, fecha_registro, leido, notas)
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                """, samples)
                conn.commit()
