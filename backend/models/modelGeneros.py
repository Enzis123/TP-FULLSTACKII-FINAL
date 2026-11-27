import pydantic
from uuid import UUID


class modelGeneros(pydantic.BaseModel):
    nombre: str


class modelGenerosActualizar(pydantic.BaseModel):
    nombre: str | None = None


class modelGenerosLeer(pydantic.BaseModel):
    id: UUID
    nombre: str
