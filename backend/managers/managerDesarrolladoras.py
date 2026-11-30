import uuid
from fastapi import HTTPException
from interfaces.interfaces import InterfacesDesarrolladoras
from models.modelDesarrolladoras import modelDesarrolladorasLeer
from managers.managerJuegos import ManagerJuegos


class ManagerDesarrolladoras(InterfacesDesarrolladoras):

    def __init__(self, db):
        self.db = db

    def listar(self, nombre=None):
        filas = self.db.execute("SELECT * FROM desarrolladoras").fetchall()
        if nombre:
            filas = [f for f in filas if nombre.lower() in f["nombre"].lower()]
        return [modelDesarrolladorasLeer(**f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute("SELECT * FROM desarrolladoras WHERE id = %s", (id,)).fetchone()
        if fila is None:
            raise HTTPException(status_code=404, detail=f"No existe la desarrolladora {id}")
        return modelDesarrolladorasLeer(**fila)

    def crear(self, d):
        if self.db.execute("SELECT * FROM desarrolladoras WHERE nombre = %s", (d.nombre,)).fetchone():
            raise HTTPException(status_code=409, detail=f"Ya existe la desarrolladora {d.nombre}")
        id = uuid.uuid4()
        self.db.execute(
            "INSERT INTO desarrolladoras (id, nombre, pais) VALUES (%s, %s, %s)", (id, d.nombre, d.pais)
        )
        self.db.commit()
        return self.buscar(id)

    def editar(self, id, d):
        actual = self.buscar(id)
        if d.nombre:
            otra = self.db.execute("SELECT * FROM desarrolladoras WHERE nombre = %s", (d.nombre,)).fetchone()
            if otra and otra["id"] != id:
                raise HTTPException(status_code=409, detail=f"Ya existe la desarrolladora {d.nombre}")
        self.db.execute(
            "UPDATE desarrolladoras SET nombre = %s, pais = %s WHERE id = %s",
            (d.nombre or actual.nombre, d.pais or actual.pais, id),
        )
        self.db.commit()
        return self.buscar(id)

    def borrar(self, id):
        self.buscar(id)
        if self.db.execute("SELECT * FROM juegos WHERE desarrolladora_id = %s", (id,)).fetchone():
            raise HTTPException(status_code=409, detail="No se puede borrar: la desarrolladora tiene juegos")
        self.db.execute("DELETE FROM desarrolladoras WHERE id = %s", (id,))
        self.db.commit()
        return {"mensaje": "Desarrolladora borrada"}

    def juegos(self, id):
        self.buscar(id)
        return ManagerJuegos(self.db).listar(desarrolladora_id=id)
