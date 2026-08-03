import sys
import tkinter as tk

# Toggle opcional: datos de ejemplo si la DB está vacía
ENABLE_SAMPLE_DATA = False

def main():
    # ttkbootstrap opcional
    try:
        import ttkbootstrap as ttkb  # type: ignore
        from ui.main_window import MainWindow
        from data.db import init_db
        init_db(enable_sample_data=ENABLE_SAMPLE_DATA)
        root = ttkb.Window(themename="flatly")
        root.title("Mi Biblioteca")
        # Iniciar maximizado en Windows
        root.state("zoomed")
        MainWindow(root)
        root.mainloop()
        return
    except Exception:
        # Si falla ttkbootstrap (no instalado o error), seguimos con ttk normal
        pass

    from ui.main_window import MainWindow
    from data.db import init_db
    init_db(enable_sample_data=ENABLE_SAMPLE_DATA)

    root = tk.Tk()
    root.title("Mi Biblioteca")
    # Iniciar maximizado en Windows
    root.state("zoomed")
    MainWindow(root)
    root.mainloop()

if __name__ == "__main__":
    main()
