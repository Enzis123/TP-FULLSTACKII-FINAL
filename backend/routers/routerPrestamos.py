from uuid import UUID
from typing import Literal
from fastapi import APIRouter, Depends
from database.database_conn import get_db
from interfaces.interfaces import InterfacesPrestamos
from managers.managerPrestamos import ManagerPrestamos
from models.modelPrestamos import modelPrestamos, modelPrestamosActualizar, modelPrestamosLeer, modelPrestamosVencido

router = APIRouter(prefix="/prestamos", tags=["Préstamos"])


def get_manager(db=Depends(get_db)) -> InterfacesPrestamos:
    return ManagerPrestamos(db)


@router.get("", response_model=list[modelPrestamosLeer])
def listar_prestamos(
    socio_id: UUID | None = None,
    ejemplar_id: UUID | None = None,
    estado: Literal["vigente", "vencido", "devuelto"] | None = None,
    manager: InterfacesPrestamos = Depends(get_manager),
):
    return manager.listar(socio_id, ejemplar_id, estado)


@router.get("/vencidos", response_model=list[modelPrestamosVencido])
def prestamos_vencidos(manager: InterfacesPrestamos = Depends(get_manager)):
    return manager.vencidos()


@router.get("/{id}", response_model=modelPrestamosLeer)
def buscar_prestamo(id: UUID, manager: InterfacesPrestamos = Depends(get_manager)):
    return manager.buscar(id)


@router.post("", response_model=modelPrestamosLeer, status_code=201)
def crear_prestamo(datos: modelPrestamos, manager: InterfacesPrestamos = Depends(get_manager)):
    return manager.crear(datos)


@router.put("/{id}", response_model=modelPrestamosLeer)
def editar_prestamo(id: UUID, datos: modelPrestamosActualizar, manager: InterfacesPrestamos = Depends(get_manager)):
    return manager.editar(id, datos)


@router.post("/{id}/devolucion", response_model=modelPrestamosLeer)
def devolver_prestamo(id: UUID, manager: InterfacesPrestamos = Depends(get_manager)):
    return manager.devolver(id)


@router.delete("/{id}")
def anular_prestamo(id: UUID, manager: InterfacesPrestamos = Depends(get_manager)):
    return manager.borrar(id)
