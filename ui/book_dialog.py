from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, Dict, Any

from data.models import Libro

class BookDialog(tk.Toplevel):
    def __init__(self, master, title: str, initial: Optional[Libro] = None, existing_authors: List[str] = None):
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()

        self.result: Optional[Dict[str, Any]] = None
        self.initial = initial
        self.existing_authors = existing_authors or []

        self.var_titulo = tk.StringVar(value=initial.titulo if initial else "")
        self.var_autor = tk.StringVar(value=initial.autor if initial else "")
        self.var_paginas = tk.StringVar(value=str(initial.paginas) if initial else "")
        self.var_leido = tk.IntVar(value=int(initial.leido) if initial else 0)
        self.var_notas = tk.StringVar(value=initial.notas if initial else "")

        self._build_ui()
        self._center()
        self.bind("<Return>", lambda e: self._on_save())
        self.bind("<Escape>", lambda e: self._on_cancel())

    def _build_ui(self):
        pad = 12
        frm = ttk.Frame(self, padding=pad)
        frm.grid(row=0, column=0, sticky="nsew")

        ttk.Label(frm, text="Título *").grid(row=0, column=0, sticky="w")
        ent_t = ttk.Entry(frm, textvariable=self.var_titulo, width=48)
        ent_t.grid(row=1, column=0, sticky="we", pady=(0, 2))
        ttk.Label(frm, text="(Para múltiples obras, sepáralas con ' / ')", font=("Segoe UI", 8), foreground="gray").grid(row=2, column=0, sticky="w", pady=(0, 8))

        ttk.Label(frm, text="Autor *").grid(row=3, column=0, sticky="w")
        
        # Entry + Lista de sugerencias (Autocomplete tipo YouTube)
        self.ent_autor = ttk.Entry(frm, textvariable=self.var_autor, width=48)
        self.ent_autor.grid(row=3, column=0, sticky="we", pady=(0, 10))
        self.ent_autor.bind('<KeyRelease>', self._on_author_type)
        self.ent_autor.bind('<FocusOut>', self._on_focus_out)

        # Listbox para sugerencias (flotante)
        self.lb_suggestions = tk.Listbox(self, height=4)
        self.lb_suggestions.bind("<<ListboxSelect>>", self._on_suggestion_select)

        ttk.Label(frm, text="Páginas *").grid(row=4, column=0, sticky="w")
        ttk.Entry(frm, textvariable=self.var_paginas, width=20).grid(row=5, column=0, sticky="w", pady=(0, 10))

        ttk.Checkbutton(frm, text="Leído", variable=self.var_leido).grid(row=6, column=0, sticky="w", pady=(0, 10))

        ttk.Label(frm, text="Notas (opcional)").grid(row=7, column=0, sticky="w")
        ttk.Entry(frm, textvariable=self.var_notas, width=48).grid(row=8, column=0, sticky="we", pady=(0, 10))

        btns = ttk.Frame(frm)
        btns.grid(row=9, column=0, sticky="e")

        ttk.Button(btns, text="Cancelar", command=self._on_cancel).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(btns, text="Guardar", command=self._on_save).grid(row=0, column=1)

        frm.columnconfigure(0, weight=1)

        ent_t.focus_set()

    def _on_author_type(self, event):
        # Evitar teclas de navegación
        if event.keysym in ("Up", "Down", "Return", "Escape"):
            return

        typed = self.var_autor.get().strip().lower()
        if not typed:
            self.lb_suggestions.place_forget()
            return

        # Filtrar autores (que contengan el texto)
        filtered = [a for a in self.existing_authors if typed in a.lower()]
        
        if not filtered:
            self.lb_suggestions.place_forget()
        else:
            self._show_suggestions(filtered)

    def _show_suggestions(self, items):
        self.lb_suggestions.delete(0, tk.END)
        for item in items:
            self.lb_suggestions.insert(tk.END, item)
        
        # Posicionar justo debajo del Entry de Autor
        # Obtenemos geometría relativa
        x = self.ent_autor.winfo_x() + 12 # + padding del frame padre
        y = self.ent_autor.winfo_y() + self.ent_autor.winfo_height() + 12
        w = self.ent_autor.winfo_width()
        
        self.lb_suggestions.place(x=x, y=y, width=w)
        self.lb_suggestions.lift()

    def _on_suggestion_select(self, event):
        if not self.lb_suggestions.curselection():
            return
        
        idx = self.lb_suggestions.curselection()[0]
        val = self.lb_suggestions.get(idx)
        
        self.var_autor.set(val)
        self.lb_suggestions.place_forget()
        self.ent_autor.icursor(tk.END)

    def _on_focus_out(self, event):
        # Pequeño delay para permitir clic en la lista antes de ocultar
        self.after(150, lambda: self.lb_suggestions.place_forget())

    def _center(self):
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 3
        self.geometry(f"+{x}+{y}")

    def _validate(self) -> Optional[str]:
        titulo = self.var_titulo.get().strip()
        autor = self.var_autor.get().strip()
        paginas_s = self.var_paginas.get().strip()

        if not titulo:
            return "El título es obligatorio."
        if not autor:
            return "El autor es obligatorio."
        try:
            paginas = int(paginas_s)
            if paginas <= 0:
                return "Páginas debe ser un entero > 0."
        except Exception:
            return "Páginas debe ser un número entero."

        return None

    def _on_save(self):
        err = self._validate()
        if err:
            messagebox.showwarning("Validación", err, parent=self)
            return

        self.result = {
            "titulo": self.var_titulo.get().strip(),
            "autor": self.var_autor.get().strip(),
            "paginas": int(self.var_paginas.get().strip()),
            "leido": int(self.var_leido.get()),
            "notas": self.var_notas.get().strip(),
        }
        self.destroy()

    def _on_cancel(self):
        self.result = None
        self.destroy()
