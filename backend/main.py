from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from errores import NoEncontrado, Conflicto, DatoInvalido
from routers import (
    routerDesarrolladoras, routerConsolas, routerGeneros, routerJuegos,
    routerEjemplares, routerSocios, routerPrestamos,
)

app = FastAPI(title="Biblioteca de juegos retro")

origenes_permitidos = [
    "https://retrolace.netlify.app",
    "http://127.0.0.1:5500",
    "http://localhost:5500",
    "null",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origenes_permitidos,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routerDesarrolladoras.router)
app.include_router(routerConsolas.router)
app.include_router(routerGeneros.router)
app.include_router(routerJuegos.router)
app.include_router(routerEjemplares.router)
app.include_router(routerSocios.router)
app.include_router(routerPrestamos.router)


@app.exception_handler(NoEncontrado)
def no_encontrado(request, error):
    return JSONResponse(status_code=404, content={"detail": str(error)})


@app.exception_handler(Conflicto)
def conflicto(request, error):
    return JSONResponse(status_code=409, content={"detail": str(error)})


@app.exception_handler(DatoInvalido)
def dato_invalido(request, error):
    return JSONResponse(status_code=422, content={"detail": str(error)})
