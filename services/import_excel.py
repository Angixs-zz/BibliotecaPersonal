from __future__ import annotations

from typing import List, Tuple
from openpyxl import load_workbook

# Espera columnas (mínimo): Título, Autor, Páginas, Fecha, ID, Leído, Notas
# Si vienen menos, intentamos mapear lo básico.

def import_books_from_xlsx(path: str) -> List[Tuple[str, str, int, int, str]]:
    wb = load_workbook(path)
    ws = wb.active

    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []

    header = [str(x).strip() if x is not None else "" for x in rows[0]]
    data_rows = rows[1:]

    # Map por nombre (tolerante)
    def idx_of(names):
        for n in names:
            for i, h in enumerate(header):
                if h.lower() == n.lower():
                    return i
        return None

    i_titulo = idx_of(["Título", "Titulo", "title"])
    i_autor  = idx_of(["Autor", "author"])
    i_pag    = idx_of(["Páginas", "Paginas", "pages"])
    i_leido  = idx_of(["Leído", "Leido", "read"])
    i_notas  = idx_of(["Notas", "notes"])

    # Si no hay encabezados correctos, asumimos formato base: Título, Autor, Páginas, ...
    if i_titulo is None: i_titulo = 0
    if i_autor  is None: i_autor  = 1
    if i_pag    is None: i_pag    = 2

    result: List[Tuple[str, str, int, int, str]] = []

    for r in data_rows:
        if r is None:
            continue

        titulo = (r[i_titulo] if i_titulo < len(r) else "") or ""
        autor  = (r[i_autor]  if i_autor  < len(r) else "") or ""
        paginas = (r[i_pag]   if i_pag    < len(r) else "") or ""

        titulo = str(titulo).strip()
        autor  = str(autor).strip()

        if not titulo or not autor:
            continue

        try:
            paginas_int = int(paginas)
            if paginas_int <= 0:
                continue
        except Exception:
            continue

        leido_int = 0
        if i_leido is not None and i_leido < len(r):
            val = r[i_leido]
            if isinstance(val, str):
                leido_int = 1 if val.strip().lower() in ("si", "sí", "s", "yes", "y", "1", "true") else 0
            elif isinstance(val, (int, float)):
                leido_int = 1 if int(val) == 1 else 0

        notas = ""
        if i_notas is not None and i_notas < len(r):
            notas = "" if r[i_notas] is None else str(r[i_notas]).strip()

        result.append((titulo, autor, paginas_int, leido_int, notas))

    return result
