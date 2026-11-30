import uuid
from datetime import date
from fastapi import HTTPException
from interfaces.interfaces import InterfacesPrestamos
from models.modelSocios import modelSocios
from models.modelPrestamos import modelPrestamosLeer, modelPrestamosVencido


MAX_PRESTAMOS = 3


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
        consulta = SELECT_PRESTAMOS
        if condiciones:
            consulta += " WHERE " + " AND ".join(condiciones)
        filas = self.db.execute(consulta, valores).fetchall()

        prestamos = []
        for f in filas:
            f["socio"] = f["socio_apellido"] + ", " + f["socio_nombre"]
            if f["fecha_devolucion"] is not None:
                f["estado"] = "devuelto"
            elif f["fecha_vencimiento"] < date.today():
                f["estado"] = "vencido"
            else:
                f["estado"] = "vigente"
            if estado is None or f["estado"] == estado:
                prestamos.append(modelPrestamosLeer(**f))
        return prestamos

    def buscar(self, id):
        fila = self.db.execute(SELECT_PRESTAMOS + " WHERE p.id = %s", (id,)).fetchone()
        if fila is None:
            raise HTTPException(status_code=404, detail=f"No existe el préstamo {id}")
        fila["socio"] = fila["socio_apellido"] + ", " + fila["socio_nombre"]
        if fila["fecha_devolucion"] is not None:
            fila["estado"] = "devuelto"
        elif fila["fecha_vencimiento"] < date.today():
            fila["estado"] = "vencido"
        else:
            fila["estado"] = "vigente"
        return modelPrestamosLeer(**fila)

    def crear(self, d):
        fecha_prestamo = d.fecha_prestamo or date.today()
        if d.fecha_vencimiento < fecha_prestamo:
            raise HTTPException(status_code=422, detail="La fecha de vencimiento no puede ser antes de la fecha del préstamo")

        socio = self.db.execute("SELECT * FROM socios WHERE id = %s", (d.socio_id,)).fetchone()
        if socio is None:
            raise HTTPException(status_code=404, detail=f"No existe el socio {d.socio_id}")

        if not socio["activo"]:
            raise HTTPException(status_code=409, detail="El socio está inactivo: no puede retirar juegos")

        sin_devolver = self.db.execute(
            "SELECT * FROM prestamos WHERE socio_id = %s AND fecha_devolucion IS NULL", (d.socio_id,)
        ).fetchall()
        for p in sin_devolver:
            if p["fecha_vencimiento"] < date.today():
                raise HTTPException(status_code=409, detail="El socio tiene préstamos vencidos: primero tiene que devolverlos")
        if len(sin_devolver) >= MAX_PRESTAMOS:
            raise HTTPException(status_code=409, detail=f"El socio ya tiene {MAX_PRESTAMOS} préstamos vigentes")

        ejemplar = self.db.execute("SELECT * FROM ejemplares WHERE id = %s", (d.ejemplar_id,)).fetchone()
        if ejemplar is None:
            raise HTTPException(status_code=404, detail=f"No existe el ejemplar {d.ejemplar_id}")

        if not ejemplar["disponible"]:
            raise HTTPException(status_code=409, detail="El ejemplar no está disponible: ya está prestado")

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
            raise HTTPException(status_code=404, detail=f"No existe el préstamo {id}")

        if prestamo["fecha_devolucion"] is not None:
            raise HTTPException(status_code=409, detail="Ese préstamo ya fue devuelto")

        self.db.execute("UPDATE prestamos SET fecha_devolucion = %s WHERE id = %s", (date.today(), id))
        self.db.execute("UPDATE ejemplares SET disponible = TRUE WHERE id = %s", (prestamo["ejemplar_id"],))
        self.db.commit()
        return self.buscar(id)

    def editar(self, id, d):
        prestamo = self.buscar(id)
        if prestamo.fecha_devolucion is not None:
            raise HTTPException(status_code=409, detail="Ese préstamo ya fue devuelto: no se puede modificar")

        fecha_prestamo = d.fecha_prestamo or prestamo.fecha_prestamo
        fecha_vencimiento = d.fecha_vencimiento or prestamo.fecha_vencimiento
        if fecha_vencimiento < fecha_prestamo:
            raise HTTPException(status_code=422, detail="La fecha de vencimiento no puede ser antes de la fecha del préstamo")

        self.db.execute(
            "UPDATE prestamos SET fecha_prestamo = %s, fecha_vencimiento = %s WHERE id = %s",
            (fecha_prestamo, fecha_vencimiento, id),
        )
        self.db.commit()
        return self.buscar(id)

    def borrar(self, id):
        prestamo = self.db.execute("SELECT * FROM prestamos WHERE id = %s", (id,)).fetchone()
        if prestamo is None:
            raise HTTPException(status_code=404, detail=f"No existe el préstamo {id}")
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
            (date.today(),),
        ).fetchall()
        return [
            modelPrestamosVencido(
                id=f["id"],
                socio=modelSocios(nombre=f["nombre"], apellido=f["apellido"], email=f["email"], telefono=f["telefono"], activo=f["activo"]),
                juego=f["juego"],
                consola=f["consola"],
                fecha_prestamo=f["fecha_prestamo"],
                fecha_vencimiento=f["fecha_vencimiento"],
                dias_de_atraso=(date.today() - f["fecha_vencimiento"]).days,
            )
            for f in filas
        ]
