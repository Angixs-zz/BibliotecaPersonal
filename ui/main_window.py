from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import queue
from typing import List, Optional, Callable, Any

from data.repository import LibroRepository
from data.models import Libro
from services.export_excel import export_books_to_xlsx
from services.import_excel import import_books_from_xlsx
from services.backup import backup_db
from ui.book_dialog import BookDialog

class MainWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.repo = LibroRepository()

        self.all_books: List[Libro] = []
        self.filtered_books: List[Libro] = []

        self.sort_col = "titulo"
        self.sort_asc = True

        self.var_search = tk.StringVar()
        self.var_author = tk.StringVar(value="Todos")
        self.var_min_pages = tk.StringVar()
        self.var_max_pages = tk.StringVar()

        self.status_var = tk.StringVar(value="Total libros: 0 | Mostrados: 0")

        self._build_ui()
        self._bind_shortcuts()
        self._load_and_refresh()

    # ---------------- UI ----------------
    def _build_ui(self):
        self.root.rowconfigure(2, weight=1)
        self.root.columnconfigure(0, weight=1)

        self._build_toolbar()
        self._build_filters()
        self._build_table()
        self._build_statusbar()

    def _build_toolbar(self):
        bar = ttk.Frame(self.root, padding=(10, 10, 10, 6))
        bar.grid(row=0, column=0, sticky="we")
        bar.columnconfigure(10, weight=1)

        ttk.Button(bar, text="Nuevo", command=self.on_new).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(bar, text="Editar", command=self.on_edit).grid(row=0, column=1, padx=(0, 8))
        ttk.Button(bar, text="Eliminar", command=self.on_delete).grid(row=0, column=2, padx=(0, 8))
        ttk.Separator(bar, orient="vertical").grid(row=0, column=3, sticky="ns", padx=8)

        ttk.Button(bar, text="Exportar", command=self.on_export).grid(row=0, column=4, padx=(0, 8))
        ttk.Button(bar, text="Importar", command=self.on_import).grid(row=0, column=5, padx=(0, 8))
        ttk.Separator(bar, orient="vertical").grid(row=0, column=6, sticky="ns", padx=8)

        ttk.Button(bar, text="Respaldar DB", command=self.on_backup).grid(row=0, column=7, padx=(0, 8))
        
        # Botón para cambiar tema (solo si ttkbootstrap está activo o se tiene acceso a estilo)
        ttk.Button(bar, text="Tema Oscuro/Claro", command=self.toggle_theme).grid(row=0, column=8, padx=(0, 8))

    def toggle_theme(self):
        # Intentar cambiar el tema usando ttkbootstrap
        try:
            import ttkbootstrap as ttkb
            style = ttkb.Style()
            current = style.theme.name
            # Alternar entre flatly (light) y darkly (dark)
            new_theme = "darkly" if current == "flatly" else "flatly"
            style.theme_use(new_theme)
        except Exception:
            messagebox.showinfo("Tema", "Cambio de tema solo disponible con ttkbootstrap instalado y activo.")

    def _build_filters(self):
        frm = ttk.LabelFrame(self.root, text="Filtros", padding=(10, 8))
        frm.grid(row=1, column=0, sticky="we", padx=10, pady=(0, 10))
        frm.columnconfigure(1, weight=1)

        ttk.Label(frm, text="Buscar (título/autor):").grid(row=0, column=0, sticky="w")
        ent = ttk.Entry(frm, textvariable=self.var_search)
        ent.grid(row=0, column=1, sticky="we", padx=(8, 12))

        ttk.Label(frm, text="Autor:").grid(row=0, column=2, sticky="w")
        self.cmb_author = ttk.Combobox(frm, textvariable=self.var_author, state="readonly", width=22)
        self.cmb_author.grid(row=0, column=3, sticky="w", padx=(8, 12))

        ttk.Label(frm, text="Páginas (min/max):").grid(row=0, column=4, sticky="w")
        ttk.Entry(frm, textvariable=self.var_min_pages, width=8).grid(row=0, column=5, sticky="w", padx=(8, 4))
        ttk.Entry(frm, textvariable=self.var_max_pages, width=8).grid(row=0, column=6, sticky="w", padx=(4, 12))

        ttk.Button(frm, text="Limpiar filtros", command=self.clear_filters).grid(row=0, column=7, sticky="e")

        # Eventos de filtrado en tiempo real
        self.var_search.trace_add("write", lambda *_: self.apply_filters())
        self.var_min_pages.trace_add("write", lambda *_: self.apply_filters())
        self.var_max_pages.trace_add("write", lambda *_: self.apply_filters())
        self.cmb_author.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

    def _build_table(self):
        container = ttk.Frame(self.root)
        container.grid(row=2, column=0, sticky="nsew", padx=10)
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)

        cols = ("titulo", "autor", "paginas", "fecha_registro", "id", "leido", "notas")
        self.tree = ttk.Treeview(container, columns=cols, show="headings", selectmode="browse")
        self.tree.grid(row=0, column=0, sticky="nsew")

        vsb = ttk.Scrollbar(container, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(container, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="we")

        self._setup_columns()

        self.tree.bind("<Double-1>", lambda e: self.on_edit())

    def _setup_columns(self):
        headings = {
            "titulo": "Título",
            "autor": "Autor",
            "paginas": "Páginas",
            "fecha_registro": "Fecha",
            "id": "ID",
            "leido": "Leído",
            "notas": "Notas",
        }

        widths = {
            "titulo": 240,
            "autor": 180,
            "paginas": 80,
            "fecha_registro": 150,
            "id": 260,
            "leido": 70,
            "notas": 260,
        }

        for c, text in headings.items():
            self.tree.heading(c, text=text, command=lambda col=c: self.on_sort(col))
            self.tree.column(c, width=widths[c], anchor="w", stretch=True)

        self.tree.column("paginas", anchor="e", stretch=False)
        self.tree.column("leido", anchor="center", stretch=False)

    def _build_statusbar(self):
        bar = ttk.Frame(self.root, padding=(10, 8))
        bar.grid(row=3, column=0, sticky="we")
        ttk.Label(bar, textvariable=self.status_var).grid(row=0, column=0, sticky="w")

    def _bind_shortcuts(self):
        self.root.bind_all("<Control-n>", lambda e: self.on_new())
        self.root.bind_all("<Control-N>", lambda e: self.on_new())
        self.root.bind_all("<Delete>", lambda e: self.on_delete())
        self.root.bind_all("<Control-e>", lambda e: self.on_export())
        self.root.bind_all("<Control-E>", lambda e: self.on_export())

    # ---------------- Data load/refresh ----------------
    def _load_and_refresh(self):
        self.all_books = self.repo.list_all()
        self._refresh_author_dropdown()
        self.apply_filters(reset_sort_to_title=True)

    def _refresh_author_dropdown(self):
        # Obtener cadenas crudas de autores (Ej: "Autor A", "Autor A, Autor B")
        raw_authors = self.repo.list_authors()
        
        # Procesar para obtener autores individuales únicos
        unique_authors = set()
        for s in raw_authors:
            # Separar por coma y/o ' y ' si se desea, aquí usamos coma
            parts = s.split(',')
            for p in parts:
                cleaned = p.strip()
                if cleaned:
                    unique_authors.add(cleaned)
        
        sorted_authors = sorted(list(unique_authors), key=lambda x: x.lower())
        values = ["Todos"] + sorted_authors
        self.cmb_author["values"] = values
        
        current = self.var_author.get()
        if current not in values:
            self.var_author.set("Todos")

    def apply_filters(self, reset_sort_to_title: bool = False):
        if reset_sort_to_title:
            self.sort_col = "titulo"
            self.sort_asc = True

        s = self.var_search.get().strip().lower()
        author_filter = self.var_author.get().strip()

        min_p = self._parse_int(self.var_min_pages.get().strip())
        max_p = self._parse_int(self.var_max_pages.get().strip())

        books = self.all_books

        # filtro búsqueda
        if s:
            books = [b for b in books if (s in b.titulo.lower()) or (s in b.autor.lower())]

        # filtro autor (manejo de múltiples autores separados por coma)
        if author_filter and author_filter != "Todos":
            # Si el libro tiene "Autor A, Autor B", y seleccionamos "Autor B", debe aparecer.
            # Comprobación exacta contra una de las partes.
            def match_author(book_author_str: str, target: str) -> bool:
                parts = [p.strip() for p in book_author_str.split(',')]
                return target in parts

            books = [b for b in books if match_author(b.autor, author_filter)]

        # filtro páginas
        if min_p is not None:
            books = [b for b in books if int(b.paginas) >= min_p]
        if max_p is not None:
            books = [b for b in books if int(b.paginas) <= max_p]

        # ordenar
        books = self._sorted_books(books, self.sort_col, self.sort_asc)

        self.filtered_books = books
        self._refresh_tree()
        self._update_status()

    def _refresh_tree(self):
        self.tree.delete(*self.tree.get_children())
        for b in self.filtered_books:
            notas = (b.notas or "")
            if len(notas) > 60:
                notas = notas[:57] + "..."
            self.tree.insert(
                "", "end",
                iid=b.id,
                values=(b.titulo, b.autor, b.paginas, b.fecha_registro, b.id, "Sí" if int(b.leido) == 1 else "No", notas)
            )

    def _update_status(self):
        self.status_var.set(f"Total libros: {len(self.all_books)} | Mostrados: {len(self.filtered_books)}")

    # ---------------- Sorting ----------------
    def on_sort(self, col: str):
        if self.sort_col == col:
            self.sort_asc = not self.sort_asc
        else:
            self.sort_col = col
            self.sort_asc = True
        self.apply_filters(reset_sort_to_title=False)

    def _sorted_books(self, books: List[Libro], col: str, asc: bool) -> List[Libro]:
        def key(b: Libro):
            if col == "paginas":
                return int(b.paginas)
            if col == "leido":
                return int(b.leido)
            if col == "fecha_registro":
                return b.fecha_registro
            if col == "id":
                return b.id
            if col == "autor":
                return b.autor.lower()
            if col == "notas":
                return (b.notas or "").lower()
            return b.titulo.lower()

        return sorted(books, key=key, reverse=not asc)

    # ---------------- Actions ----------------
    def on_new(self):
        # Pasar lista plana de autores únicos
        authors = self._get_unique_authors_list()
        dlg = BookDialog(self.root, "Nuevo libro", existing_authors=authors)
        self.root.wait_window(dlg)
        if not dlg.result:
            return

        data = dlg.result
        # Duplicado (título+autor ignorando mayúsculas/espacios) => preguntar
        if self.repo.exists_title_author(data["titulo"], data["autor"]):
            ok = messagebox.askyesno(
                "Posible duplicado",
                "Ya existe un libro con el mismo Título + Autor.\n¿Deseas agregarlo de todas formas?",
                parent=self.root
            )
            if not ok:
                return

        try:
            self.repo.add(
                titulo=data["titulo"],
                autor=data["autor"],
                paginas=data["paginas"],
                leido=data.get("leido", 0),
                notas=data.get("notas", ""),
            )
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo agregar.\n{e}", parent=self.root)
            return

        self._load_and_refresh()  # incluye orden por Título A-Z

    def on_edit(self):
        libro = self._selected_book()
        if not libro:
            messagebox.showinfo("Editar", "Selecciona un libro primero.", parent=self.root)
            return

        # Pasar lista plana de autores únicos
        authors = self._get_unique_authors_list()
        dlg = BookDialog(self.root, "Editar libro", initial=libro, existing_authors=authors)
        self.root.wait_window(dlg)
        if not dlg.result:
            return

        data = dlg.result
        # Duplicado título+autor (excluyendo el mismo ID) => preguntar
        if self.repo.exists_title_author(data["titulo"], data["autor"], exclude_id=libro.id):
            ok = messagebox.askyesno(
                "Posible duplicado",
                "Otro registro ya tiene el mismo Título + Autor.\n¿Deseas guardar de todas formas?",
                parent=self.root
            )
            if not ok:
                return

        libro.titulo = data["titulo"]
        libro.autor = data["autor"]
        libro.paginas = int(data["paginas"])
        libro.leido = int(data.get("leido", 0))
        libro.notas = data.get("notas", "")

        try:
            self.repo.update(libro)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo editar.\n{e}", parent=self.root)
            return

        self._load_and_refresh()  # vuelve a Título A-Z

    def _get_unique_authors_list(self) -> List[str]:
        raw_authors = self.repo.list_authors()
        unique = set()
        for s in raw_authors:
            for p in s.split(','):
                c = p.strip()
                if c: unique.add(c)
        return sorted(list(unique), key=lambda x: x.lower())

    def on_delete(self):
        libro = self._selected_book()
        if not libro:
            messagebox.showinfo("Eliminar", "Selecciona un libro primero.", parent=self.root)
            return

        ok = messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Eliminar '{libro.titulo}' de {libro.autor}?",
            parent=self.root
        )
        if not ok:
            return

        try:
            self.repo.delete(libro.id)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo eliminar.\n{e}", parent=self.root)
            return

        self._load_and_refresh()

    def on_export(self):
        if not self.filtered_books:
            messagebox.showinfo("Exportar", "No hay libros para exportar (según los filtros).", parent=self.root)
            return

        path = filedialog.asksaveasfilename(
            title="Exportar a Excel",
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")]
        )
        if not path:
            return

        books_to_export = list(self.filtered_books)

        def job():
            export_books_to_xlsx(path, books_to_export)
            return None

        self._run_background("Exportando...", job, on_success=lambda _: messagebox.showinfo("Exportar", "Exportación completada.", parent=self.root))

    def on_import(self):
        path = filedialog.askopenfilename(
            title="Importar desde Excel",
            filetypes=[("Excel", "*.xlsx")]
        )
        if not path:
            return

        def job():
            imported = import_books_from_xlsx(path)
            ins, skip = self.repo.merge_import(imported)
            return ins, skip

        def done(res):
            ins, skip = res
            self._load_and_refresh()
            messagebox.showinfo("Importar", f"Listo.\nInsertados: {ins}\nDuplicados omitidos: {skip}", parent=self.root)

        self._run_background("Importando...", job, on_success=done)

    def on_backup(self):
        try:
            dest = backup_db()
            messagebox.showinfo("Backup", f"Respaldo creado:\n{dest}", parent=self.root)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo respaldar.\n{e}", parent=self.root)

    def clear_filters(self):
        self.var_search.set("")
        self.var_author.set("Todos")
        self.var_min_pages.set("")
        self.var_max_pages.set("")
        self.apply_filters(reset_sort_to_title=False)

    # ---------------- Helpers ----------------
    def _selected_book(self) -> Optional[Libro]:
        sel = self.tree.selection()
        if not sel:
            return None
        libro_id = sel[0]
        return self.repo.get_by_id(libro_id)

    def _parse_int(self, s: str) -> Optional[int]:
        if not s:
            return None
        try:
            v = int(s)
            return v
        except Exception:
            return None

    def _run_background(self, title: str, func: Callable[[], Any], on_success: Callable[[Any], None]):
        q: "queue.Queue[tuple[str, Any]]" = queue.Queue()

        win = tk.Toplevel(self.root)
        win.title(title)
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()

        frm = ttk.Frame(win, padding=14)
        frm.grid(row=0, column=0, sticky="nsew")

        ttk.Label(frm, text=title).grid(row=0, column=0, sticky="w")
        pb = ttk.Progressbar(frm, mode="indeterminate", length=280)
        pb.grid(row=1, column=0, pady=(10, 0))
        pb.start(10)

        def worker():
            try:
                res = func()
                q.put(("ok", res))
            except Exception as e:
                q.put(("err", e))

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                status, payload = q.get_nowait()
            except queue.Empty:
                self.root.after(80, poll)
                return

            pb.stop()
            win.destroy()

            if status == "err":
                messagebox.showerror("Error", f"Ocurrió un error:\n{payload}", parent=self.root)
                return

            on_success(payload)

        self.root.after(80, poll)
