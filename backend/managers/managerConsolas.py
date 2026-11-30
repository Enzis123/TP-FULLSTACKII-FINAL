import uuid
from errores import NoEncontrado, Conflicto, DatoInvalido
from interfaces.interfaces import InterfacesConsolas
from models.modelConsolas import modelConsolasLeer
from managers.funciones import elegir
from managers.managerJuegos import ManagerJuegos


class ManagerConsolas(InterfacesConsolas):

    def __init__(self, db):
        self.db = db

    def listar(self, nombre=None):
        filas = self.db.execute("SELECT * FROM consolas").fetchall()
        if nombre:
            filas = [f for f in filas if nombre.lower() in f["nombre"].lower()]
        return [modelConsolasLeer(**f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute("SELECT * FROM consolas WHERE id = %s", (id,)).fetchone()
        if fila is None:
            raise NoEncontrado(f"No existe la consola {id}")
        return modelConsolasLeer(**fila)

    def crear(self, d):
        if self.db.execute("SELECT * FROM consolas WHERE nombre = %s", (d.nombre,)).fetchone():
            raise Conflicto(f"Ya existe la consola {d.nombre}")
        id = uuid.uuid4()
        self.db.execute(
            "INSERT INTO consolas (id, nombre, fabricante, año_lanzamiento) VALUES (%s, %s, %s, %s)",
            (id, d.nombre, d.fabricante, d.año_lanzamiento),
        )
        self.db.commit()
        return self.buscar(id)

    def editar(self, id, d):
        actual = self.buscar(id)
        if d.nombre:
            otra = self.db.execute("SELECT * FROM consolas WHERE nombre = %s", (d.nombre,)).fetchone()
            if otra and otra["id"] != id:
                raise Conflicto(f"Ya existe la consola {d.nombre}")
        if d.año_lanzamiento:
            self.controlar_año_de_sus_juegos(id, d.año_lanzamiento)
        self.db.execute(
            "UPDATE consolas SET nombre = %s, fabricante = %s, año_lanzamiento = %s WHERE id = %s",
            (elegir(d.nombre, actual.nombre), elegir(d.fabricante, actual.fabricante),
             elegir(d.año_lanzamiento, actual.año_lanzamiento), id),
        )
        self.db.commit()
        return self.buscar(id)

    def controlar_año_de_sus_juegos(self, id, año_nuevo):
        juegos = self.db.execute(
            "SELECT j.id, j.titulo, j.año_lanzamiento FROM juegos j "
            "LEFT JOIN juego_consola jc ON jc.juego_id = j.id "
            "WHERE jc.consola_id = %s AND j.año_lanzamiento < %s",
            (id, año_nuevo),
        ).fetchall()
        for j in juegos:
            otras = self.db.execute(
                "SELECT c.id, c.año_lanzamiento FROM juego_consola jc "
                "LEFT JOIN consolas c ON c.id = jc.consola_id WHERE jc.juego_id = %s",
                (j["id"],),
            ).fetchall()
            mas_antigua = año_nuevo
            for c in otras:
                if c["id"] != id and c["año_lanzamiento"] < mas_antigua:
                    mas_antigua = c["año_lanzamiento"]
            if j["año_lanzamiento"] < mas_antigua:
                raise DatoInvalido(
                    f"No se puede: {j['titulo']} ({j['año_lanzamiento']}) quedaría antes que su consola más antigua"
                )

    def borrar(self, id):
        self.buscar(id)
        if self.db.execute("SELECT * FROM juego_consola WHERE consola_id = %s", (id,)).fetchone():
            raise Conflicto("No se puede borrar: la consola tiene juegos")
        self.db.execute("DELETE FROM consolas WHERE id = %s", (id,))
        self.db.commit()
        return {"mensaje": "Consola borrada"}

    def juegos(self, id):
        self.buscar(id)
        return ManagerJuegos(self.db).listar(consola_id=id)
