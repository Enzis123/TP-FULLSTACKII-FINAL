import uuid
from fastapi import HTTPException
from interfaces.interfaces import InterfacesEjemplares
from models.modelEjemplares import modelEjemplaresLeer


SELECT_EJEMPLARES = """
SELECT e.id, j.titulo AS juego, c.nombre AS consola, e.estado_conservacion, e.disponible
FROM ejemplares e
LEFT JOIN juegos j ON j.id = e.juego_id
LEFT JOIN consolas c ON c.id = e.consola_id
"""


class ManagerEjemplares(InterfacesEjemplares):

    def __init__(self, db):
        self.db = db

    def listar(self, juego_id=None, consola_id=None, estado_conservacion=None, disponible=None):
        condiciones = []
        valores = []
        if juego_id:
            condiciones.append("e.juego_id = %s")
            valores.append(juego_id)
        if consola_id:
            condiciones.append("e.consola_id = %s")
            valores.append(consola_id)
        if estado_conservacion:
            condiciones.append("e.estado_conservacion = %s")
            valores.append(estado_conservacion)
        if disponible is not None:
            condiciones.append("e.disponible = %s")
            valores.append(disponible)
        consulta = SELECT_EJEMPLARES
        if condiciones:
            consulta += " WHERE " + " AND ".join(condiciones)
        filas = self.db.execute(consulta, valores).fetchall()
        return [modelEjemplaresLeer(**f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute(SELECT_EJEMPLARES + " WHERE e.id = %s", (id,)).fetchone()
        if fila is None:
            raise HTTPException(status_code=404, detail=f"No existe el ejemplar {id}")
        return modelEjemplaresLeer(**fila)

    def crear(self, d):
        if not self.db.execute("SELECT * FROM juegos WHERE id = %s", (d.juego_id,)).fetchone():
            raise HTTPException(status_code=404, detail=f"No existe el juego {d.juego_id}")
        if not self.db.execute("SELECT * FROM consolas WHERE id = %s", (d.consola_id,)).fetchone():
            raise HTTPException(status_code=404, detail=f"No existe la consola {d.consola_id}")
        if not self.db.execute(
            "SELECT * FROM juego_consola WHERE juego_id = %s AND consola_id = %s", (d.juego_id, d.consola_id)
        ).fetchone():
            raise HTTPException(status_code=422, detail="Ese juego no salió para esa consola")
        id = uuid.uuid4()
        self.db.execute(
            "INSERT INTO ejemplares (id, juego_id, consola_id, estado_conservacion) VALUES (%s, %s, %s, %s)",
            (id, d.juego_id, d.consola_id, d.estado_conservacion),
        )
        self.db.commit()
        return self.buscar(id)

    def editar(self, id, d):
        self.buscar(id)
        self.db.execute("UPDATE ejemplares SET estado_conservacion = %s WHERE id = %s", (d.estado_conservacion, id))
        self.db.commit()
        return self.buscar(id)

    def borrar(self, id):
        ejemplar = self.buscar(id)
        if not ejemplar.disponible:
            raise HTTPException(status_code=409, detail="No se puede borrar: el ejemplar está prestado")
        if self.db.execute("SELECT * FROM prestamos WHERE ejemplar_id = %s", (id,)).fetchone():
            raise HTTPException(status_code=409, detail="No se puede borrar: el ejemplar tiene historial de préstamos")
        self.db.execute("DELETE FROM ejemplares WHERE id = %s", (id,))
        self.db.commit()
        return {"mensaje": "Ejemplar borrado"}
