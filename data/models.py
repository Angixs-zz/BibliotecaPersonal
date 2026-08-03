from dataclasses import dataclass
from typing import Optional

@dataclass
class Libro:
    id: str
    titulo: str
    autor: str
    paginas: int
    fecha_registro: str  # ISO string
    leido: int = 0       # 0/1
    notas: str = ""
