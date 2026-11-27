# Documento de diseño — Biblioteca Retro

## 1. Diagrama entidad-relación

```mermaid
erDiagram
    DESARROLLADORAS ||--o{ JUEGOS : publica
    JUEGOS ||--|{ JUEGO_CONSOLA : "sale para"
    CONSOLAS ||--o{ JUEGO_CONSOLA : tiene
    JUEGOS ||--|{ JUEGO_GENERO : "es de"
    GENEROS ||--o{ JUEGO_GENERO : agrupa
    JUEGOS ||--o{ EJEMPLARES : "tiene copias"
    CONSOLAS ||--o{ EJEMPLARES : "copia para"
    SOCIOS ||--o{ PRESTAMOS : retira
    EJEMPLARES ||--o{ PRESTAMOS : "se presta en"

    DESARROLLADORAS {
        uuid id PK
        text nombre UK
        text pais
    }
    CONSOLAS {
        uuid id PK
        text nombre UK
        text fabricante
        int año_lanzamiento
    }
    GENEROS {
        uuid id PK
        text nombre UK
    }
    JUEGOS {
        uuid id PK
        text titulo
        int año_lanzamiento
        text clasificacion_edad
        uuid desarrolladora_id FK
    }
    JUEGO_CONSOLA {
        uuid juego_id PK,FK
        uuid consola_id PK,FK
    }
    JUEGO_GENERO {
        uuid juego_id PK,FK
        uuid genero_id PK,FK
    }
    EJEMPLARES {
        uuid id PK
        uuid juego_id FK
        uuid consola_id FK
        text estado_conservacion
        bool disponible
    }
    SOCIOS {
        uuid id PK
        text nombre
        text apellido
        text email UK
        text telefono
        bool activo
    }
    PRESTAMOS {
        uuid id PK
        uuid socio_id FK
        uuid ejemplar_id FK
        date fecha_prestamo
        date fecha_vencimiento
        date fecha_devolucion
    }
```

**Justificación.** Son 9 tablas: las 7 cosas que nombra el enunciado más 2 tablas intermedias.

* **Todos los `id` son UUID** (por ejemplo `3f2a9c1e-…`): un código único al azar que genera la base con `gen_random_uuid()`. A diferencia de un número que sube de a uno (1, 2, 3…), no deja adivinar cuántos registros hay ni probar ids cambiando un número en la URL, y se puede generar sin preguntarle a la base cuál fue el último.

* **Juego ↔ consola** y **juego ↔ género** son relaciones muchos a muchos. Por eso existen `juego_consola` y `juego_genero`. Su clave primaria es el par de ids, así la misma relación no se puede cargar dos veces.
* **Desarrolladora → juego** es uno a muchos, y la FK está en `juegos`.
* **Ejemplar** es la copia física. Guarda de qué juego y de qué consola es. El manager controla que el juego realmente haya salido para esa consola (mira `juego_consola`).
* **Préstamo** une socio y ejemplar, y guarda las tres fechas. El estado (vigente / vencido / devuelto) **se calcula** con las fechas, porque si se guardara habría que actualizarlo todos los días.
* `ejemplares.disponible` sí se guarda porque lo pide la regla 4. Se actualiza junto con el préstamo o la devolución, con un solo `commit()`.
* La clasificación por edad (`E`, `E10+`, `T`, `M`) y el estado de conservación (`excelente`, `bueno`, `regular`, `malo`) tienen pocas opciones fijas. Los valida Pydantic con `Literal`, sin tablas aparte.

## 2. Qué pasa al borrar (políticas de cada FK)

| FK | Política | Por qué |
|---|---|---|
| `juegos.desarrolladora_id` | RESTRICT | Regla 7: no se borra una desarrolladora con juegos. |
| `juego_consola.juego_id` | CASCADE | Si se borra el juego, sus relaciones ya no sirven. |
| `juego_consola.consola_id` | RESTRICT | Regla 7: no se borra una consola con juegos. |
| `juego_genero.juego_id` | CASCADE | Igual que en `juego_consola`. |
| `juego_genero.genero_id` | RESTRICT | Regla 7: no se borra un género con juegos. |
| `ejemplares.juego_id` | CASCADE | Al borrar un juego (que nunca se prestó) se borran sus copias. |
| `ejemplares.consola_id` | RESTRICT | No se borra una consola que tiene copias. |
| `prestamos.socio_id` | RESTRICT | No se pierde el historial: un socio con préstamos se pone **inactivo**, no se borra. |
| `prestamos.ejemplar_id` | RESTRICT | Mismo motivo: no se borra una copia que ya se prestó. |

Los managers controlan las reglas **antes** de borrar y responden 409 con un mensaje claro. Las FKs de la base son una segunda barrera.

## 3. Interfaces, managers, dependencias y endpoints

```
routers/routerJuegos.py         interfaces/interfaces.py       managers/manager.py
  @router.get("/juegos")   →     class IJuegos(ABC)       ←     class ManagerJuegos(IJuegos)
  manager: IJuegos =             (lista de métodos               (SQL + reglas)
    Depends(get_manager)          obligatorios)                        ↑
                                                                 get_db() en
  def get_manager(db=Depends(get_db)) -> IJuegos:                database/database_conn.py
      return ManagerJuegos(db)
```

* **`interfaces.py`** tiene una clase abstracta por manager (`IDesarrolladoras`, `IConsolas`, `IGeneros`, `IJuegos`, `IEjemplares`, `ISocios`, `IPrestamos`) con los métodos obligatorios: `listar`, `buscar`, `crear`, `editar`, `borrar` y los propios de cada una (`ficha`, `devolver`, `vencidos`, `historial`…).
* **`manager.py`** tiene una clase por entidad que hereda de su interfaz. Recibe la conexión en el constructor (`__init__(self, db)`) y tiene todo el SQL y las 8 reglas. Las consultas que juntan tablas usan `LEFT JOIN`. Cada método que guarda algo termina con `self.db.commit()`, igual que en GreenScapes: si algo falla antes, no se guarda nada (por ejemplo, nunca queda un préstamo registrado con el cartucho todavía "disponible").
* **Cada router** tiene su función `get_manager`. FastAPI primero ejecuta `get_db()` (abre la conexión), después `get_manager()` (crea el manager con esa conexión) y recién ahí llama al endpoint. El endpoint declara el tipo como **la interfaz** y no abre conexiones ni crea managers por su cuenta.
* **Modelos**: para cada recurso hay un `modelX` (crear), un `modelXActualizar` (todo opcional) y un `modelXLeer`. Son simples, como `modelServicios`: solo el nombre y el tipo de cada campo. Pydantic controla los tipos (texto, número, UUID, fecha) y los valores permitidos con `Literal`; lo que depende de la base (que exista la consola, que el juego tenga al menos una consola, las fechas) lo controla el manager. La ficha del juego (`modelJuegosFicha`) anida la desarrolladora y las consolas, y los vencidos (`modelPrestamosVencido`) anidan al socio, sin mostrar sus ids.
* **`errores.py`**: `NoEncontrado` (404), `Conflicto` (409) y `DatoInvalido` (422). `main.py` los convierte en respuesta HTTP.

## 4. Endpoints y filtros

| Recurso | Rutas | Filtros |
|---|---|---|
| Desarrolladoras | `GET POST /desarrolladoras` · `GET PUT DELETE /desarrolladoras/{id}` · `GET /desarrolladoras/{id}/juegos` | `nombre` |
| Consolas | `GET POST /consolas` · `GET PUT DELETE /consolas/{id}` · `GET /consolas/{id}/juegos` | `nombre` |
| Géneros | `GET POST /generos` · `GET PUT DELETE /generos/{id}` · `GET /generos/{id}/juegos` | `nombre` |
| Juegos | `GET POST /juegos` · `GET PUT DELETE /juegos/{id}` · `GET /juegos/{id}/ficha` · `/consolas` · `/generos` · `/ejemplares` | `titulo`, `genero_id`, `consola_id`, `desarrolladora_id`, `año_desde`, `año_hasta`, `clasificacion_edad` |
| Ejemplares | `GET POST /ejemplares` · `GET PUT DELETE /ejemplares/{id}` | `juego_id`, `consola_id`, `estado_conservacion`, `disponible` |
| Socios | `GET POST /socios` · `GET PUT DELETE /socios/{id}` · `GET /socios/{id}/prestamos` | `nombre`, `activo` |
| Préstamos | `GET POST /prestamos` · `GET /prestamos/vencidos` · `GET PUT DELETE /prestamos/{id}` · `POST /prestamos/{id}/devolucion` | `socio_id`, `ejemplar_id`, `estado` |

## 5. Decisiones ante cosas que el enunciado no aclara

1. **"Préstamo vigente" en la regla 3.** Para el máximo de 3 cuenta todo lo que el socio no devolvió (esté en plazo o vencido). En el filtro `estado`, `vigente` es "sin devolver y en plazo", para que no se mezcle con `vencido`.
2. **Editar un préstamo** es cambiar cualquiera de sus dos fechas (`fecha_prestamo` y/o `fecha_vencimiento`), solo si no fue devuelto: un préstamo devuelto ya es historial. La devolución tiene su propia ruta (`POST /prestamos/{id}/devolucion`). **Borrar un préstamo** es anularlo si se cargó por error, y si el ejemplar estaba prestado vuelve a quedar disponible.
3. **Regla 8 desde la consola:** si se cambia el año de una consola, también se controla que ningún juego quede antes que su consola más antigua.
4. **Historial:** no se borran socios, juegos ni ejemplares que ya tuvieron préstamos, para no perder el historial. Un socio se pone **inactivo**.
5. **Disponibilidad:** no se cambia a mano. Solo la cambian los préstamos y las devoluciones.
6. **Copias:** solo se puede cargar un ejemplar para una consola en la que el juego salió (si no, 422). No se le puede quitar una consola a un juego si hay copias para esa consola (409).
7. **Editar (`PUT`):** solo se cambian los campos que se mandan. Lo que no se manda queda como estaba (`COALESCE` en el SQL).
8. **La fecha de hoy** la pone la API y no la base, porque Supabase usa hora UTC y en Argentina, cerca de la medianoche, eso cambiaría el día.
9. **Fechas del préstamo:** se cargan como fechas concretas (año-mes-día), no como "cantidad de días". Si no se manda `fecha_prestamo`, se usa la de hoy. El vencimiento no puede ser anterior a la fecha del préstamo (422). En la página, por comodidad, el vencimiento viene propuesto a dos semanas, pero el cajero lo cambia.
10. **Validaciones:** los models no usan `Field` (para que queden simples como en el TP anterior). Por eso los controles que antes hacía `Field` y siguen siendo necesarios —que el juego tenga al menos una consola y un género, y que el vencimiento no sea antes del préstamo— están en el manager y responden 422.

## 6. SQL de las tablas

Las tablas se crearon una sola vez en Supabase con un script temporal (ya borrado). Para volver a crearlas, se pega esto en el **SQL Editor** de Supabase:

```sql
CREATE TABLE IF NOT EXISTS desarrolladoras (
    id     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nombre TEXT NOT NULL UNIQUE,
    pais   TEXT
);
CREATE TABLE IF NOT EXISTS consolas (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nombre           TEXT NOT NULL UNIQUE,
    fabricante       TEXT NOT NULL,
    año_lanzamiento  INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS generos (
    id     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nombre TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS juegos (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    titulo             TEXT NOT NULL,
    año_lanzamiento    INTEGER NOT NULL,
    clasificacion_edad TEXT NOT NULL,
    desarrolladora_id  UUID NOT NULL REFERENCES desarrolladoras (id) ON DELETE RESTRICT
);
CREATE TABLE IF NOT EXISTS juego_consola (
    juego_id   UUID NOT NULL REFERENCES juegos (id)   ON DELETE CASCADE,
    consola_id UUID NOT NULL REFERENCES consolas (id) ON DELETE RESTRICT,
    PRIMARY KEY (juego_id, consola_id)
);
CREATE TABLE IF NOT EXISTS juego_genero (
    juego_id  UUID NOT NULL REFERENCES juegos (id)  ON DELETE CASCADE,
    genero_id UUID NOT NULL REFERENCES generos (id) ON DELETE RESTRICT,
    PRIMARY KEY (juego_id, genero_id)
);
CREATE TABLE IF NOT EXISTS ejemplares (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    juego_id            UUID NOT NULL REFERENCES juegos (id)   ON DELETE CASCADE,
    consola_id          UUID NOT NULL REFERENCES consolas (id) ON DELETE RESTRICT,
    estado_conservacion TEXT NOT NULL,
    disponible          BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE TABLE IF NOT EXISTS socios (
    id       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nombre   TEXT NOT NULL,
    apellido TEXT NOT NULL,
    email    TEXT NOT NULL UNIQUE,
    telefono TEXT,
    activo   BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE TABLE IF NOT EXISTS prestamos (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    socio_id          UUID NOT NULL REFERENCES socios (id)     ON DELETE RESTRICT,
    ejemplar_id       UUID NOT NULL REFERENCES ejemplares (id) ON DELETE RESTRICT,
    fecha_prestamo    DATE NOT NULL,
    fecha_vencimiento DATE NOT NULL,
    fecha_devolucion  DATE
);
```
