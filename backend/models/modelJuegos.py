import pydantic
from uuid import UUID
from typing import Literal
from models.modelDesarrolladoras import modelDesarrolladoras
from models.modelConsolas import modelConsolas


class modelJuegos(pydantic.BaseModel):
    titulo: str
    año_lanzamiento: int
    clasificacion_edad: Literal["E", "E10+", "T", "M"]
    desarrolladora_id: UUID
    consola_ids: list[UUID]
    genero_ids: list[UUID]


class modelJuegosActualizar(pydantic.BaseModel):
    titulo: str | None = None
    año_lanzamiento: int | None = None
    clasificacion_edad: Literal["E", "E10+", "T", "M"] | None = None
    desarrolladora_id: UUID | None = None
    consola_ids: list[UUID] | None = None
    genero_ids: list[UUID] | None = None


class modelJuegosLeer(pydantic.BaseModel):
    id: UUID
    titulo: str
    año_lanzamiento: int
    clasificacion_edad: str
    desarrolladora: str
    consolas: list[str]
    generos: list[str]
    ejemplares_disponibles: int


class modelJuegosFicha(pydantic.BaseModel):
    id: UUID
    titulo: str
    año_lanzamiento: int
    clasificacion_edad: str
    desarrolladora: modelDesarrolladoras
    consolas: list[modelConsolas]
    generos: list[str]
    ejemplares_totales: int
    ejemplares_disponibles: int
