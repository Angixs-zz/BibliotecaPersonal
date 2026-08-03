from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional, Tuple

from data.db import connect
from data.models import Libro

def _norm(s: str) -> str:
    return "".join(s.lower().split())

class LibroRepository:
    def list_all(self) -> List[Libro]:
        with connect() as conn:
            rows = conn.execute("""
                SELECT id, titulo, autor, paginas, fecha_registro, leido, notas
                FROM libros
            """).fetchall()
        return [Libro(**dict(r)) for r in rows]

    def list_authors(self) -> List[str]:
        with connect() as conn:
            rows = conn.execute("SELECT DISTINCT autor FROM libros ORDER BY autor COLLATE NOCASE;").fetchall()
        return [r["autor"] for r in rows]

    def get_by_id(self, libro_id: str) -> Optional[Libro]:
        with connect() as conn:
            row = conn.execute("""
                SELECT id, titulo, autor, paginas, fecha_registro, leido, notas
                FROM libros WHERE id = ?
            """, (libro_id,)).fetchone()
        return Libro(**dict(row)) if row else None

    def exists_title_author(self, titulo: str, autor: str, exclude_id: Optional[str] = None) -> bool:
        t = _norm(titulo)
        a = _norm(autor)
        with connect() as conn:
            rows = conn.execute("""
                SELECT id, titulo, autor FROM libros
            """).fetchall()
        for r in rows:
            if exclude_id and r["id"] == exclude_id:
                continue
            if _norm(r["titulo"]) == t and _norm(r["autor"]) == a:
                return True
        return False

    def exists_full_duplicate(self, titulo: str, autor: str, paginas: int) -> bool:
        with connect() as conn:
            row = conn.execute("""
                SELECT 1 FROM libros
                WHERE LOWER(TRIM(titulo)) = LOWER(TRIM(?))
                  AND LOWER(TRIM(autor))  = LOWER(TRIM(?))
                  AND paginas = ?
                LIMIT 1;
            """, (titulo, autor, paginas)).fetchone()
        return row is not None

    def add(self, titulo: str, autor: str, paginas: int, leido: int = 0, notas: str = "") -> Libro:
        libro = Libro(
            id=str(uuid.uuid4()),
            titulo=titulo.strip(),
            autor=autor.strip(),
            paginas=int(paginas),
            fecha_registro=datetime.now().isoformat(timespec="seconds"),
            leido=int(leido),
            notas=(notas or "").strip(),
        )
        with connect() as conn:
            conn.execute("""
                INSERT INTO libros (id, titulo, autor, paginas, fecha_registro, leido, notas)
                VALUES (?, ?, ?, ?, ?, ?, ?);
            """, (libro.id, libro.titulo, libro.autor, libro.paginas, libro.fecha_registro, libro.leido, libro.notas))
            conn.commit()
        return libro

    def update(self, libro: Libro) -> None:
        with connect() as conn:
            conn.execute("""
                UPDATE libros
                SET titulo = ?, autor = ?, paginas = ?, leido = ?, notas = ?
                WHERE id = ?;
            """, (libro.titulo.strip(), libro.autor.strip(), int(libro.paginas), int(libro.leido), (libro.notas or "").strip(), libro.id))
            conn.commit()

    def delete(self, libro_id: str) -> None:
        with connect() as conn:
            conn.execute("DELETE FROM libros WHERE id = ?;", (libro_id,))
            conn.commit()

    def merge_import(self, libros: List[Tuple[str, str, int, int, str]]) -> Tuple[int, int]:
        """
        libros: lista de (titulo, autor, paginas, leido, notas)
        Regla duplicado import: mismo titulo+autor+paginas (case-insensitive / trim).
        Retorna (insertados, duplicados_omitidos).
        """
        inserted = 0
        skipped = 0
        with connect() as conn:
            for (titulo, autor, paginas, leido, notas) in libros:
                row = conn.execute("""
                    SELECT 1 FROM libros
                    WHERE LOWER(TRIM(titulo)) = LOWER(TRIM(?))
                      AND LOWER(TRIM(autor))  = LOWER(TRIM(?))
                      AND paginas = ?
                    LIMIT 1;
                """, (titulo, autor, paginas)).fetchone()

                if row:
                    skipped += 1
                    continue

                libro_id = str(uuid.uuid4())
                fecha = datetime.now().isoformat(timespec="seconds")
                conn.execute("""
                    INSERT INTO libros (id, titulo, autor, paginas, fecha_registro, leido, notas)
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                """, (libro_id, titulo.strip(), autor.strip(), int(paginas), fecha, int(leido), (notas or "").strip()))
                inserted += 1
            conn.commit()
        return inserted, skipped
