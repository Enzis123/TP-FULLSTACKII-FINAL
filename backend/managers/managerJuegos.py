import uuid
from errores import NoEncontrado, Conflicto, DatoInvalido
from interfaces.interfaces import InterfacesJuegos
from models.modelDesarrolladoras import modelDesarrolladoras
from models.modelConsolas import modelConsolas, modelConsolasLeer
from models.modelGeneros import modelGenerosLeer
from models.modelJuegos import modelJuegosLeer, modelJuegosFicha
from managers.funciones import elegir
from managers.managerEjemplares import ManagerEjemplares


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

        if condiciones:
            consulta += " WHERE " + " AND ".join(condiciones)
        filas = self.db.execute(consulta, valores).fetchall()
        if titulo:
            filas = [f for f in filas if titulo.lower() in f["titulo"].lower()]
        return [self.completar(f) for f in filas]

    def buscar(self, id):
        fila = self.db.execute(SELECT_JUEGOS + " WHERE j.id = %s", (id,)).fetchone()
        if fila is None:
            raise NoEncontrado(f"No existe el juego {id}")
        return self.completar(fila)

    def completar(self, juego):
        consolas = self.db.execute(
            "SELECT c.nombre FROM juego_consola jc LEFT JOIN consolas c ON c.id = jc.consola_id "
            "WHERE jc.juego_id = %s",
            (juego["id"],),
        ).fetchall()
        generos = self.db.execute(
            "SELECT g.nombre FROM juego_genero jg LEFT JOIN generos g ON g.id = jg.genero_id "
            "WHERE jg.juego_id = %s",
            (juego["id"],),
        ).fetchall()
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
        generos = self.db.execute(
            "SELECT g.nombre FROM generos g LEFT JOIN juego_genero jg ON jg.genero_id = g.id "
            "WHERE jg.juego_id = %s",
            (id,),
        ).fetchall()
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
        return [modelConsolasLeer(**f) for f in filas]

    def generos(self, id):
        self.buscar(id)
        filas = self.db.execute(
            "SELECT g.* FROM generos g LEFT JOIN juego_genero jg ON jg.genero_id = g.id "
            "WHERE jg.juego_id = %s",
            (id,),
        ).fetchall()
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
