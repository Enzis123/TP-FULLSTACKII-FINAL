let API = "http://127.0.0.1:8000";
if (location.hostname.endsWith("netlify.app")) {
    API = "https://biblioteca-retro-api.onrender.com";
}


fetch(API + "/consolas")
    .then(res => res.json())
    .then(consolas => {
        consolas.forEach(c => {
            document.getElementById("consola").innerHTML += `<option value="${c.id}">${c.nombre}</option>`;
        });
    });

fetch(API + "/generos")
    .then(res => res.json())
    .then(generos => {
        generos.forEach(g => {
            document.getElementById("genero").innerHTML += `<option value="${g.id}">${g.nombre}</option>`;
        });
    });


function cargar() {
    const titulo = document.getElementById("titulo").value;
    const consola = document.getElementById("consola").value;
    const genero = document.getElementById("genero").value;

    let url = API + "/juegos?";
    if (titulo) url += "titulo=" + encodeURIComponent(titulo) + "&";
    if (consola) url += "consola_id=" + consola + "&";
    if (genero) url += "genero_id=" + genero;

    fetch(url)
        .then(res => res.json())
        .then(juegos => {
            let html = "";
            juegos.forEach(j => {
                html += `
                    <div class="card">
                        <h3>${j.titulo}</h3>
                        <p class="datos">${j.año_lanzamiento} · ${j.desarrolladora} · ${j.clasificacion_edad}</p>
                        <div class="chips">${j.consolas.map(c => `<span class="chip consola">${c}</span>`).join("")}</div>
                        <div class="chips">${j.generos.map(g => `<span class="chip">${g}</span>`).join("")}</div>
                        <span class="badge ${j.ejemplares_disponibles > 0 ? "" : "no"}">
                            ${j.ejemplares_disponibles} ${j.ejemplares_disponibles === 1 ? "disponible" : "disponibles"}
                        </span>
                    </div>
                `;
            });
            if (juegos.length === 0) html = `<p class="vacio">No hay juegos con esa búsqueda.</p>`;
            document.getElementById("lista_juegos").innerHTML = html;
        })
        .catch(() => alert("No se pudo conectar con la API. ¿Está corriendo la API (fastapi dev main.py)?"));
}

cargar();
