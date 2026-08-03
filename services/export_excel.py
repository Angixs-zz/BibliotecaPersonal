from __future__ import annotations

from typing import List
from openpyxl import Workbook
from openpyxl.utils import get_column_letter

from data.models import Libro

HEADERS = ["Título", "Autor", "Páginas", "Fecha", "ID", "Leído", "Notas"]

def export_books_to_xlsx(path: str, books: List[Libro]) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Libros"

    ws.append(HEADERS)

    for b in books:
        ws.append([
            b.titulo,
            b.autor,
            int(b.paginas),
            b.fecha_registro,
            b.id,
            "Sí" if int(b.leido) == 1 else "No",
            b.notas or "",
        ])

    # Autoajuste ancho de columnas
    for col_idx in range(1, len(HEADERS) + 1):
        max_len = 0
        for row in ws.iter_rows(min_col=col_idx, max_col=col_idx, values_only=True):
            val = "" if row[0] is None else str(row[0])
            if len(val) > max_len:
                max_len = len(val)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 2, 60)

    wb.save(path)
