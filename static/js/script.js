// Inicio de sesión: alterna la visibilidad de la contraseña sin salir del campo.
document.addEventListener("DOMContentLoaded", function () {
    const password = document.getElementById("password");
    const toggle = document.getElementById("password-toggle");
    if (!password || !toggle) {
        return;
    }
    toggle.addEventListener("click", function () {
        const mostrar = password.type === "password";
        password.type = mostrar ? "text" : "password";
        toggle.classList.toggle("is-visible", mostrar);
        toggle.setAttribute("aria-label", mostrar ? "Ocultar contraseña" : "Mostrar contraseña");
        toggle.setAttribute("aria-pressed", String(mostrar));
    });
});

// Gestor de Voleibol - JavaScript vanilla

// Vista previa de la tarjeta en Agregar jugador
document.addEventListener("DOMContentLoaded", function () {
    const formulario = document.getElementById("form-jugador");
    if (!formulario) {
        return;
    }

    const enlaces = [
        ["matricula", "previa-matricula", "———"],
        ["rama", "previa-rama", "—"],
        ["numero_playera", "previa-numero", "00"],
    ];

    function actualizarPrevia() {
        enlaces.forEach(function (enlace) {
            const campo = document.getElementById(enlace[0]);
            const destino = document.getElementById(enlace[1]);
            let valor = campo.value.trim();
            if (campo.tagName === "SELECT" && valor !== "") {
                valor = campo.options[campo.selectedIndex].text;
            }
            destino.textContent = valor !== "" ? valor : enlace[2];
        });

        // El nombre de la tarjeta junta nombre y apellidos
        // (en Editar jugador solo existe el campo "nombre" con el nombre completo)
        const nombreCompleto = ["nombre", "primer_apellido", "segundo_apellido"]
            .map(function (id) {
                const campo = document.getElementById(id);
                return campo ? campo.value.trim() : "";
            })
            .join(" ").replace(/\s+/g, " ").trim();
        document.getElementById("previa-nombre").textContent = nombreCompleto !== "" ? nombreCompleto : "NUEVO JUGADOR";
    }

    formulario.addEventListener("input", actualizarPrevia);
    formulario.addEventListener("change", actualizarPrevia);
    actualizarPrevia();

    // Muestra la foto elegida antes de guardarla
    const foto = document.getElementById("foto");
    const imagen = document.getElementById("previa-foto");
    foto.addEventListener("change", function () {
        if (foto.files.length > 0) {
            imagen.src = URL.createObjectURL(foto.files[0]);
        }
    });
});

// Pase de lista: actualiza los contadores al marcar a cada jugador
document.addEventListener("DOMContentLoaded", function () {
    const formulario = document.getElementById("form-asistencia");
    if (!formulario) {
        return;
    }
    function contar() {
        const filas = formulario.querySelectorAll("tbody tr");
        const conteo = { presente: 0, falta: 0, justificada: 0, sin: 0 };
        filas.forEach(function (fila) {
            const marcado = fila.querySelector("input[type=radio]:checked");
            if (marcado) {
                conteo[marcado.value] = conteo[marcado.value] + 1;
            } else {
                conteo.sin = conteo.sin + 1;
            }
        });
        document.getElementById("c-presente").textContent = conteo.presente;
        document.getElementById("c-falta").textContent = conteo.falta;
        document.getElementById("c-justificada").textContent = conteo.justificada;
        document.getElementById("c-sin").textContent = conteo.sin;
        const texto = document.getElementById("marcados-texto");
        if (texto) {
            texto.textContent = (filas.length - conteo.sin) + " de " + filas.length + " jugadores marcados";
        }
    }
    formulario.addEventListener("change", contar);
    contar();
});

// Convocatoria: cuenta los marcados y no deja pasar de 12
document.addEventListener("DOMContentLoaded", function () {
    const formulario = document.getElementById("form-convocatoria");
    if (!formulario) {
        return;
    }
    const maximo = parseInt(formulario.dataset.maximo, 10);
    formulario.addEventListener("change", function (evento) {
        const marcados = formulario.querySelectorAll(".convocado:checked").length;
        if (marcados > maximo) {
            evento.target.checked = false;
            alert("Máximo " + maximo + " jugadores por torneo.");
            return;
        }
        document.getElementById("conteo-convocados").textContent = marcados;
    });
});
