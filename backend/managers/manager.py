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


def nombre_repetido(db, tabla, nombre, id_actual=None):
    fila = db.execute(
        f"SELECT 1 FROM {tabla} WHERE lower(nombre) = lower(%s) AND id IS DISTINCT FROM %s", (nombre, id_actual)
    ).fetchone()
    return fila is not None


class ManagerDesarrolladoras(InterfacesDesarrolladoras):

    def __init__(self, db):
        self.db = db

    def listar(self, nombre=None):
        if nombre:
            filas = self.db.execute(
                "SELECT * FROM desarrolladoras WHERE nombre ILIKE %s ORDER BY nombre", (f"%{nombre}%",)
            ).fetchall()
        else:
            filas = self.db.execute("SELECT * FROM desarrolladoras ORDER BY nombre").fetchall()
        return [modelDesarrolladorasLeer(**f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute("SELECT * FROM desarrolladoras WHERE id = %s", (id,)).fetchone()
        if fila is None:
            raise NoEncontrado(f"No existe la desarrolladora {id}")
        return modelDesarrolladorasLeer(**fila)

    def crear(self, d):
        if nombre_repetido(self.db, "desarrolladoras", d.nombre):
            raise Conflicto(f"Ya existe la desarrolladora {d.nombre}")
        fila = self.db.execute(
            "INSERT INTO desarrolladoras (nombre, pais) VALUES (%s, %s) RETURNING *", (d.nombre, d.pais)
        ).fetchone()
        self.db.commit()
        return modelDesarrolladorasLeer(**fila)

    def editar(self, id, d):
        self.buscar(id)
        if d.nombre and nombre_repetido(self.db, "desarrolladoras", d.nombre, id):
            raise Conflicto(f"Ya existe la desarrolladora {d.nombre}")
        fila = self.db.execute(
            "UPDATE desarrolladoras SET nombre = COALESCE(%s, nombre), pais = COALESCE(%s, pais) "
            "WHERE id = %s RETURNING *",
            (d.nombre, d.pais, id),
        ).fetchone()
        self.db.commit()
        return modelDesarrolladorasLeer(**fila)

    def borrar(self, id):
        self.buscar(id)
        if self.db.execute("SELECT 1 FROM juegos WHERE desarrolladora_id = %s", (id,)).fetchone():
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
        if nombre:
            filas = self.db.execute(
                "SELECT * FROM consolas WHERE nombre ILIKE %s ORDER BY año_lanzamiento", (f"%{nombre}%",)
            ).fetchall()
        else:
            filas = self.db.execute("SELECT * FROM consolas ORDER BY año_lanzamiento").fetchall()
        return [modelConsolasLeer(**f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute("SELECT * FROM consolas WHERE id = %s", (id,)).fetchone()
        if fila is None:
            raise NoEncontrado(f"No existe la consola {id}")
        return modelConsolasLeer(**fila)

    def crear(self, d):
        if nombre_repetido(self.db, "consolas", d.nombre):
            raise Conflicto(f"Ya existe la consola {d.nombre}")
        fila = self.db.execute(
            "INSERT INTO consolas (nombre, fabricante, año_lanzamiento) VALUES (%s, %s, %s) RETURNING *",
            (d.nombre, d.fabricante, d.año_lanzamiento),
        ).fetchone()
        self.db.commit()
        return modelConsolasLeer(**fila)

    def editar(self, id, d):
        self.buscar(id)
        if d.nombre and nombre_repetido(self.db, "consolas", d.nombre, id):
            raise Conflicto(f"Ya existe la consola {d.nombre}")
        if d.año_lanzamiento:
            self.controlar_año_de_sus_juegos(id, d.año_lanzamiento)
        fila = self.db.execute(
            "UPDATE consolas SET nombre = COALESCE(%s, nombre), fabricante = COALESCE(%s, fabricante), "
            "año_lanzamiento = COALESCE(%s, año_lanzamiento) WHERE id = %s RETURNING *",
            (d.nombre, d.fabricante, d.año_lanzamiento, id),
        ).fetchone()
        self.db.commit()
        return modelConsolasLeer(**fila)

    def controlar_año_de_sus_juegos(self, id, año_nuevo):
        juegos = self.db.execute(
            "SELECT j.id, j.titulo, j.año_lanzamiento FROM juegos j "
            "LEFT JOIN juego_consola jc ON jc.juego_id = j.id "
            "WHERE jc.consola_id = %s AND j.año_lanzamiento < %s",
            (id, año_nuevo),
        ).fetchall()
        for j in juegos:
            otra = self.db.execute(
                "SELECT MIN(c.año_lanzamiento) AS minimo FROM juego_consola jc "
                "LEFT JOIN consolas c ON c.id = jc.consola_id WHERE jc.juego_id = %s AND c.id <> %s",
                (j["id"], id),
            ).fetchone()["minimo"]
            mas_antigua = min(año_nuevo, otra) if otra else año_nuevo
            if j["año_lanzamiento"] < mas_antigua:
                raise DatoInvalido(
                    f"No se puede: {j['titulo']} ({j['año_lanzamiento']}) quedaría antes que su consola más antigua"
                )

    def borrar(self, id):
        self.buscar(id)
        if self.db.execute("SELECT 1 FROM juego_consola WHERE consola_id = %s", (id,)).fetchone():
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
        if nombre:
            filas = self.db.execute(
                "SELECT * FROM generos WHERE nombre ILIKE %s ORDER BY nombre", (f"%{nombre}%",)
            ).fetchall()
        else:
            filas = self.db.execute("SELECT * FROM generos ORDER BY nombre").fetchall()
        return [modelGenerosLeer(**f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute("SELECT * FROM generos WHERE id = %s", (id,)).fetchone()
        if fila is None:
            raise NoEncontrado(f"No existe el género {id}")
        return modelGenerosLeer(**fila)

    def crear(self, d):
        if nombre_repetido(self.db, "generos", d.nombre):
            raise Conflicto(f"Ya existe el género {d.nombre}")
        fila = self.db.execute("INSERT INTO generos (nombre) VALUES (%s) RETURNING *", (d.nombre,)).fetchone()
        self.db.commit()
        return modelGenerosLeer(**fila)

    def editar(self, id, d):
        self.buscar(id)
        if d.nombre and nombre_repetido(self.db, "generos", d.nombre, id):
            raise Conflicto(f"Ya existe el género {d.nombre}")
        fila = self.db.execute(
            "UPDATE generos SET nombre = COALESCE(%s, nombre) WHERE id = %s RETURNING *", (d.nombre, id)
        ).fetchone()
        self.db.commit()
        return modelGenerosLeer(**fila)

    def borrar(self, id):
        self.buscar(id)
        if self.db.execute("SELECT 1 FROM juego_genero WHERE genero_id = %s", (id,)).fetchone():
            raise Conflicto("No se puede borrar: el género tiene juegos")
        self.db.execute("DELETE FROM generos WHERE id = %s", (id,))
        self.db.commit()
        return {"mensaje": "Género borrado"}

    def juegos(self, id):
        self.buscar(id)
        return ManagerJuegos(self.db).listar(genero_id=id)


SELECT_JUEGOS = """
SELECT j.id, j.titulo, j.año_lanzamiento, j.clasificacion_edad,
       d.nombre AS desarrolladora,
       ARRAY(SELECT c.nombre FROM juego_consola jc LEFT JOIN consolas c ON c.id = jc.consola_id
             WHERE jc.juego_id = j.id ORDER BY c.año_lanzamiento) AS consolas,
       ARRAY(SELECT g.nombre FROM juego_genero jg LEFT JOIN generos g ON g.id = jg.genero_id
             WHERE jg.juego_id = j.id ORDER BY g.nombre) AS generos,
       (SELECT COUNT(*) FROM ejemplares e WHERE e.juego_id = j.id AND e.disponible) AS ejemplares_disponibles
FROM juegos j
LEFT JOIN desarrolladoras d ON d.id = j.desarrolladora_id
"""


class ManagerJuegos(InterfacesJuegos):

    def __init__(self, db):
        self.db = db

    def listar(self, titulo=None, genero_id=None, consola_id=None, desarrolladora_id=None,
               año_desde=None, año_hasta=None, clasificacion_edad=None):
        condiciones = []
        valores = []
        if titulo:
            condiciones.append("j.titulo ILIKE %s")
            valores.append(f"%{titulo}%")
        if genero_id:
            condiciones.append("j.id IN (SELECT juego_id FROM juego_genero WHERE genero_id = %s)")
            valores.append(genero_id)
        if consola_id:
            condiciones.append("j.id IN (SELECT juego_id FROM juego_consola WHERE consola_id = %s)")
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

        filas = self.db.execute(SELECT_JUEGOS + armar_where(condiciones) + " ORDER BY j.titulo", valores).fetchall()
        return [modelJuegosLeer(**f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute(SELECT_JUEGOS + " WHERE j.id = %s", (id,)).fetchone()
        if fila is None:
            raise NoEncontrado(f"No existe el juego {id}")
        return modelJuegosLeer(**fila)

    def crear(self, d):
        self.controlar(d.desarrolladora_id, d.consola_ids, d.genero_ids, d.año_lanzamiento)
        id = self.db.execute(
            "INSERT INTO juegos (titulo, año_lanzamiento, clasificacion_edad, desarrolladora_id) "
            "VALUES (%s, %s, %s, %s) RETURNING id",
            (d.titulo, d.año_lanzamiento, d.clasificacion_edad, d.desarrolladora_id),
        ).fetchone()["id"]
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
                    "SELECT 1 FROM ejemplares WHERE juego_id = %s AND consola_id = %s", (id, consola_id)
                ).fetchone():
                    raise Conflicto("No se puede quitar una consola que tiene ejemplares de este juego")
            self.db.execute("DELETE FROM juego_consola WHERE juego_id = %s", (id,))
            self.guardar_consolas(id, d.consola_ids)

        if d.genero_ids:
            self.db.execute("DELETE FROM juego_genero WHERE juego_id = %s", (id,))
            self.guardar_generos(id, d.genero_ids)

        self.db.execute(
            "UPDATE juegos SET titulo = COALESCE(%s, titulo), año_lanzamiento = %s, "
            "clasificacion_edad = COALESCE(%s, clasificacion_edad), desarrolladora_id = %s WHERE id = %s",
            (d.titulo, año, d.clasificacion_edad, desarrolladora_id, id),
        )
        self.db.commit()
        return self.buscar(id)

    def borrar(self, id):
        self.buscar(id)
        if self.db.execute(
            "SELECT 1 FROM ejemplares WHERE juego_id = %s AND disponible = FALSE", (id,)
        ).fetchone():
            raise Conflicto("No se puede borrar: el juego tiene ejemplares prestados")
        if self.db.execute(
            "SELECT 1 FROM prestamos p LEFT JOIN ejemplares e ON e.id = p.ejemplar_id WHERE e.juego_id = %s", (id,)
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
            "LEFT JOIN juego_consola jc ON jc.consola_id = c.id WHERE jc.juego_id = %s ORDER BY c.año_lanzamiento",
            (id,),
        ).fetchall()
        generos = self.db.execute(
            "SELECT g.nombre FROM generos g LEFT JOIN juego_genero jg ON jg.genero_id = g.id "
            "WHERE jg.juego_id = %s ORDER BY g.nombre",
            (id,),
        ).fetchall()
        copias = self.db.execute(
            "SELECT COUNT(*) AS totales, COUNT(*) FILTER (WHERE disponible) AS disponibles "
            "FROM ejemplares WHERE juego_id = %s",
            (id,),
        ).fetchone()

        return modelJuegosFicha(
            id=juego["id"],
            titulo=juego["titulo"],
            año_lanzamiento=juego["año_lanzamiento"],
            clasificacion_edad=juego["clasificacion_edad"],
            desarrolladora=modelDesarrolladoras(nombre=juego["dev_nombre"], pais=juego["dev_pais"]),
            consolas=[modelConsolas(**c) for c in consolas],
            generos=[g["nombre"] for g in generos],
            ejemplares_totales=copias["totales"],
            ejemplares_disponibles=copias["disponibles"],
        )

    def consolas(self, id):
        self.buscar(id)
        filas = self.db.execute(
            "SELECT c.* FROM consolas c LEFT JOIN juego_consola jc ON jc.consola_id = c.id "
            "WHERE jc.juego_id = %s ORDER BY c.año_lanzamiento",
            (id,),
        ).fetchall()
        return [modelConsolasLeer(**f) for f in filas]

    def generos(self, id):
        self.buscar(id)
        filas = self.db.execute(
            "SELECT g.* FROM generos g LEFT JOIN juego_genero jg ON jg.genero_id = g.id "
            "WHERE jg.juego_id = %s ORDER BY g.nombre",
            (id,),
        ).fetchall()
        return [modelGenerosLeer(**f) for f in filas]

    def ejemplares(self, id):
        self.buscar(id)
        return ManagerEjemplares(self.db).listar(juego_id=id)


    def controlar(self, desarrolladora_id, consola_ids, genero_ids, año):
        if not consola_ids or not genero_ids:
            raise DatoInvalido("El juego tiene que tener al menos una consola y un género")
        if not self.db.execute("SELECT 1 FROM desarrolladoras WHERE id = %s", (desarrolladora_id,)).fetchone():
            raise NoEncontrado(f"No existe la desarrolladora {desarrolladora_id}")
        for consola_id in consola_ids:
            if not self.db.execute("SELECT 1 FROM consolas WHERE id = %s", (consola_id,)).fetchone():
                raise NoEncontrado(f"No existe la consola {consola_id}")
        for genero_id in genero_ids:
            if not self.db.execute("SELECT 1 FROM generos WHERE id = %s", (genero_id,)).fetchone():
                raise NoEncontrado(f"No existe el género {genero_id}")

        mas_antigua = self.db.execute(
            "SELECT nombre, año_lanzamiento FROM consolas WHERE id = ANY(%s) ORDER BY año_lanzamiento LIMIT 1",
            (consola_ids,),
        ).fetchone()
        if año < mas_antigua["año_lanzamiento"]:
            raise DatoInvalido(
                f"El juego ({año}) no puede ser anterior a su consola más antigua: "
                f"{mas_antigua['nombre']} ({mas_antigua['año_lanzamiento']})"
            )

    def guardar_consolas(self, id, consola_ids):
        for consola_id in consola_ids:
            self.db.execute(
                "INSERT INTO juego_consola (juego_id, consola_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                (id, consola_id),
            )

    def guardar_generos(self, id, genero_ids):
        for genero_id in genero_ids:
            self.db.execute(
                "INSERT INTO juego_genero (juego_id, genero_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                (id, genero_id),
            )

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
        filas = self.db.execute(
            SELECT_EJEMPLARES + armar_where(condiciones) + " ORDER BY j.titulo, e.id", valores
        ).fetchall()
        return [modelEjemplaresLeer(**f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute(SELECT_EJEMPLARES + " WHERE e.id = %s", (id,)).fetchone()
        if fila is None:
            raise NoEncontrado(f"No existe el ejemplar {id}")
        return modelEjemplaresLeer(**fila)

    def crear(self, d):
        if not self.db.execute("SELECT 1 FROM juegos WHERE id = %s", (d.juego_id,)).fetchone():
            raise NoEncontrado(f"No existe el juego {d.juego_id}")
        if not self.db.execute("SELECT 1 FROM consolas WHERE id = %s", (d.consola_id,)).fetchone():
            raise NoEncontrado(f"No existe la consola {d.consola_id}")
        if not self.db.execute(
            "SELECT 1 FROM juego_consola WHERE juego_id = %s AND consola_id = %s", (d.juego_id, d.consola_id)
        ).fetchone():
            raise DatoInvalido("Ese juego no salió para esa consola")
        id = self.db.execute(
            "INSERT INTO ejemplares (juego_id, consola_id, estado_conservacion) VALUES (%s, %s, %s) RETURNING id",
            (d.juego_id, d.consola_id, d.estado_conservacion),
        ).fetchone()["id"]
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
        if self.db.execute("SELECT 1 FROM prestamos WHERE ejemplar_id = %s", (id,)).fetchone():
            raise Conflicto("No se puede borrar: el ejemplar tiene historial de préstamos")
        self.db.execute("DELETE FROM ejemplares WHERE id = %s", (id,))
        self.db.commit()
        return {"mensaje": "Ejemplar borrado"}


class ManagerSocios(InterfacesSocios):

    def __init__(self, db):
        self.db = db

    def listar(self, nombre=None, activo=None):
        condiciones = []
        valores = []
        if nombre:
            condiciones.append("(nombre ILIKE %s OR apellido ILIKE %s)")
            valores += [f"%{nombre}%", f"%{nombre}%"]
        if activo is not None:
            condiciones.append("activo = %s")
            valores.append(activo)
        filas = self.db.execute(
            "SELECT * FROM socios" + armar_where(condiciones) + " ORDER BY apellido, nombre", valores
        ).fetchall()
        return [modelSociosLeer(**f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute("SELECT * FROM socios WHERE id = %s", (id,)).fetchone()
        if fila is None:
            raise NoEncontrado(f"No existe el socio {id}")
        return modelSociosLeer(**fila)

    def crear(self, d):
        if self.email_repetido(d.email):
            raise Conflicto(f"Ya existe un socio con el email {d.email}")
        fila = self.db.execute(
            "INSERT INTO socios (nombre, apellido, email, telefono, activo) VALUES (%s, %s, %s, %s, %s) RETURNING *",
            (d.nombre, d.apellido, d.email, d.telefono, d.activo),
        ).fetchone()
        self.db.commit()
        return modelSociosLeer(**fila)

    def editar(self, id, d):
        self.buscar(id)
        if d.email and self.email_repetido(d.email, id):
            raise Conflicto(f"Ya existe un socio con el email {d.email}")
        fila = self.db.execute(
            "UPDATE socios SET nombre = COALESCE(%s, nombre), apellido = COALESCE(%s, apellido), "
            "email = COALESCE(%s, email), telefono = COALESCE(%s, telefono), activo = COALESCE(%s, activo) "
            "WHERE id = %s RETURNING *",
            (d.nombre, d.apellido, d.email, d.telefono, d.activo, id),
        ).fetchone()
        self.db.commit()
        return modelSociosLeer(**fila)

    def borrar(self, id):
        self.buscar(id)
        if self.db.execute("SELECT 1 FROM prestamos WHERE socio_id = %s", (id,)).fetchone():
            raise Conflicto("No se puede borrar: el socio tiene préstamos. Ponelo como inactivo")
        self.db.execute("DELETE FROM socios WHERE id = %s", (id,))
        self.db.commit()
        return {"mensaje": "Socio borrado"}

    def historial(self, id):
        self.buscar(id)
        return ManagerPrestamos(self.db).historial_de_socio(id)

    def email_repetido(self, email, id_actual=None):
        fila = self.db.execute(
            "SELECT 1 FROM socios WHERE lower(email) = lower(%s) AND id IS DISTINCT FROM %s", (email, id_actual)
        ).fetchone()
        return fila is not None


SELECT_PRESTAMOS = """
SELECT p.id, p.socio_id, s.apellido || ', ' || s.nombre AS socio, p.ejemplar_id,
       j.titulo AS juego, c.nombre AS consola,
       p.fecha_prestamo, p.fecha_vencimiento, p.fecha_devolucion
FROM prestamos p
LEFT JOIN socios s ON s.id = p.socio_id
LEFT JOIN ejemplares e ON e.id = p.ejemplar_id
LEFT JOIN juegos j ON j.id = e.juego_id
LEFT JOIN consolas c ON c.id = e.consola_id
"""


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
        filas = self.db.execute(
            SELECT_PRESTAMOS + armar_where(condiciones) + " ORDER BY p.fecha_prestamo DESC, p.id DESC", valores
        ).fetchall()

        prestamos = []
        for f in filas:
            f["estado"] = calcular_estado(f)
            if estado is None or f["estado"] == estado:
                prestamos.append(modelPrestamosLeer(**f))
        return prestamos

    def buscar(self, id):
        fila = self.db.execute(SELECT_PRESTAMOS + " WHERE p.id = %s", (id,)).fetchone()
        if fila is None:
            raise NoEncontrado(f"No existe el préstamo {id}")
        fila["estado"] = calcular_estado(fila)
        return modelPrestamosLeer(**fila)

    def crear(self, d):
        fecha_prestamo = d.fecha_prestamo or hoy()
        if d.fecha_vencimiento < fecha_prestamo:
            raise DatoInvalido("La fecha de vencimiento no puede ser antes de la fecha del préstamo")

        socio = self.db.execute("SELECT * FROM socios WHERE id = %s FOR UPDATE", (d.socio_id,)).fetchone()
        if socio is None:
            raise NoEncontrado(f"No existe el socio {d.socio_id}")

        if not socio["activo"]:
            raise Conflicto("El socio está inactivo: no puede retirar juegos")

        vencidos = self.db.execute(
            "SELECT COUNT(*) AS n FROM prestamos "
            "WHERE socio_id = %s AND fecha_devolucion IS NULL AND fecha_vencimiento < %s",
            (d.socio_id, hoy()),
        ).fetchone()["n"]
        if vencidos > 0:
            raise Conflicto("El socio tiene préstamos vencidos: primero tiene que devolverlos")

        sin_devolver = self.db.execute(
            "SELECT COUNT(*) AS n FROM prestamos WHERE socio_id = %s AND fecha_devolucion IS NULL",
            (d.socio_id,),
        ).fetchone()["n"]
        if sin_devolver >= MAX_PRESTAMOS:
            raise Conflicto(f"El socio ya tiene {MAX_PRESTAMOS} préstamos vigentes")

        ejemplar = self.db.execute(
            "SELECT * FROM ejemplares WHERE id = %s FOR UPDATE", (d.ejemplar_id,)
        ).fetchone()
        if ejemplar is None:
            raise NoEncontrado(f"No existe el ejemplar {d.ejemplar_id}")

        if not ejemplar["disponible"]:
            raise Conflicto("El ejemplar no está disponible: ya está prestado")

        id = self.db.execute(
            "INSERT INTO prestamos (socio_id, ejemplar_id, fecha_prestamo, fecha_vencimiento) "
            "VALUES (%s, %s, %s, %s) RETURNING id",
            (d.socio_id, d.ejemplar_id, fecha_prestamo, d.fecha_vencimiento),
        ).fetchone()["id"]

        self.db.execute("UPDATE ejemplares SET disponible = FALSE WHERE id = %s", (d.ejemplar_id,))
        self.db.commit()
        return self.buscar(id)

    def devolver(self, id):
        prestamo = self.db.execute("SELECT * FROM prestamos WHERE id = %s FOR UPDATE", (id,)).fetchone()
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
        prestamo = self.db.execute("SELECT * FROM prestamos WHERE id = %s FOR UPDATE", (id,)).fetchone()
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
            "WHERE p.fecha_devolucion IS NULL AND p.fecha_vencimiento < %s "
            "ORDER BY p.fecha_vencimiento",
            (hoy(),),
        ).fetchall()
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
