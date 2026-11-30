from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import (
    routerDesarrolladoras, routerConsolas, routerGeneros, routerJuegos,
    routerEjemplares, routerSocios, routerPrestamos,
)

app = FastAPI(title="Retrolace")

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
