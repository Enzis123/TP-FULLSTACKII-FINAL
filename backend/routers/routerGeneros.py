from uuid import UUID
from fastapi import APIRouter, Depends
from database.database_conn import get_db
from interfaces.interfaces import InterfacesGeneros
from managers.managerGeneros import ManagerGeneros
from models.modelGeneros import modelGeneros, modelGenerosActualizar, modelGenerosLeer
from models.modelJuegos import modelJuegosLeer

router = APIRouter(prefix="/generos", tags=["Géneros"])

def get_manager(db=Depends(get_db)) -> InterfacesGeneros:
    return ManagerGeneros(db)


@router.get("", response_model=list[modelGenerosLeer])
def listar_generos(nombre: str | None = None, manager: InterfacesGeneros = Depends(get_manager)):
    return manager.listar(nombre)


@router.get("/{id}", response_model=modelGenerosLeer)
def buscar_genero(id: UUID, manager: InterfacesGeneros = Depends(get_manager)):
    return manager.buscar(id)


@router.post("", response_model=modelGenerosLeer, status_code=201)
def crear_genero(datos: modelGeneros, manager: InterfacesGeneros = Depends(get_manager)):
    return manager.crear(datos)


@router.put("/{id}", response_model=modelGenerosLeer)
def editar_genero(id: UUID, datos: modelGenerosActualizar, manager: InterfacesGeneros = Depends(get_manager)):
    return manager.editar(id, datos)


@router.delete("/{id}")
def borrar_genero(id: UUID, manager: InterfacesGeneros = Depends(get_manager)):
    return manager.borrar(id)


@router.get("/{id}/juegos", response_model=list[modelJuegosLeer])
def juegos_de_genero(id: UUID, manager: InterfacesGeneros = Depends(get_manager)):
    return manager.juegos(id)
