import pydantic
from uuid import UUID
from datetime import date
from models.modelSocios import modelSocios


class modelPrestamos(pydantic.BaseModel):
    socio_id: UUID
    ejemplar_id: UUID
    fecha_prestamo: date | None = None
    fecha_vencimiento: date


class modelPrestamosActualizar(pydantic.BaseModel):
    fecha_prestamo: date | None = None
    fecha_vencimiento: date | None = None


class modelPrestamosLeer(pydantic.BaseModel):
    id: UUID
    socio_id: UUID
    socio: str
    ejemplar_id: UUID
    juego: str
    consola: str
    fecha_prestamo: date
    fecha_vencimiento: date
    fecha_devolucion: date | None
    estado: str


class modelPrestamosVencido(pydantic.BaseModel):
    id: UUID
    socio: modelSocios
    juego: str
    consola: str
    fecha_prestamo: date
    fecha_vencimiento: date
    dias_de_atraso: int
