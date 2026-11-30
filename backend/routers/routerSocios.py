from uuid import UUID
from fastapi import APIRouter, Depends
from database.database_conn import get_db
from interfaces.interfaces import InterfacesSocios
from managers.managerSocios import ManagerSocios
from models.modelSocios import modelSocios, modelSociosActualizar, modelSociosLeer
from models.modelPrestamos import modelPrestamosLeer

router = APIRouter(prefix="/socios", tags=["Socios"])


def get_manager(db=Depends(get_db)) -> InterfacesSocios:
    return ManagerSocios(db)


@router.get("", response_model=list[modelSociosLeer])
def listar_socios(nombre: str | None = None, activo: bool | None = None, manager: InterfacesSocios = Depends(get_manager)):
    return manager.listar(nombre, activo)


@router.get("/{id}", response_model=modelSociosLeer)
def buscar_socio(id: UUID, manager: InterfacesSocios = Depends(get_manager)):
    return manager.buscar(id)


@router.post("", response_model=modelSociosLeer, status_code=201)
def crear_socio(datos: modelSocios, manager: InterfacesSocios = Depends(get_manager)):
    return manager.crear(datos)


@router.put("/{id}", response_model=modelSociosLeer)
def editar_socio(id: UUID, datos: modelSociosActualizar, manager: InterfacesSocios = Depends(get_manager)):
    return manager.editar(id, datos)


@router.delete("/{id}")
def borrar_socio(id: UUID, manager: InterfacesSocios = Depends(get_manager)):
    return manager.borrar(id)


@router.get("/{id}/prestamos", response_model=list[modelPrestamosLeer])
def historial_del_socio(id: UUID, manager: InterfacesSocios = Depends(get_manager)):
    return manager.historial(id)
