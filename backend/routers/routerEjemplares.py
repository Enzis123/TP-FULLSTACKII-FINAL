from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Depends
from database.database_conn import get_db
from interfaces.interfaces import InterfacesEjemplares
from managers.managerEjemplares import ManagerEjemplares
from models.modelEjemplares import modelEjemplares, modelEjemplaresActualizar, modelEjemplaresLeer

router = APIRouter(prefix="/ejemplares", tags=["Ejemplares"])


def get_manager(db=Depends(get_db)) -> InterfacesEjemplares:
    return ManagerEjemplares(db)


@router.get("", response_model=list[modelEjemplaresLeer])
def listar_ejemplares(
    juego_id: UUID | None = None,
    consola_id: UUID | None = None,
    estado_conservacion: Literal["excelente", "bueno", "regular", "malo"] | None = None,
    disponible: bool | None = None,
    manager: InterfacesEjemplares = Depends(get_manager),
):
    return manager.listar(juego_id, consola_id, estado_conservacion, disponible)


@router.get("/{id}", response_model=modelEjemplaresLeer)
def buscar_ejemplar(id: UUID, manager: InterfacesEjemplares = Depends(get_manager)):
    return manager.buscar(id)


@router.post("", response_model=modelEjemplaresLeer, status_code=201)
def crear_ejemplar(datos: modelEjemplares, manager: InterfacesEjemplares = Depends(get_manager)):
    return manager.crear(datos)


@router.put("/{id}", response_model=modelEjemplaresLeer)
def editar_ejemplar(id: UUID, datos: modelEjemplaresActualizar, manager: InterfacesEjemplares = Depends(get_manager)):
    return manager.editar(id, datos)


@router.delete("/{id}")
def borrar_ejemplar(id: UUID, manager: InterfacesEjemplares = Depends(get_manager)):
    return manager.borrar(id)
