import uuid
from datetime import date
from errores import NoEncontrado, Conflicto, DatoInvalido
from interfaces.interfaces import InterfacesDesarrolladoras, InterfacesConsolas, InterfacesGeneros, InterfacesJuegos, InterfacesEjemplares, InterfacesSocios, InterfacesPrestamos
from models.modelDesarrolladoras import modelDesarrolladoras, modelDesarrolladorasLeer
from models.modelConsolas import modelConsolas, modelConsolasLeer
from models.modelGeneros import modelGenerosLeer
from models.modelJuegos import modelJuegosLeer, modelJuegosFicha
from models.modelEjemplares import modelEjemplaresLeer
from models.modelSocios import modelSocios, modelSociosLeer
from models.modelPrestamos import modelPrestamosLeer, modelPrestamosVencido

MAX_PRESTAMOS = 3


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


class ManagerDesarrolladoras(InterfacesDesarrolladoras):

    def __init__(self, db):
        self.db = db

    def listar(self, nombre=None):
        filas = self.db.execute("SELECT * FROM desarrolladoras").fetchall()
        filas.sort(key=lambda f: f["nombre"])
        if nombre:
            filas = [f for f in filas if contiene(f["nombre"], nombre)]
        return [modelDesarrolladorasLeer(**f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute("SELECT * FROM desarrolladoras WHERE id = %s", (id,)).fetchone()
        if fila is None:
            raise NoEncontrado(f"No existe la desarrolladora {id}")
        return modelDesarrolladorasLeer(**fila)

    def crear(self, d):
        if nombre_repetido(self.db, "desarrolladoras", d.nombre):
            raise Conflicto(f"Ya existe la desarrolladora {d.nombre}")
        id = uuid.uuid4()
        self.db.execute(
            "INSERT INTO desarrolladoras (id, nombre, pais) VALUES (%s, %s, %s)", (id, d.nombre, d.pais)
        )
        self.db.commit()
        return self.buscar(id)

    def editar(self, id, d):
        actual = self.buscar(id)
        if d.nombre and nombre_repetido(self.db, "desarrolladoras", d.nombre, id):
            raise Conflicto(f"Ya existe la desarrolladora {d.nombre}")
        self.db.execute(
            "UPDATE desarrolladoras SET nombre = %s, pais = %s WHERE id = %s",
            (elegir(d.nombre, actual.nombre), elegir(d.pais, actual.pais), id),
        )
        self.db.commit()
        return self.buscar(id)

    def borrar(self, id):
        self.buscar(id)
        if self.db.execute("SELECT * FROM juegos WHERE desarrolladora_id = %s", (id,)).fetchone():
            raise Conflicto("No se puede borrar: la desarrolladora tiene juegos")
        self.db.execute("DELETE FROM desarrolladoras WHERE id = %s", (id,))
        self.db.commit()
        return {"mensaje": "Desarrolladora borrada"}

    def juegos(self, id):
        self.buscar(id)
        return ManagerJuegos(self.db).listar(desarrolladora_id=id)


class ManagerConsolas(InterfacesConsolas):

    def __init__(self, db):
        self.db = db

    def listar(self, nombre=None):
        filas = self.db.execute("SELECT * FROM consolas").fetchall()
        filas.sort(key=lambda f: f["año_lanzamiento"])
        if nombre:
            filas = [f for f in filas if contiene(f["nombre"], nombre)]
        return [modelConsolasLeer(**f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute("SELECT * FROM consolas WHERE id = %s", (id,)).fetchone()
        if fila is None:
            raise NoEncontrado(f"No existe la consola {id}")
        return modelConsolasLeer(**fila)

    def crear(self, d):
        if nombre_repetido(self.db, "consolas", d.nombre):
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
        if d.nombre and nombre_repetido(self.db, "consolas", d.nombre, id):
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


class ManagerGeneros(InterfacesGeneros):

    def __init__(self, db):
        self.db = db

    def listar(self, nombre=None):
        filas = self.db.execute("SELECT * FROM generos").fetchall()
        filas.sort(key=lambda f: f["nombre"])
        if nombre:
            filas = [f for f in filas if contiene(f["nombre"], nombre)]
        return [modelGenerosLeer(**f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute("SELECT * FROM generos WHERE id = %s", (id,)).fetchone()
        if fila is None:
            raise NoEncontrado(f"No existe el género {id}")
        return modelGenerosLeer(**fila)

    def crear(self, d):
        if nombre_repetido(self.db, "generos", d.nombre):
            raise Conflicto(f"Ya existe el género {d.nombre}")
        id = uuid.uuid4()
        self.db.execute("INSERT INTO generos (id, nombre) VALUES (%s, %s)", (id, d.nombre))
        self.db.commit()
        return self.buscar(id)

    def editar(self, id, d):
        actual = self.buscar(id)
        if d.nombre and nombre_repetido(self.db, "generos", d.nombre, id):
            raise Conflicto(f"Ya existe el género {d.nombre}")
        self.db.execute("UPDATE generos SET nombre = %s WHERE id = %s", (elegir(d.nombre, actual.nombre), id))
        self.db.commit()
        return self.buscar(id)

    def borrar(self, id):
        self.buscar(id)
        if self.db.execute("SELECT * FROM juego_genero WHERE genero_id = %s", (id,)).fetchone():
            raise Conflicto("No se puede borrar: el género tiene juegos")
        self.db.execute("DELETE FROM generos WHERE id = %s", (id,))
        self.db.commit()
        return {"mensaje": "Género borrado"}

    def juegos(self, id):
        self.buscar(id)
        return ManagerJuegos(self.db).listar(genero_id=id)


SELECT_JUEGOS = """
SELECT j.id, j.titulo, j.año_lanzamiento, j.clasificacion_edad, d.nombre AS desarrolladora
FROM juegos j
LEFT JOIN desarrolladoras d ON d.id = j.desarrolladora_id
"""


class ManagerJuegos(InterfacesJuegos):

    def __init__(self, db):
        self.db = db

    def listar(self, titulo=None, genero_id=None, consola_id=None, desarrolladora_id=None,
               año_desde=None, año_hasta=None, clasificacion_edad=None):
        consulta = SELECT_JUEGOS
        condiciones = []
        valores = []
        if genero_id:
            consulta += " LEFT JOIN juego_genero jg ON jg.juego_id = j.id"
            condiciones.append("jg.genero_id = %s")
            valores.append(genero_id)
        if consola_id:
            consulta += " LEFT JOIN juego_consola jc ON jc.juego_id = j.id"
            condiciones.append("jc.consola_id = %s")
            valores.append(consola_id)
        if desarrolladora_id:
            condiciones.append("j.desarrolladora_id = %s")
            valores.append(desarrolladora_id)
        if año_desde:
            condiciones.append("j.año_lanzamiento >= %s")
            valores.append(año_desde)
        if año_hasta:
            condiciones.append("j.año_lanzamiento <= %s")
            valores.append(año_hasta)
        if clasificacion_edad:
            condiciones.append("j.clasificacion_edad = %s")
            valores.append(clasificacion_edad)

        filas = self.db.execute(consulta + armar_where(condiciones), valores).fetchall()
        filas.sort(key=lambda f: f["titulo"])
        if titulo:
            filas = [f for f in filas if contiene(f["titulo"], titulo)]
        return [self.completar(f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute(SELECT_JUEGOS + " WHERE j.id = %s", (id,)).fetchone()
        if fila is None:
            raise NoEncontrado(f"No existe el juego {id}")
        return self.completar(fila)

    def completar(self, juego):
        consolas = self.db.execute(
            "SELECT c.nombre, c.año_lanzamiento FROM juego_consola jc LEFT JOIN consolas c ON c.id = jc.consola_id "
            "WHERE jc.juego_id = %s",
            (juego["id"],),
        ).fetchall()
        consolas.sort(key=lambda c: c["año_lanzamiento"])
        generos = self.db.execute(
            "SELECT g.nombre FROM juego_genero jg LEFT JOIN generos g ON g.id = jg.genero_id "
            "WHERE jg.juego_id = %s",
            (juego["id"],),
        ).fetchall()
        generos.sort(key=lambda g: g["nombre"])
        disponibles = self.db.execute(
            "SELECT * FROM ejemplares WHERE juego_id = %s AND disponible = TRUE", (juego["id"],)
        ).fetchall()
        juego["consolas"] = [c["nombre"] for c in consolas]
        juego["generos"] = [g["nombre"] for g in generos]
        juego["ejemplares_disponibles"] = len(disponibles)
        return modelJuegosLeer(**juego)

    def crear(self, d):
        self.controlar(d.desarrolladora_id, d.consola_ids, d.genero_ids, d.año_lanzamiento)
        id = uuid.uuid4()
        self.db.execute(
            "INSERT INTO juegos (id, titulo, año_lanzamiento, clasificacion_edad, desarrolladora_id) "
            "VALUES (%s, %s, %s, %s, %s)",
            (id, d.titulo, d.año_lanzamiento, d.clasificacion_edad, d.desarrolladora_id),
        )
        self.guardar_consolas(id, d.consola_ids)
        self.guardar_generos(id, d.genero_ids)
        self.db.commit()
        return self.buscar(id)

    def editar(self, id, d):
        actual = self.db.execute("SELECT * FROM juegos WHERE id = %s", (id,)).fetchone()
        if actual is None:
            raise NoEncontrado(f"No existe el juego {id}")

        desarrolladora_id = d.desarrolladora_id or actual["desarrolladora_id"]
        año = d.año_lanzamiento or actual["año_lanzamiento"]
        consola_ids = d.consola_ids or self.ids_consolas(id)
        genero_ids = d.genero_ids or self.ids_generos(id)

        self.controlar(desarrolladora_id, consola_ids, genero_ids, año)

        if d.consola_ids:
            for consola_id in self.ids_consolas(id):
                if consola_id not in d.consola_ids and self.db.execute(
                    "SELECT * FROM ejemplares WHERE juego_id = %s AND consola_id = %s", (id, consola_id)
                ).fetchone():
                    raise Conflicto("No se puede quitar una consola que tiene ejemplares de este juego")
            self.db.execute("DELETE FROM juego_consola WHERE juego_id = %s", (id,))
            self.guardar_consolas(id, d.consola_ids)

        if d.genero_ids:
            self.db.execute("DELETE FROM juego_genero WHERE juego_id = %s", (id,))
            self.guardar_generos(id, d.genero_ids)

        self.db.execute(
            "UPDATE juegos SET titulo = %s, año_lanzamiento = %s, clasificacion_edad = %s, desarrolladora_id = %s "
            "WHERE id = %s",
            (elegir(d.titulo, actual["titulo"]), año, elegir(d.clasificacion_edad, actual["clasificacion_edad"]),
             desarrolladora_id, id),
        )
        self.db.commit()
        return self.buscar(id)

    def borrar(self, id):
        self.buscar(id)
        if self.db.execute(
            "SELECT * FROM ejemplares WHERE juego_id = %s AND disponible = FALSE", (id,)
        ).fetchone():
            raise Conflicto("No se puede borrar: el juego tiene ejemplares prestados")
        if self.db.execute(
            "SELECT * FROM prestamos p LEFT JOIN ejemplares e ON e.id = p.ejemplar_id WHERE e.juego_id = %s", (id,)
        ).fetchone():
            raise Conflicto("No se puede borrar: el juego tiene historial de préstamos")
        self.db.execute("DELETE FROM juegos WHERE id = %s", (id,))
        self.db.commit()
        return {"mensaje": "Juego borrado"}

    def ficha(self, id):
        juego = self.db.execute(
            "SELECT j.*, d.nombre AS dev_nombre, d.pais AS dev_pais FROM juegos j "
            "LEFT JOIN desarrolladoras d ON d.id = j.desarrolladora_id WHERE j.id = %s",
            (id,),
        ).fetchone()
        if juego is None:
            raise NoEncontrado(f"No existe el juego {id}")

        consolas = self.db.execute(
            "SELECT c.nombre, c.fabricante, c.año_lanzamiento FROM consolas c "
            "LEFT JOIN juego_consola jc ON jc.consola_id = c.id WHERE jc.juego_id = %s",
            (id,),
        ).fetchall()
        consolas.sort(key=lambda c: c["año_lanzamiento"])
        generos = self.db.execute(
            "SELECT g.nombre FROM generos g LEFT JOIN juego_genero jg ON jg.genero_id = g.id "
            "WHERE jg.juego_id = %s",
            (id,),
        ).fetchall()
        generos.sort(key=lambda g: g["nombre"])
        copias = self.db.execute("SELECT * FROM ejemplares WHERE juego_id = %s", (id,)).fetchall()
        disponibles = [e for e in copias if e["disponible"]]

        return modelJuegosFicha(
            id=juego["id"],
            titulo=juego["titulo"],
            año_lanzamiento=juego["año_lanzamiento"],
            clasificacion_edad=juego["clasificacion_edad"],
            desarrolladora=modelDesarrolladoras(nombre=juego["dev_nombre"], pais=juego["dev_pais"]),
            consolas=[modelConsolas(**c) for c in consolas],
            generos=[g["nombre"] for g in generos],
            ejemplares_totales=len(copias),
            ejemplares_disponibles=len(disponibles),
        )

    def consolas(self, id):
        self.buscar(id)
        filas = self.db.execute(
            "SELECT c.* FROM consolas c LEFT JOIN juego_consola jc ON jc.consola_id = c.id "
            "WHERE jc.juego_id = %s",
            (id,),
        ).fetchall()
        filas.sort(key=lambda f: f["año_lanzamiento"])
        return [modelConsolasLeer(**f) for f in filas]

    def generos(self, id):
        self.buscar(id)
        filas = self.db.execute(
            "SELECT g.* FROM generos g LEFT JOIN juego_genero jg ON jg.genero_id = g.id "
            "WHERE jg.juego_id = %s",
            (id,),
        ).fetchall()
        filas.sort(key=lambda f: f["nombre"])
        return [modelGenerosLeer(**f) for f in filas]

    def ejemplares(self, id):
        self.buscar(id)
        return ManagerEjemplares(self.db).listar(juego_id=id)


    def controlar(self, desarrolladora_id, consola_ids, genero_ids, año):
        if not consola_ids or not genero_ids:
            raise DatoInvalido("El juego tiene que tener al menos una consola y un género")
        if not self.db.execute("SELECT * FROM desarrolladoras WHERE id = %s", (desarrolladora_id,)).fetchone():
            raise NoEncontrado(f"No existe la desarrolladora {desarrolladora_id}")
        mas_antigua = None
        for consola_id in consola_ids:
            consola = self.db.execute("SELECT * FROM consolas WHERE id = %s", (consola_id,)).fetchone()
            if consola is None:
                raise NoEncontrado(f"No existe la consola {consola_id}")
            if mas_antigua is None or consola["año_lanzamiento"] < mas_antigua["año_lanzamiento"]:
                mas_antigua = consola
        for genero_id in genero_ids:
            if not self.db.execute("SELECT * FROM generos WHERE id = %s", (genero_id,)).fetchone():
                raise NoEncontrado(f"No existe el género {genero_id}")

        if año < mas_antigua["año_lanzamiento"]:
            raise DatoInvalido(
                f"El juego ({año}) no puede ser anterior a su consola más antigua: "
                f"{mas_antigua['nombre']} ({mas_antigua['año_lanzamiento']})"
            )

    def guardar_consolas(self, id, consola_ids):
        guardadas = []
        for consola_id in consola_ids:
            if consola_id not in guardadas:
                self.db.execute("INSERT INTO juego_consola (juego_id, consola_id) VALUES (%s, %s)", (id, consola_id))
                guardadas.append(consola_id)

    def guardar_generos(self, id, genero_ids):
        guardados = []
        for genero_id in genero_ids:
            if genero_id not in guardados:
                self.db.execute("INSERT INTO juego_genero (juego_id, genero_id) VALUES (%s, %s)", (id, genero_id))
                guardados.append(genero_id)

    def ids_consolas(self, id):
        filas = self.db.execute("SELECT consola_id FROM juego_consola WHERE juego_id = %s", (id,)).fetchall()
        return [f["consola_id"] for f in filas]

    def ids_generos(self, id):
        filas = self.db.execute("SELECT genero_id FROM juego_genero WHERE juego_id = %s", (id,)).fetchall()
        return [f["genero_id"] for f in filas]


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
        filas = self.db.execute(SELECT_EJEMPLARES + armar_where(condiciones), valores).fetchall()
        filas.sort(key=lambda f: f["juego"])
        return [modelEjemplaresLeer(**f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute(SELECT_EJEMPLARES + " WHERE e.id = %s", (id,)).fetchone()
        if fila is None:
            raise NoEncontrado(f"No existe el ejemplar {id}")
        return modelEjemplaresLeer(**fila)

    def crear(self, d):
        if not self.db.execute("SELECT * FROM juegos WHERE id = %s", (d.juego_id,)).fetchone():
            raise NoEncontrado(f"No existe el juego {d.juego_id}")
        if not self.db.execute("SELECT * FROM consolas WHERE id = %s", (d.consola_id,)).fetchone():
            raise NoEncontrado(f"No existe la consola {d.consola_id}")
        if not self.db.execute(
            "SELECT * FROM juego_consola WHERE juego_id = %s AND consola_id = %s", (d.juego_id, d.consola_id)
        ).fetchone():
            raise DatoInvalido("Ese juego no salió para esa consola")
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
            raise Conflicto("No se puede borrar: el ejemplar está prestado")
        if self.db.execute("SELECT * FROM prestamos WHERE ejemplar_id = %s", (id,)).fetchone():
            raise Conflicto("No se puede borrar: el ejemplar tiene historial de préstamos")
        self.db.execute("DELETE FROM ejemplares WHERE id = %s", (id,))
        self.db.commit()
        return {"mensaje": "Ejemplar borrado"}


class ManagerSocios(InterfacesSocios):

    def __init__(self, db):
        self.db = db

    def listar(self, nombre=None, activo=None):
        if activo is None:
            filas = self.db.execute("SELECT * FROM socios").fetchall()
        else:
            filas = self.db.execute("SELECT * FROM socios WHERE activo = %s", (activo,)).fetchall()
        filas.sort(key=lambda f: (f["apellido"], f["nombre"]))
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


SELECT_PRESTAMOS = """
SELECT p.id, p.socio_id, s.nombre AS socio_nombre, s.apellido AS socio_apellido, p.ejemplar_id,
       j.titulo AS juego, c.nombre AS consola,
       p.fecha_prestamo, p.fecha_vencimiento, p.fecha_devolucion
FROM prestamos p
LEFT JOIN socios s ON s.id = p.socio_id
LEFT JOIN ejemplares e ON e.id = p.ejemplar_id
LEFT JOIN juegos j ON j.id = e.juego_id
LEFT JOIN consolas c ON c.id = e.consola_id
"""


def armar_prestamo(fila):
    fila["socio"] = fila["socio_apellido"] + ", " + fila["socio_nombre"]
    fila["estado"] = calcular_estado(fila)
    return fila


def calcular_estado(prestamo):
    if prestamo["fecha_devolucion"] is not None:
        return "devuelto"
    if prestamo["fecha_vencimiento"] < hoy():
        return "vencido"
    return "vigente"


class ManagerPrestamos(InterfacesPrestamos):

    def __init__(self, db):
        self.db = db

    def listar(self, socio_id=None, ejemplar_id=None, estado=None):
        condiciones = []
        valores = []
        if socio_id:
            condiciones.append("p.socio_id = %s")
            valores.append(socio_id)
        if ejemplar_id:
            condiciones.append("p.ejemplar_id = %s")
            valores.append(ejemplar_id)
        filas = self.db.execute(SELECT_PRESTAMOS + armar_where(condiciones), valores).fetchall()
        filas.sort(key=lambda f: f["fecha_prestamo"], reverse=True)

        prestamos = []
        for f in filas:
            armar_prestamo(f)
            if estado is None or f["estado"] == estado:
                prestamos.append(modelPrestamosLeer(**f))
        return prestamos

    def buscar(self, id):
        fila = self.db.execute(SELECT_PRESTAMOS + " WHERE p.id = %s", (id,)).fetchone()
        if fila is None:
            raise NoEncontrado(f"No existe el préstamo {id}")
        return modelPrestamosLeer(**armar_prestamo(fila))

    def crear(self, d):
        fecha_prestamo = d.fecha_prestamo or hoy()
        if d.fecha_vencimiento < fecha_prestamo:
            raise DatoInvalido("La fecha de vencimiento no puede ser antes de la fecha del préstamo")

        socio = self.db.execute("SELECT * FROM socios WHERE id = %s", (d.socio_id,)).fetchone()
        if socio is None:
            raise NoEncontrado(f"No existe el socio {d.socio_id}")

        if not socio["activo"]:
            raise Conflicto("El socio está inactivo: no puede retirar juegos")

        sin_devolver = self.db.execute(
            "SELECT * FROM prestamos WHERE socio_id = %s AND fecha_devolucion IS NULL", (d.socio_id,)
        ).fetchall()
        for p in sin_devolver:
            if p["fecha_vencimiento"] < hoy():
                raise Conflicto("El socio tiene préstamos vencidos: primero tiene que devolverlos")
        if len(sin_devolver) >= MAX_PRESTAMOS:
            raise Conflicto(f"El socio ya tiene {MAX_PRESTAMOS} préstamos vigentes")

        ejemplar = self.db.execute("SELECT * FROM ejemplares WHERE id = %s", (d.ejemplar_id,)).fetchone()
        if ejemplar is None:
            raise NoEncontrado(f"No existe el ejemplar {d.ejemplar_id}")

        if not ejemplar["disponible"]:
            raise Conflicto("El ejemplar no está disponible: ya está prestado")

        id = uuid.uuid4()
        self.db.execute(
            "INSERT INTO prestamos (id, socio_id, ejemplar_id, fecha_prestamo, fecha_vencimiento) "
            "VALUES (%s, %s, %s, %s, %s)",
            (id, d.socio_id, d.ejemplar_id, fecha_prestamo, d.fecha_vencimiento),
        )

        self.db.execute("UPDATE ejemplares SET disponible = FALSE WHERE id = %s", (d.ejemplar_id,))
        self.db.commit()
        return self.buscar(id)

    def devolver(self, id):
        prestamo = self.db.execute("SELECT * FROM prestamos WHERE id = %s", (id,)).fetchone()
        if prestamo is None:
            raise NoEncontrado(f"No existe el préstamo {id}")

        if prestamo["fecha_devolucion"] is not None:
            raise Conflicto("Ese préstamo ya fue devuelto")

        self.db.execute("UPDATE prestamos SET fecha_devolucion = %s WHERE id = %s", (hoy(), id))
        self.db.execute("UPDATE ejemplares SET disponible = TRUE WHERE id = %s", (prestamo["ejemplar_id"],))
        self.db.commit()
        return self.buscar(id)

    def editar(self, id, d):
        prestamo = self.buscar(id)
        if prestamo.fecha_devolucion is not None:
            raise Conflicto("Ese préstamo ya fue devuelto: no se puede modificar")

        fecha_prestamo = d.fecha_prestamo or prestamo.fecha_prestamo
        fecha_vencimiento = d.fecha_vencimiento or prestamo.fecha_vencimiento
        if fecha_vencimiento < fecha_prestamo:
            raise DatoInvalido("La fecha de vencimiento no puede ser antes de la fecha del préstamo")

        self.db.execute(
            "UPDATE prestamos SET fecha_prestamo = %s, fecha_vencimiento = %s WHERE id = %s",
            (fecha_prestamo, fecha_vencimiento, id),
        )
        self.db.commit()
        return self.buscar(id)

    def borrar(self, id):
        prestamo = self.db.execute("SELECT * FROM prestamos WHERE id = %s", (id,)).fetchone()
        if prestamo is None:
            raise NoEncontrado(f"No existe el préstamo {id}")
        if prestamo["fecha_devolucion"] is None:
            self.db.execute("UPDATE ejemplares SET disponible = TRUE WHERE id = %s", (prestamo["ejemplar_id"],))
        self.db.execute("DELETE FROM prestamos WHERE id = %s", (id,))
        self.db.commit()
        return {"mensaje": "Préstamo anulado"}

    def vencidos(self):
        filas = self.db.execute(
            "SELECT p.id, s.nombre, s.apellido, s.email, s.telefono, s.activo, j.titulo AS juego, c.nombre AS consola, "
            "p.fecha_prestamo, p.fecha_vencimiento "
            "FROM prestamos p "
            "LEFT JOIN socios s ON s.id = p.socio_id "
            "LEFT JOIN ejemplares e ON e.id = p.ejemplar_id "
            "LEFT JOIN juegos j ON j.id = e.juego_id "
            "LEFT JOIN consolas c ON c.id = e.consola_id "
            "WHERE p.fecha_devolucion IS NULL AND p.fecha_vencimiento < %s",
            (hoy(),),
        ).fetchall()
        filas.sort(key=lambda f: f["fecha_vencimiento"])
        return [
            modelPrestamosVencido(
                id=f["id"],
                socio=modelSocios(nombre=f["nombre"], apellido=f["apellido"], email=f["email"], telefono=f["telefono"], activo=f["activo"]),
                juego=f["juego"],
                consola=f["consola"],
                fecha_prestamo=f["fecha_prestamo"],
                fecha_vencimiento=f["fecha_vencimiento"],
                dias_de_atraso=(hoy() - f["fecha_vencimiento"]).days,
            )
            for f in filas
        ]

    def historial_de_socio(self, socio_id):
        return self.listar(socio_id=socio_id)
