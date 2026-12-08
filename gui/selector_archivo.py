"""File picker for scenario JSON files (task D1). No fixed input paths (statement, section 12).

tkinter is imported inside the function so the rest of the program (and the tests) never
need it. The GUI calls pedir_ruta_json() and passes the path to SesionEscenario.cargar().
"""


def pedir_ruta_json(directorio_inicial=None):
    """Open the system file dialog and return the chosen path, or None if cancelled."""
    import tkinter
    from tkinter import filedialog

    raiz = tkinter.Tk()
    raiz.withdraw()  # only the dialog is shown, not an empty tkinter window
    try:
        ruta = filedialog.askopenfilename(
            title="Seleccione un escenario JSON",
            initialdir=directorio_inicial,
            filetypes=[("Escenario JSON", "*.json"), ("Todos los archivos", "*.*")],
        )
    finally:
        raiz.destroy()
    return ruta or None
