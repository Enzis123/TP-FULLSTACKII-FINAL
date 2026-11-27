import pydantic
from uuid import UUID


class modelDesarrolladoras(pydantic.BaseModel):
    nombre: str
    pais: str | None = None


class modelDesarrolladorasActualizar(pydantic.BaseModel):
    nombre: str | None = None
    pais: str | None = None


class modelDesarrolladorasLeer(pydantic.BaseModel):
    id: UUID
    nombre: str
    pais: str | None
