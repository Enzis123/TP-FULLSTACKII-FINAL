let API = "http://127.0.0.1:8000";
if (location.hostname.endsWith("netlify.app")) {
    API = "https://biblioteca-retro-api.onrender.com";
}
let socios = [];


function cargar() {
    fetch(API + "/socios")
        .then(res => res.json())
        .then(datos => {
            socios = datos;
            let filas = "";
            socios.forEach(s => {
                filas += `
                    <tr class="${s.activo ? "" : "inactivo"}">
                        <td>${s.apellido}, ${s.nombre}</td>
                        <td>${s.email}</td>
                        <td>${s.telefono || "—"}</td>
                        <td>${s.activo ? "Activo" : "Inactivo"}</td>
                        <td>
                            <button class="btn chico" onclick="editar('${s.id}')">Editar</button>
                            <button class="btn chico rojo" onclick="borrar(this, '${s.id}')">Borrar</button>
                        </td>
                    </tr>
                `;
            });
            document.getElementById("tabla").innerHTML = filas;
        })
        .catch(() => mostrar("No se pudo conectar con la API."));
}


function guardar(event) {
    event.preventDefault();

    const id = document.getElementById("id").value;
    const datos = {
        nombre: document.getElementById("nombre").value,
        apellido: document.getElementById("apellido").value,
        email: document.getElementById("email").value,
        telefono: document.getElementById("telefono").value || null,
        activo: document.getElementById("activo").checked
    };

    let url = API + "/socios";
    let metodo = "POST";
    if (id) {
        url = API + "/socios/" + id;
        metodo = "PUT";
    }

    fetch(url, {
        method: metodo,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(datos)
    })
        .then(res => res.json())
        .then(respuesta => {
            if (respuesta.detail) {
                mostrar(error(respuesta));
                return;
            }
            mostrar(id ? "Socio editado" : "Socio agregado");
            limpiar();
            cargar();
        })
        .catch(() => mostrar("No se pudo conectar con la API."));
}


function editar(id) {
    const s = socios.find(s => s.id === id);
    document.getElementById("id").value = s.id;
    document.getElementById("nombre").value = s.nombre;
    document.getElementById("apellido").value = s.apellido;
    document.getElementById("email").value = s.email;
    document.getElementById("telefono").value = s.telefono || "";
    document.getElementById("activo").checked = s.activo;
    document.getElementById("titulo_form").textContent = "Editar socio";
    window.scrollTo({ top: 0, behavior: "smooth" });
}

function borrar(boton, id) {
    if (boton.textContent !== "¿Seguro?") {
        boton.textContent = "¿Seguro?";
        return;
    }

    fetch(API + "/socios/" + id, { method: "DELETE" })
        .then(res => res.json())
        .then(respuesta => {
            mostrar(respuesta.detail ? error(respuesta) : respuesta.mensaje);
            cargar();
        })
        .catch(() => mostrar("No se pudo conectar con la API."));
}

function limpiar() {
    document.getElementById("formulario").reset();
    document.getElementById("id").value = "";
    document.getElementById("titulo_form").textContent = "Agregar socio";
}

function error(respuesta) {
    if (typeof respuesta.detail === "string") return respuesta.detail;
    return "Revisá los datos: hay campos vacíos o inválidos.";
}

function mostrar(texto) {
    document.getElementById("mensaje").textContent = texto;
}

cargar();
