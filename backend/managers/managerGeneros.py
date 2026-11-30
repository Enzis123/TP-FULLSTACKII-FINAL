import uuid
from fastapi import HTTPException
from interfaces.interfaces import InterfacesGeneros
from models.modelGeneros import modelGenerosLeer
from managers.managerJuegos import ManagerJuegos


class ManagerGeneros(InterfacesGeneros):

    def __init__(self, db):
        self.db = db

    def listar(self, nombre=None):
        filas = self.db.execute("SELECT * FROM generos").fetchall()
        if nombre:
            filas = [f for f in filas if nombre.lower() in f["nombre"].lower()]
        return [modelGenerosLeer(**f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute("SELECT * FROM generos WHERE id = %s", (id,)).fetchone()
        if fila is None:
            raise HTTPException(status_code=404, detail=f"No existe el género {id}")
        return modelGenerosLeer(**fila)

    def crear(self, d):
        if self.db.execute("SELECT * FROM generos WHERE nombre = %s", (d.nombre,)).fetchone():
            raise HTTPException(status_code=409, detail=f"Ya existe el género {d.nombre}")
        id = uuid.uuid4()
        self.db.execute("INSERT INTO generos (id, nombre) VALUES (%s, %s)", (id, d.nombre))
        self.db.commit()
        return self.buscar(id)

    def editar(self, id, d):
        actual = self.buscar(id)
        if d.nombre:
            otra = self.db.execute("SELECT * FROM generos WHERE nombre = %s", (d.nombre,)).fetchone()
            if otra and otra["id"] != id:
                raise HTTPException(status_code=409, detail=f"Ya existe el género {d.nombre}")
        self.db.execute("UPDATE generos SET nombre = %s WHERE id = %s", (d.nombre or actual.nombre, id))
        self.db.commit()
        return self.buscar(id)

    def borrar(self, id):
        self.buscar(id)
        if self.db.execute("SELECT * FROM juego_genero WHERE genero_id = %s", (id,)).fetchone():
            raise HTTPException(status_code=409, detail="No se puede borrar: el género tiene juegos")
        self.db.execute("DELETE FROM generos WHERE id = %s", (id,))
        self.db.commit()
        return {"mensaje": "Género borrado"}

    def juegos(self, id):
        self.buscar(id)
        return ManagerJuegos(self.db).listar(genero_id=id)
