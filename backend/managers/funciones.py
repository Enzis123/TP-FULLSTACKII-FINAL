from datetime import date


def hoy():
    return date.today()


def armar_where(condiciones):
    if condiciones:
        return " WHERE " + " AND ".join(condiciones)
    return ""


def elegir(nuevo, actual):
    if nuevo is None:
        return actual
    return nuevo


def contiene(texto, buscado):
    return buscado.lower() in texto.lower()


def nombre_repetido(db, tabla, nombre, id_actual=None):
    filas = db.execute(f"SELECT * FROM {tabla}").fetchall()
    for f in filas:
        if f["nombre"].lower() == nombre.lower() and f["id"] != id_actual:
            return True
    return False
