import uuid
from errores import NoEncontrado, Conflicto
from interfaces.interfaces import InterfacesSocios
from models.modelSocios import modelSociosLeer
from managers.funciones import elegir, contiene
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
            filas = [f for f in filas if contiene(f["nombre"], nombre) or contiene(f["apellido"], nombre)]
        return [modelSociosLeer(**f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute("SELECT * FROM socios WHERE id = %s", (id,)).fetchone()
        if fila is None:
            raise NoEncontrado(f"No existe el socio {id}")
        return modelSociosLeer(**fila)

    def crear(self, d):
        if self.email_repetido(d.email):
            raise Conflicto(f"Ya existe un socio con el email {d.email}")
        id = uuid.uuid4()
        self.db.execute(
            "INSERT INTO socios (id, nombre, apellido, email, telefono, activo) VALUES (%s, %s, %s, %s, %s, %s)",
            (id, d.nombre, d.apellido, d.email, d.telefono, d.activo),
        )
        self.db.commit()
        return self.buscar(id)

    def editar(self, id, d):
        actual = self.buscar(id)
        if d.email and self.email_repetido(d.email, id):
            raise Conflicto(f"Ya existe un socio con el email {d.email}")
        self.db.execute(
            "UPDATE socios SET nombre = %s, apellido = %s, email = %s, telefono = %s, activo = %s WHERE id = %s",
            (elegir(d.nombre, actual.nombre), elegir(d.apellido, actual.apellido), elegir(d.email, actual.email),
             elegir(d.telefono, actual.telefono), elegir(d.activo, actual.activo), id),
        )
        self.db.commit()
        return self.buscar(id)

    def borrar(self, id):
        self.buscar(id)
        if self.db.execute("SELECT * FROM prestamos WHERE socio_id = %s", (id,)).fetchone():
            raise Conflicto("No se puede borrar: el socio tiene préstamos. Ponelo como inactivo")
        self.db.execute("DELETE FROM socios WHERE id = %s", (id,))
        self.db.commit()
        return {"mensaje": "Socio borrado"}

    def historial(self, id):
        self.buscar(id)
        return ManagerPrestamos(self.db).historial_de_socio(id)

    def email_repetido(self, email, id_actual=None):
        filas = self.db.execute("SELECT * FROM socios").fetchall()
        for f in filas:
            if f["email"].lower() == email.lower() and f["id"] != id_actual:
                return True
        return False
