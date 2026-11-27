import pydantic
from uuid import UUID


class modelConsolas(pydantic.BaseModel):
    nombre: str
    fabricante: str
    año_lanzamiento: int


class modelConsolasActualizar(pydantic.BaseModel):
    nombre: str | None = None
    fabricante: str | None = None
    año_lanzamiento: int | None = None


class modelConsolasLeer(pydantic.BaseModel):
    id: UUID
    nombre: str
    fabricante: str
    año_lanzamiento: int
