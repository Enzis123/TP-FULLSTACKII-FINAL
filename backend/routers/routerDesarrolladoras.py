from uuid import UUID
from fastapi import APIRouter, Depends
from database.database_conn import get_db
from interfaces.interfaces import InterfacesDesarrolladoras
from managers.managerDesarrolladoras import ManagerDesarrolladoras
from models.modelDesarrolladoras import modelDesarrolladoras, modelDesarrolladorasActualizar, modelDesarrolladorasLeer
from models.modelJuegos import modelJuegosLeer

router = APIRouter(prefix="/desarrolladoras", tags=["Desarrolladoras"])


def get_manager(db=Depends(get_db)) -> InterfacesDesarrolladoras:
    return ManagerDesarrolladoras(db)


@router.get("", response_model=list[modelDesarrolladorasLeer])
def listar_desarrolladoras(nombre: str | None = None, manager: InterfacesDesarrolladoras = Depends(get_manager)):
    return manager.listar(nombre)


@router.get("/{id}", response_model=modelDesarrolladorasLeer)
def buscar_desarrolladora(id: UUID, manager: InterfacesDesarrolladoras = Depends(get_manager)):
    return manager.buscar(id)


@router.post("", response_model=modelDesarrolladorasLeer, status_code=201)
def crear_desarrolladora(datos: modelDesarrolladoras, manager: InterfacesDesarrolladoras = Depends(get_manager)):
    return manager.crear(datos)


@router.put("/{id}", response_model=modelDesarrolladorasLeer)
def editar_desarrolladora(id: UUID, datos: modelDesarrolladorasActualizar, manager: InterfacesDesarrolladoras = Depends(get_manager)):
    return manager.editar(id, datos)


@router.delete("/{id}")
def borrar_desarrolladora(id: UUID, manager: InterfacesDesarrolladoras = Depends(get_manager)):
    return manager.borrar(id)


@router.get("/{id}/juegos", response_model=list[modelJuegosLeer])
def juegos_de_desarrolladora(id: UUID, manager: InterfacesDesarrolladoras = Depends(get_manager)):
    return manager.juegos(id)
