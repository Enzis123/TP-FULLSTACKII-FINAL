import uuid
from fastapi import HTTPException
from interfaces.interfaces import InterfacesSocios
from models.modelSocios import modelSociosLeer
from managers.managerPrestamos import ManagerPrestamos


class ManagerSocios(InterfacesSocios):

    def __init__(self, db):
        self.db = db

    def listar(self, nombre=None, activo=None):
        if activo is None:
            filas = self.db.execute("SELECT * FROM socios").fetchall()
        else:
            filas = self.db.execute("SELECT * FROM socios WHERE activo = %s", (activo,)).fetchall()
        if nombre:
            filas = [f for f in filas if nombre.lower() in f["nombre"].lower() or nombre.lower() in f["apellido"].lower()]
        return [modelSociosLeer(**f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute("SELECT * FROM socios WHERE id = %s", (id,)).fetchone()
        if fila is None:
            raise HTTPException(status_code=404, detail=f"No existe el socio {id}")
        return modelSociosLeer(**fila)

    def crear(self, d):
        if self.db.execute("SELECT * FROM socios WHERE email = %s", (d.email,)).fetchone():
            raise HTTPException(status_code=409, detail=f"Ya existe un socio con el email {d.email}")
        id = uuid.uuid4()
        self.db.execute(
            "INSERT INTO socios (id, nombre, apellido, email, telefono, activo) VALUES (%s, %s, %s, %s, %s, %s)",
            (id, d.nombre, d.apellido, d.email, d.telefono, d.activo),
        )
        self.db.commit()
        return self.buscar(id)

    def editar(self, id, d):
        actual = self.buscar(id)
        if d.email:
            otro = self.db.execute("SELECT * FROM socios WHERE email = %s", (d.email,)).fetchone()
            if otro and otro["id"] != id:
                raise HTTPException(status_code=409, detail=f"Ya existe un socio con el email {d.email}")
        activo = actual.activo
        if d.activo is not None:
            activo = d.activo
        self.db.execute(
            "UPDATE socios SET nombre = %s, apellido = %s, email = %s, telefono = %s, activo = %s WHERE id = %s",
            (d.nombre or actual.nombre, d.apellido or actual.apellido, d.email or actual.email,
             d.telefono or actual.telefono, activo, id),
        )
        self.db.commit()
        return self.buscar(id)

    def borrar(self, id):
        self.buscar(id)
        if self.db.execute("SELECT * FROM prestamos WHERE socio_id = %s", (id,)).fetchone():
            raise HTTPException(status_code=409, detail="No se puede borrar: el socio tiene préstamos. Ponelo como inactivo")
        self.db.execute("DELETE FROM socios WHERE id = %s", (id,))
        self.db.commit()
        return {"mensaje": "Socio borrado"}

    def historial(self, id):
        self.buscar(id)
        return ManagerPrestamos(self.db).listar(socio_id=id)
