from uuid import UUID
from fastapi import APIRouter, Depends
from database.database_conn import get_db
from interfaces.interfaces import InterfacesConsolas
from managers.managerConsolas import ManagerConsolas
from models.modelConsolas import modelConsolas, modelConsolasActualizar, modelConsolasLeer
from models.modelJuegos import modelJuegosLeer

router = APIRouter(prefix="/consolas", tags=["Consolas"])


def get_manager(db=Depends(get_db)) -> InterfacesConsolas:
    return ManagerConsolas(db)


@router.get("", response_model=list[modelConsolasLeer])
def listar_consolas(nombre: str | None = None, manager: InterfacesConsolas = Depends(get_manager)):
    return manager.listar(nombre)


@router.get("/{id}", response_model=modelConsolasLeer)
def buscar_consola(id: UUID, manager: InterfacesConsolas = Depends(get_manager)):
    return manager.buscar(id)


@router.post("", response_model=modelConsolasLeer, status_code=201)
def crear_consola(datos: modelConsolas, manager: InterfacesConsolas = Depends(get_manager)):
    return manager.crear(datos)


@router.put("/{id}", response_model=modelConsolasLeer)
def editar_consola(id: UUID, datos: modelConsolasActualizar, manager: InterfacesConsolas = Depends(get_manager)):
    return manager.editar(id, datos)


@router.delete("/{id}")
def borrar_consola(id: UUID, manager: InterfacesConsolas = Depends(get_manager)):
    return manager.borrar(id)


@router.get("/{id}/juegos", response_model=list[modelJuegosLeer])
def juegos_de_consola(id: UUID, manager: InterfacesConsolas = Depends(get_manager)):
    return manager.juegos(id)
