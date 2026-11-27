import pydantic
from uuid import UUID


class modelSocios(pydantic.BaseModel):
    nombre: str
    apellido: str
    email: str
    telefono: str | None = None
    activo: bool = True


class modelSociosActualizar(pydantic.BaseModel):
    nombre: str | None = None
    apellido: str | None = None
    email: str | None = None
    telefono: str | None = None
    activo: bool | None = None


class modelSociosLeer(pydantic.BaseModel):
    id: UUID
    nombre: str
    apellido: str
    email: str
    telefono: str | None
    activo: bool
