# Biblioteca Retro — TP FINAL

### Alumno: Enzo Benjamin Romero
### Curso: 6to 5ta

**Página online:** https://retrolace.netlify.app  
**API online:** https://biblioteca-retro-api.onrender.com/docs

---

## ¿Qué es `Biblioteca Retro`?

* Es el sistema de una **biblioteca comunitaria de juegos retro**: los socios coleccionistas se llevan prestados cartuchos y discos de consolas clásicas y los devuelven dentro de un plazo.

* Es la continuación de mi TP anterior ([GreenScapes](https://github.com/Enzis123/full-stackiiiiiiiiii)). Mantuve la misma forma de trabajar (backend en FastAPI, frontend en HTML/CSS/JS), pero ahora:
  * La base de datos es **PostgreSQL en Supabase** (antes era SQLite).
  * Hay **varias tablas relacionadas** (antes había una sola).
  * Cada recurso tiene su **router**, su **interfaz** y su **manager**.

* **¿Para quién es?** La biblioteca es un **local físico con un mostrador**. Los cartuchos se entregan y se reciben en mano, así que el préstamo lo registra el **cajero** cuando el socio va al local; el socio no pide préstamos desde su casa. El sistema controla las reglas (máximo 3 préstamos, sin vencidos, socio activo) en el momento en que el cajero registra el préstamo.

* La app tiene tres páginas:
  * **Catálogo** (`index.html`) — **para los socios**, pública: todos los juegos, con búsqueda por título, por consola y por género (acción, lucha, plataformas…), y cuántas copias hay disponibles. Sirve para fijarse desde casa si hay copias antes de ir al local.
  * **Mostrador** (`admin.html`) — **para el cajero**: registrar un préstamo con sus fechas (año-mes-día), ver lo que falta devolver **agrupado por socio**, cambiar las fechas de un préstamo, registrar devoluciones y ver los vencidos con el email del socio para avisarle.
  * **Socios** (`socios.html`) — **para el cajero**: anotar socios nuevos, editarlos y darlos de baja (ponerlos inactivos).

* Los juegos, consolas, géneros, desarrolladoras y ejemplares se cargan desde la documentación automática de la API (`/docs`).

---

## Estructura del proyecto

```
TP-FULLSTACKII-FINAL/
├── README.md
├── backend/
│   ├── main.py                    → app FastAPI, CORS, routers y errores
│   ├── errores.py                 → errores propios (404, 409, 422)
│   ├── models/                    → modelos Pydantic (modelX, modelXActualizar y modelXLeer)
│   │   ├── modelDesarrolladoras.py
│   │   ├── modelConsolas.py
│   │   ├── modelGeneros.py
│   │   ├── modelJuegos.py
│   │   ├── modelEjemplares.py
│   │   ├── modelSocios.py
│   │   └── modelPrestamos.py
│   ├── interfaces/
│   │   └── interfaces.py          → una interfaz (clase abstracta) por manager
│   ├── managers/
│   │   ├── funciones.py           → elegir(): al editar, deja el valor que estaba si no se mandó uno nuevo
│   │   ├── managerDesarrolladoras.py
│   │   ├── managerConsolas.py
│   │   ├── managerGeneros.py
│   │   ├── managerJuegos.py
│   │   ├── managerEjemplares.py
│   │   ├── managerSocios.py
│   │   └── managerPrestamos.py    → un manager por recurso: consultas SQL y reglas de negocio
│   ├── routers/                   → un router por recurso
│   │   ├── routerDesarrolladoras.py
│   │   ├── routerConsolas.py
│   │   ├── routerGeneros.py
│   │   ├── routerJuegos.py
│   │   ├── routerEjemplares.py
│   │   ├── routerSocios.py
│   │   └── routerPrestamos.py
│   ├── database/
│   │   └── database_conn.py       → conexión a Supabase (get_db)
│   └── requirements.txt
├── biblioteca/                    → frontend
│   ├── index.html + juegos.js
│   ├── admin.html + admin.js
│   ├── socios.html + socios.js
│   └── style.css
└── docs/
    ├── DISEÑO.md                  → documento de diseño (DER, borrados, decisiones)
    └── graficos/                  → DER, arquitectura y préstamo (Excalidraw)
```

---

## Las tablas (DER)

![DER](docs/graficos/der.png)

| Tabla | Para qué está | Campos |
|---|---|---|
| `desarrolladoras` | Quién hizo el juego | `id`, `nombre`, `pais` |
| `consolas` | Las consolas clásicas | `id`, `nombre`, `fabricante`, `año_lanzamiento` |
| `generos` | Plataformas, Lucha, RPG… | `id`, `nombre` |
| `juegos` | El juego "en general" | `id`, `titulo`, `año_lanzamiento`, `clasificacion_edad`, `desarrolladora_id` |
| `juego_consola` | Qué juego salió para qué consola | `juego_id`, `consola_id` |
| `juego_genero` | De qué géneros es cada juego | `juego_id`, `genero_id` |
| `ejemplares` | Cada copia física (el cartucho que se presta) | `id`, `juego_id`, `consola_id`, `estado_conservacion`, `disponible` |
| `socios` | Las personas que retiran juegos | `id`, `nombre`, `apellido`, `email`, `telefono`, `activo` |
| `prestamos` | Quién se llevó qué copia y cuándo | `id`, `socio_id`, `ejemplar_id`, `fecha_prestamo`, `fecha_vencimiento`, `fecha_devolucion` |

**¿Por qué estas tablas?**

* Un juego sale para **muchas** consolas y una consola tiene **muchos** juegos. Eso es una relación "muchos a muchos", y en una base relacional se resuelve con una tabla del medio: `juego_consola`. Lo mismo pasa con los géneros (`juego_genero`).
* Un juego tiene **una** desarrolladora, entonces alcanza con guardar `desarrolladora_id` en el juego.
* No se presta "Super Mario" en general: se presta **un cartucho en particular**. Por eso existe `ejemplares`, con el estado de conservación de cada copia y si está disponible.
* Todos los `id` son **UUID** (un código único al azar, como `3f2a9c1e-…`) que genera la base. No se pueden adivinar cambiando un número en la URL y no muestran cuántos registros hay.
* El **préstamo** une a un socio con un ejemplar y guarda las fechas. El estado (vigente, vencido o devuelto) **no se guarda**: se calcula con las fechas. Así nunca queda desactualizado.
* La clasificación por edad y el estado de conservación tienen pocas opciones fijas. Por eso los controla Pydantic, sin tablas aparte.

Más detalle (qué pasa al borrar cada cosa y las decisiones que tomé) en [docs/DISEÑO.md](docs/DISEÑO.md).

---

## Instalación y ejecución

Se necesita **Python 3.10 o más nuevo** y un proyecto en **Supabase**.

**1. Clonar el repositorio**

```bash
git clone https://github.com/Enzis123/TP-FULLSTACKII-FINAL.git
cd TP-FULLSTACKII-FINAL
```

**2. Crear el entorno virtual e instalar las dependencias**

```bash
python -m venv env
env\Scripts\activate          # en Linux / Mac: source env/bin/activate
pip install -r backend/requirements.txt
```

**3. Conectar con Supabase**

1. En Supabase, ir a **Connect** → **Transaction pooler** y copiar la URI.
2. Crear el archivo `backend/.env` con esta línea (reemplazando `[YOUR-PASSWORD]` por la contraseña de la base):

```
NEW_URL_SUPABASE=postgresql://postgres.xxxx:[YOUR-PASSWORD]@aws-0-xx-xxxx-x.pooler.supabase.com:6543/postgres
```

El `.env` está en el `.gitignore`, así la contraseña nunca se sube a GitHub.

**4. Las tablas**

Las tablas ya están creadas: se crearon una por una desde el panel de Supabase, con el botón **Insert** (nueva tabla) del Table Editor.

**5. Levantar la API** (desde la carpeta `backend`)

```bash
fastapi dev main.py
```

La API queda en `http://127.0.0.1:8000` y la documentación en `http://127.0.0.1:8000/docs`.

**6. Abrir el frontend**

Con la API corriendo, abrir `biblioteca/index.html` con **Live Server** (`http://127.0.0.1:5500`) o con doble clic.

### Online

| Parte | Dónde está | Cómo está configurada |
|---|---|---|
| Frontend | **Netlify** → https://retrolace.netlify.app | Publica la carpeta `biblioteca`, sin comando de build. |
| API | **Render** → https://biblioteca-retro-api.onrender.com/docs | Carpeta `backend`, build `pip install -r requirements.txt`, inicio `fastapi run main.py --port $PORT` y la variable `NEW_URL_SUPABASE` cargada en Render (no en el código). |
| Base de datos | **Supabase** | La misma base que se usa en local. |

* Los tres `.js` definen la dirección de la API: si la página está en Netlify usan la API de Render, y si no, la local (`127.0.0.1:8000`).
* En `main.py`, la lista `origenes_permitidos` de CORS tiene la página de Netlify, Live Server (puerto 5500) y `"null"` (el HTML abierto con doble clic).
* Cada vez que se sube algo a `main` en GitHub, Netlify y Render se actualizan solos.

> La API online está en el plan gratis de Render: si nadie la usa un rato "se duerme" y la primera petición tarda unos 50 segundos. Como la base está en Supabase y no en el servidor, los datos no se pierden cuando Render se reinicia.

---

## Endpoints

Cada recurso tiene **listar**, **buscar por id**, **crear**, **editar** y **borrar**. Además hay consultas que juntan varias tablas.

| Recurso | Rutas | Filtros del listado |
|---|---|---|
| Desarrolladoras | `GET POST /desarrolladoras` · `GET PUT DELETE /desarrolladoras/{id}` · `GET /desarrolladoras/{id}/juegos` | `nombre` |
| Consolas | `GET POST /consolas` · `GET PUT DELETE /consolas/{id}` · `GET /consolas/{id}/juegos` | `nombre` |
| Géneros | `GET POST /generos` · `GET PUT DELETE /generos/{id}` · `GET /generos/{id}/juegos` | `nombre` |
| Juegos | `GET POST /juegos` · `GET PUT DELETE /juegos/{id}` · `GET /juegos/{id}/ficha` · `/consolas` · `/generos` · `/ejemplares` | `titulo`, `genero_id`, `consola_id`, `desarrolladora_id`, `año_desde`, `año_hasta`, `clasificacion_edad` |
| Ejemplares | `GET POST /ejemplares` · `GET PUT DELETE /ejemplares/{id}` | `juego_id`, `consola_id`, `estado_conservacion`, `disponible` |
| Socios | `GET POST /socios` · `GET PUT DELETE /socios/{id}` · `GET /socios/{id}/prestamos` | `nombre`, `activo` |
| Préstamos | `GET POST /prestamos` · `GET /prestamos/vencidos` · `GET PUT DELETE /prestamos/{id}` · `POST /prestamos/{id}/devolucion` | `socio_id`, `ejemplar_id`, `estado` |

### Ejemplos

`POST /prestamos`

```json
{"socio_id": "8b1c2d3e-4f50-4a6b-9c7d-0e1f2a3b4c5d", "ejemplar_id": "1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d", "fecha_prestamo": "2026-11-27", "fecha_vencimiento": "2026-12-11"}
```

`GET /juegos/{id}/ficha` → `200`

```json
{
  "id": "c0a8012e-7d3f-4b9a-9e21-5f6a7b8c9d0e", "titulo": "Street Fighter II", "año_lanzamiento": 1991, "clasificacion_edad": "T",
  "desarrolladora": {"nombre": "Capcom", "pais": "Japón"},
  "consolas": [{"nombre": "Sega Genesis", "fabricante": "Sega", "año_lanzamiento": 1988},
               {"nombre": "SNES", "fabricante": "Nintendo", "año_lanzamiento": 1990}],
  "generos": ["Lucha"],
  "ejemplares_totales": 2,
  "ejemplares_disponibles": 2
}
```

### Errores

| Código | Cuándo | Ejemplo |
|---|---|---|
| `404` | El id no existe | `{"detail": "No existe el juego c0a8012e-…"}` |
| `409` | Se rompe una regla del negocio | `{"detail": "El socio ya tiene 3 préstamos vigentes"}` |
| `422` | Datos mal cargados | `{"detail": "El juego (1980) no puede ser anterior a su consola más antigua: NES (1983)"}` |

---

## Reglas de negocio

Están en los managers (`managers/managerX.py`), sobre todo en `managerPrestamos.py`:

1. Un ejemplar no disponible no puede prestarse.
2. Solo un socio activo puede retirar préstamos.
3. Un socio no puede tener más de 3 préstamos vigentes a la vez.
4. Al prestar, el ejemplar pasa a no disponible; al devolver, vuelve a estar disponible. Las dos cosas se guardan juntas con un solo `commit()`.
5. No se puede devolver un préstamo ya devuelto.
6. Un socio con préstamos vencidos no puede retirar nuevos ejemplares.
7. No se puede borrar una desarrolladora, consola o género que tenga juegos, ni un juego con ejemplares prestados.
8. El año de un juego no puede ser anterior al de la consola más antigua en la que figura.

---

## Cómo se conectan las partes

![Arquitectura](docs/graficos/arquitectura.png)

```
Router (endpoint)  →  get_manager()  →  get_db()
recibe el pedido      arma el manager   abre la conexión a Supabase
y devuelve la          con la conexión   y la cierra al terminar
respuesta
```

* **Router:** recibe el pedido, se lo pasa al manager y devuelve lo que este responde. No tiene SQL.
* **Interfaz** (`interfaces.py`): dice qué métodos tiene que tener cada manager. El router usa la interfaz (por ejemplo `InterfacesJuegos`), no la clase concreta.
* **Manager** (`managers/managerX.py`, uno por recurso): tiene el SQL y las reglas. Recibe la conexión cuando se crea: eso es la **inyección de dependencias**.
* **Modelos** (`models/`): igual que `modelServicios` en el TP anterior. `modelJuegos` es lo que llega al crear, `modelJuegosActualizar` lo que llega al editar y `modelJuegosLeer` lo que devuelve la API.
* **Errores** (`errores.py`): el manager lanza `NoEncontrado`, `Conflicto` o `DatoInvalido`, y `main.py` los convierte en 404, 409 o 422.

---

### Ejemplo: registrar un préstamo

![Registrar préstamo](docs/graficos/solicitud-prestamo.png)

Los gráficos están hechos con Excalidraw: los `.excalidraw` de `docs/graficos/` se pueden abrir en excalidraw.com para editarlos.

---

## Cambios respecto del TP anterior y por qué

El proyecto mantiene la forma de trabajar de [GreenScapes](https://github.com/Enzis123/full-stackiiiiiiiiii): las mismas carpetas (`models`, `managers`, `database`), models al estilo de `modelServicios`, un `main.py` corto y un frontend en HTML/CSS/JS con `fetch`. Lo que se agregó o cambió es esto:

| Qué cambió | Antes (GreenScapes) | Ahora | Por qué |
|---|---|---|---|
| Base de datos | SQLite (`db.db`) | PostgreSQL en Supabase | Lo pide la consigna. Además la base queda en la nube y todos ven los mismos datos. |
| Cantidad de tablas | 1 (`servicios`) | 9 | El dominio tiene 7 cosas distintas (juegos, consolas, socios…) y la consigna pide tablas intermedias para los "muchos a muchos". |
| Tipo de `id` | Número (1, 2, 3…) | UUID | Un UUID no se puede adivinar cambiando un número en la URL y no muestra cuántos registros hay. |
| Nombres con ñ | — | `año_lanzamiento`, `año_desde` | Para escribir bien en castellano. PostgreSQL y Python aceptan la ñ. |
| `routers/` | Las rutas estaban en `main.py` | Un router por recurso | Lo pide la consigna: cada recurso con su router, registrado en `main.py`. |
| `interfaces/interfaces.py` | No existía | Una clase abstracta por manager | Lo pide la consigna: cada manager cumple un contrato y los endpoints dependen de la interfaz. |
| Managers | Funciones sueltas en un `manager.py` | Una clase por recurso, cada una en su archivo (`managerJuegos.py`…) | Lo pide la consigna (programación orientada a objetos). Cada clase recibe la conexión al crearse. |
| `get_manager()` en cada router | Las rutas usaban `Depends(get_db)` | `Depends(get_manager)`, que a su vez usa `get_db` | Lo pide la consigna: el endpoint recibe su manager y el manager su conexión; ningún endpoint los crea. |
| Models | `modelServicios` | `modelX`, `modelXActualizar` y `modelXLeer` | La consigna pide modelos separados para crear, editar y leer. Son simples, sin `Field`, igual que `modelServicios`. |
| Valores permitidos | — | `Literal[...]` en el model | Para que la clasificación (`E`, `T`…) o el estado (`bueno`, `malo`…) solo acepten esas opciones, sin hacer tablas aparte. |
| `errores.py` | No existía | `NoEncontrado`, `Conflicto`, `DatoInvalido` | La consigna pide errores propios con su código HTTP. Antes, si el id no existía, la API respondía 200 con un mensaje. |
| Códigos de respuesta | Siempre 200 | 201, 404, 409 y 422 | Cada respuesta dice qué pasó: creado, no existe, choca con una regla o dato inválido. |
| Rutas | `/ver_servicios`, `/agregar_servicios`… | `/juegos` con GET, POST, PUT, DELETE | La consigna pide rutas dinámicas (`/juegos/{id}`) y filtros (`?titulo=mario`); el método HTTP dice la acción. |
| `LEFT JOIN` | Una sola tabla, sin uniones | Las consultas juntan tablas con `LEFT JOIN` | La consigna pide respuestas que combinan varias tablas (por ejemplo, la ficha del juego). |
| `db.commit()` | Igual | Igual, al final de cada método que guarda | La conexión no guarda sola. Si algo falla antes del commit no se guarda nada, así el préstamo y el cambio del ejemplar quedan siempre juntos. |
| SQL | `SELECT`, `INSERT`, `UPDATE`, `DELETE` | Lo mismo más `LEFT JOIN` | Se usa el SQL básico que ya conocía. Lo demás (buscar por parte del nombre, contar, elegir la consola más antigua, el id nuevo con `uuid.uuid4()`) se resuelve en Python. |
| Estado del préstamo | — | Se calcula con las fechas | Si se guardara habría que actualizarlo todos los días para pasar a "vencido". |
| Fechas del préstamo | — | Fecha concreta (año-mes-día), editable | El cajero pone el día exacto en que vence, en vez de una cantidad de días, y la puede corregir mientras no se devuelva. |
| Cómo se levanta | `uvicorn main:app --reload` | `fastapi dev main.py` | Es el comando oficial de FastAPI (viene con `fastapi[standard]`) y no hay que escribir `uvicorn`. |
| Páginas | Catálogo + panel admin | Catálogo + Mostrador + Socios | La biblioteca es un local físico: el cajero presta y recibe los cartuchos en mano. El socio solo consulta el catálogo desde su casa. |
| Préstamos en pantalla | — | Agrupados por socio | Cada socio aparece una vez con sus juegos abajo, en vez de repetir su nombre en cada fila. |
| Confirmar borrar/devolver | `confirm()` | Doble clic en el mismo botón ("¿Seguro?") | Algunos navegadores bloquean la ventanita de `confirm()` y el botón dejaba de funcionar. |
| Estilo | Verde, tema parques | Retro: negro, rojo y naranja | Va con el tema de juegos viejos (fuentes pixeladas y líneas de televisor). |
| Comentarios en el código | Algunos | Ninguno | El código queda limpio; la explicación está en este README y en `docs/DISEÑO.md`. |
| Creación de tablas | `init_db()` en el código | Desde el panel de Supabase, una por una | Las tablas se crearon una sola vez con el botón **Insert** de Supabase, así que el código no tiene que crearlas. |
| Datos online | Se perdían cuando Render reiniciaba (SQLite estaba en el servidor) | No se pierden | La base está en Supabase, fuera de Render. En Render solo se carga la variable `NEW_URL_SUPABASE`. |

---

## Tecnologías usadas

| Tecnología | Para qué la usé |
|---|---|
| **Python** | Lenguaje del backend |
| **FastAPI** | API, routers e inyección de dependencias |
| **FastAPI CLI** (`fastapi dev`) | Levantar la API en modo desarrollo |
| **Pydantic** | Validar los datos que entran y salen |
| **PostgreSQL (Supabase)** | Base de datos en la nube |
| **psycopg** | Conectar Python con PostgreSQL |
| **python-dotenv** | Leer la conexión desde el `.env` |
| **HTML, CSS y JavaScript** | Frontend (`fetch` para hablar con la API) |
| **Git y GitHub** | Control de versiones |
| **Netlify** | Publicar el frontend |
| **Render** | Publicar la API |
| **Excalidraw** | Diagramas (DER, arquitectura y préstamo) |
