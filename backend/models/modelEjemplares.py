import pydantic
from uuid import UUID
from typing import Literal


class modelEjemplares(pydantic.BaseModel):
    juego_id: UUID
    consola_id: UUID
    estado_conservacion: Literal["excelente", "bueno", "regular", "malo"] = "bueno"


class modelEjemplaresActualizar(pydantic.BaseModel):
    estado_conservacion: Literal["excelente", "bueno", "regular", "malo"]


class modelEjemplaresLeer(pydantic.BaseModel):
    id: UUID
    juego: str
    consola: str
    estado_conservacion: str
    disponible: bool
