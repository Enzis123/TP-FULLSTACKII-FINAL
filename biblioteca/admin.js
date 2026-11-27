let API = "http://127.0.0.1:8000";
if (location.hostname.endsWith("netlify.app")) {
    API = "https://biblioteca-retro-api.onrender.com";
}
let prestamos = [];


function cargar() {
    fetch(API + "/socios?activo=true")
        .then(res => res.json())
        .then(socios => {
            let opciones = `<option value="">Elegí un socio</option>`;
            socios.forEach(s => {
                opciones += `<option value="${s.id}">${s.apellido}, ${s.nombre}</option>`;
            });
            document.getElementById("socio").innerHTML = opciones;
        })
        .catch(() => mostrar("No se pudo conectar con la API."));

    fetch(API + "/ejemplares?disponible=true")
        .then(res => res.json())
        .then(ejemplares => {
            let opciones = `<option value="">Elegí un ejemplar</option>`;
            ejemplares.forEach(e => {
                opciones += `<option value="${e.id}">${e.juego} — ${e.consola} (${e.estado_conservacion})</option>`;
            });
            document.getElementById("ejemplar").innerHTML = opciones;
        });

    fetch(API + "/prestamos/vencidos")
        .then(res => res.json())
        .then(vencidos => {
            let filas = "";
            const porSocio = agrupar(vencidos, p => p.socio.email);
            for (const email in porSocio) {
                const socio = porSocio[email][0].socio;
                filas += `<tr class="fila_socio"><td colspan="3">${socio.apellido}, ${socio.nombre} · ${email}</td></tr>`;
                porSocio[email].forEach(p => {
                    filas += `
                        <tr>
                            <td>${p.juego} (${p.consola})</td>
                            <td>${p.fecha_vencimiento}</td>
                            <td><span class="badge vencido">${p.dias_de_atraso} días</span></td>
                        </tr>
                    `;
                });
            }
            if (filas === "") filas = `<tr><td colspan="3">No hay préstamos vencidos.</td></tr>`;
            document.getElementById("tabla_vencidos").innerHTML = filas;
        });

    fetch(API + "/prestamos")
        .then(res => res.json())
        .then(datos => {
            prestamos = datos.filter(p => p.estado !== "devuelto");
            let filas = "";
            const porSocio = agrupar(prestamos, p => p.socio_id);
            for (const socio_id in porSocio) {
                const suyos = porSocio[socio_id];
                filas += `<tr class="fila_socio"><td colspan="5">${suyos[0].socio} · ${suyos.length} de 3</td></tr>`;
                suyos.forEach(p => {
                    filas += `
                        <tr>
                            <td>${p.juego} (${p.consola})</td>
                            <td>${p.fecha_prestamo}</td>
                            <td>${p.fecha_vencimiento}</td>
                            <td><span class="badge ${p.estado}">${p.estado}</span></td>
                            <td>
                                <button class="btn chico gris" onclick="editar('${p.id}')">Editar</button>
                                <button class="btn chico" onclick="devolver(this, '${p.id}')">Devolver</button>
                            </td>
                        </tr>
                    `;
                });
            }
            if (filas === "") filas = `<tr><td colspan="5">No hay juegos prestados.</td></tr>`;
            document.getElementById("tabla_prestamos").innerHTML = filas;
        });
}


function guardar(event) {
    event.preventDefault();

    const id = document.getElementById("id").value;
    let url = API + "/prestamos";
    let metodo = "POST";
    let datos = {
        socio_id: document.getElementById("socio").value,
        ejemplar_id: document.getElementById("ejemplar").value,
        fecha_prestamo: document.getElementById("fecha_prestamo").value,
        fecha_vencimiento: document.getElementById("fecha_vencimiento").value
    };

    if (id) {
        url = API + "/prestamos/" + id;
        metodo = "PUT";
        datos = {
            fecha_prestamo: datos.fecha_prestamo,
            fecha_vencimiento: datos.fecha_vencimiento
        };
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
            mostrar(id ? "Fechas actualizadas" : "Préstamo registrado. Vence el " + respuesta.fecha_vencimiento);
            limpiar();
            cargar();
        })
        .catch(() => mostrar("No se pudo conectar con la API."));
}


function editar(id) {
    const p = prestamos.find(p => p.id === id);
    document.getElementById("id").value = p.id;
    document.getElementById("fecha_prestamo").value = p.fecha_prestamo;
    document.getElementById("fecha_vencimiento").value = p.fecha_vencimiento;
    document.getElementById("titulo_form").textContent = "Editar: " + p.socio + " — " + p.juego;
    elegirSocioYEjemplar(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
}


function devolver(boton, id) {
    if (boton.textContent !== "¿Seguro?") {
        boton.textContent = "¿Seguro?";
        return;
    }

    fetch(API + "/prestamos/" + id + "/devolucion", { method: "POST" })
        .then(res => res.json())
        .then(respuesta => {
            if (respuesta.detail) {
                mostrar(error(respuesta));
                return;
            }
            mostrar("Devolución registrada");
            cargar();
        })
        .catch(() => mostrar("No se pudo conectar con la API."));
}


function limpiar() {
    document.getElementById("formulario").reset();
    document.getElementById("id").value = "";
    document.getElementById("titulo_form").textContent = "Nuevo préstamo";
    elegirSocioYEjemplar(true);
    const hoy = new Date();
    const vence = new Date();
    vence.setDate(hoy.getDate() + 14);
    document.getElementById("fecha_prestamo").value = fechaTexto(hoy);
    document.getElementById("fecha_vencimiento").value = fechaTexto(vence);
}


function elegirSocioYEjemplar(mostrarlos) {
    ["socio", "ejemplar"].forEach(campo => {
        const select = document.getElementById(campo);
        select.hidden = !mostrarlos;
        select.disabled = !mostrarlos;
    });
}


function agrupar(lista, clave) {
    const grupos = {};
    lista.forEach(item => {
        const k = clave(item);
        if (!grupos[k]) grupos[k] = [];
        grupos[k].push(item);
    });
    return grupos;
}


function fechaTexto(fecha) {
    const mes = String(fecha.getMonth() + 1).padStart(2, "0");
    const dia = String(fecha.getDate()).padStart(2, "0");
    return fecha.getFullYear() + "-" + mes + "-" + dia;
}


function error(respuesta) {
    if (typeof respuesta.detail === "string") return respuesta.detail;
    return "Revisá los datos: hay campos vacíos o inválidos.";
}

function mostrar(texto) {
    document.getElementById("mensaje").textContent = texto;
}

limpiar();
cargar();
