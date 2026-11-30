from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Depends
from database.database_conn import get_db
from interfaces.interfaces import InterfacesJuegos
from managers.managerJuegos import ManagerJuegos
from models.modelJuegos import modelJuegos, modelJuegosActualizar, modelJuegosLeer, modelJuegosFicha
from models.modelConsolas import modelConsolasLeer
from models.modelGeneros import modelGenerosLeer
from models.modelEjemplares import modelEjemplaresLeer

router = APIRouter(prefix="/juegos", tags=["Juegos"])


def get_manager(db=Depends(get_db)) -> InterfacesJuegos:
    return ManagerJuegos(db)


@router.get("", response_model=list[modelJuegosLeer])
def listar_juegos(
    titulo: str | None = None,
    genero_id: UUID | None = None,
    consola_id: UUID | None = None,
    desarrolladora_id: UUID | None = None,
    año_desde: int | None = None,
    año_hasta: int | None = None,
    clasificacion_edad: Literal["E", "E10+", "T", "M"] | None = None,
    manager: InterfacesJuegos = Depends(get_manager),
):
    return manager.listar(titulo, genero_id, consola_id, desarrolladora_id, año_desde, año_hasta, clasificacion_edad)


@router.get("/{id}", response_model=modelJuegosLeer)
def buscar_juego(id: UUID, manager: InterfacesJuegos = Depends(get_manager)):
    return manager.buscar(id)


@router.post("", response_model=modelJuegosLeer, status_code=201)
def crear_juego(datos: modelJuegos, manager: InterfacesJuegos = Depends(get_manager)):
    return manager.crear(datos)


@router.put("/{id}", response_model=modelJuegosLeer)
def editar_juego(id: UUID, datos: modelJuegosActualizar, manager: InterfacesJuegos = Depends(get_manager)):
    return manager.editar(id, datos)


@router.delete("/{id}")
def borrar_juego(id: UUID, manager: InterfacesJuegos = Depends(get_manager)):
    return manager.borrar(id)


@router.get("/{id}/ficha", response_model=modelJuegosFicha)
def ficha_del_juego(id: UUID, manager: InterfacesJuegos = Depends(get_manager)):
    return manager.ficha(id)


@router.get("/{id}/consolas", response_model=list[modelConsolasLeer])
def consolas_del_juego(id: UUID, manager: InterfacesJuegos = Depends(get_manager)):
    return manager.consolas(id)


@router.get("/{id}/generos", response_model=list[modelGenerosLeer])
def generos_del_juego(id: UUID, manager: InterfacesJuegos = Depends(get_manager)):
    return manager.generos(id)


@router.get("/{id}/ejemplares", response_model=list[modelEjemplaresLeer])
def ejemplares_del_juego(id: UUID, manager: InterfacesJuegos = Depends(get_manager)):
    return manager.ejemplares(id)
