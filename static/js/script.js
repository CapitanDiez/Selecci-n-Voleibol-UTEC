// Fechas: la interfaz usa DD/MM/AAAA y conserva AAAA-MM-DD para el servidor.
document.addEventListener("DOMContentLoaded", function () {
    function fechaIsoADiaMesAnio(valor) {
        const partes = /^(\d{4})-(\d{2})-(\d{2})$/.exec(valor || "");
        return partes ? partes[3] + "/" + partes[2] + "/" + partes[1] : "";
    }

    function fechaDiaMesAnioAIso(valor) {
        const partes = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec((valor || "").trim());
        if (!partes) return "";
        const dia = Number(partes[1]);
        const mes = Number(partes[2]);
        const anio = Number(partes[3]);
        const bisiesto = anio % 4 === 0 && (anio % 100 !== 0 || anio % 400 === 0);
        const diasMes = [31, bisiesto ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
        if (anio < 1 || mes < 1 || mes > 12 || dia < 1 || dia > diasMes[mes - 1]) return "";
        return partes[3] + "-" + partes[2] + "-" + partes[1];
    }

    document.querySelectorAll('input[type="date"]').forEach(function (campo, indice) {
        const nombreId = campo.id || campo.name || "fecha-" + indice;
        const textoId = campo.id || campo.name || nombreId + "-texto";
        const valorInicial = campo.value;
        const eraObligatorio = campo.required;
        const minimo = campo.getAttribute("min") || "";
        const maximo = campo.getAttribute("max") || "";
        const etiqueta = Array.from(document.querySelectorAll("label")).find(function (label) {
            return label.htmlFor === campo.id || label.htmlFor === campo.name;
        });
        const textoEtiqueta = etiqueta ? etiqueta.textContent.trim().replace(/\s*\*\s*$/, "") : "Fecha";
        const contenedor = document.createElement("div");
        contenedor.className = "fecha-control";
        const visible = document.createElement("input");
        visible.type = "text";
        visible.id = textoId;
        visible.className = "fecha-texto";
        visible.placeholder = "dd/mm/aaaa";
        visible.inputMode = "numeric";
        visible.autocomplete = "off";
        visible.required = eraObligatorio;
        visible.pattern = "\\d{2}/\\d{2}/\\d{4}";
        visible.title = "Escribe la fecha como DD/MM/AAAA.";
        visible.setAttribute("aria-label", textoEtiqueta);
        visible.value = fechaIsoADiaMesAnio(valorInicial);

        campo.id = nombreId + "-calendario";
        campo.required = false;
        campo.removeAttribute("min");
        campo.removeAttribute("max");
        campo.classList.add("fecha-calendario-nativo");
        campo.setAttribute("aria-hidden", "true");
        campo.tabIndex = -1;

        const botonCalendario = document.createElement("button");
        botonCalendario.type = "button";
        botonCalendario.className = "fecha-calendario";
        botonCalendario.setAttribute("aria-label", "Abrir calendario para " + textoEtiqueta);
        botonCalendario.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="3" y="5" width="18" height="16" rx="2"></rect><path d="M16 3v4M8 3v4M3 10h18"></path></svg>';
        botonCalendario.addEventListener("click", function () {
            try {
                campo.showPicker();
            } catch (error) {
                campo.click();
            }
        });

        const padre = campo.parentNode;
        padre.insertBefore(contenedor, campo);
        contenedor.appendChild(visible);
        contenedor.appendChild(botonCalendario);
        contenedor.appendChild(campo);

        function sincronizarFecha() {
            const texto = visible.value.trim();
            visible.setCustomValidity("");
            if (texto === "") {
                campo.value = "";
                return !visible.required;
            }
            const iso = fechaDiaMesAnioAIso(texto);
            if (!iso) {
                campo.value = "";
                visible.setCustomValidity("Escribe una fecha válida con el formato DD/MM/AAAA.");
                return false;
            }
            if (minimo && iso < minimo) {
                campo.value = "";
                visible.setCustomValidity("La fecha debe ser igual o posterior al " + fechaIsoADiaMesAnio(minimo) + ".");
                return false;
            }
            if (maximo && iso > maximo) {
                campo.value = "";
                visible.setCustomValidity("La fecha debe ser igual o anterior al " + fechaIsoADiaMesAnio(maximo) + ".");
                return false;
            }
            campo.value = iso;
            return true;
        }

        visible.addEventListener("input", sincronizarFecha);
        visible.addEventListener("change", sincronizarFecha);
        campo.addEventListener("change", function () {
            visible.value = fechaIsoADiaMesAnio(campo.value);
            sincronizarFecha();
        });
        const formulario = campo.closest("form");
        if (formulario) {
            formulario.addEventListener("submit", function (evento) {
                if (!sincronizarFecha()) {
                    evento.preventDefault();
                    visible.reportValidity();
                    visible.focus();
                }
            });
        }
    });
});

// Alterna la visibilidad de cada contraseña sin perder el foco del campo.
document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll(".password-toggle[data-target]").forEach(function (toggle) {
        toggle.addEventListener("click", function () {
            const password = document.getElementById(toggle.dataset.target);
            if (!password) return;
            const mostrar = password.type === "password";
            password.type = mostrar ? "text" : "password";
            toggle.classList.toggle("is-visible", mostrar);
            toggle.setAttribute("aria-label", mostrar ? "Ocultar contraseña" : "Mostrar contraseña");
            toggle.setAttribute("aria-pressed", String(mostrar));
            password.focus();
        });
    });

    const toggleCambio = document.getElementById("mostrar-cambio");
    const formLogin = document.getElementById("form-login");
    const formCambio = document.getElementById("form-cambio");
    if (toggleCambio && formLogin && formCambio) {
        toggleCambio.addEventListener("click", function () {
            const mostrar = formCambio.hidden;
            formCambio.hidden = !mostrar;
            formLogin.hidden = mostrar;
            toggleCambio.setAttribute("aria-expanded", String(mostrar));
            toggleCambio.textContent = mostrar ? "Volver a iniciar sesión" : "¿Olvidaste tu contraseña?";
            if (mostrar) formCambio.querySelector("input[type=email]").focus();
            else formLogin.querySelector("input[type=email]").focus();
        });
    }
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


// Navegación plegable para tablet y móvil.
document.addEventListener("DOMContentLoaded", function () {
    const boton = document.getElementById("menu-toggle");
    const menu = document.getElementById("menu-lateral");
    const fondo = document.getElementById("menu-overlay");
    if (!boton || !menu || !fondo) return;

    function cerrarMenu(devolverFoco) {
        document.body.classList.remove("menu-abierto");
        fondo.hidden = true;
        boton.setAttribute("aria-expanded", "false");
        boton.setAttribute("aria-label", "Abrir menú");
        if (devolverFoco) boton.focus();
    }

    boton.addEventListener("click", function () {
        const abierto = !document.body.classList.contains("menu-abierto");
        document.body.classList.toggle("menu-abierto", abierto);
        fondo.hidden = !abierto;
        boton.setAttribute("aria-expanded", String(abierto));
        boton.setAttribute("aria-label", abierto ? "Cerrar menú" : "Abrir menú");
        if (abierto) {
            const primerEnlace = menu.querySelector("nav a");
            if (primerEnlace) primerEnlace.focus();
        }
    });

    fondo.addEventListener("click", function () { cerrarMenu(true); });
    menu.querySelectorAll("nav a, .salir").forEach(function (enlace) {
        enlace.addEventListener("click", function () { cerrarMenu(false); });
    });
    document.addEventListener("keydown", function (evento) {
        if (evento.key === "Escape" && document.body.classList.contains("menu-abierto")) {
            cerrarMenu(true);
        }
    });
});


// Vista previa de foto de perfil, visible únicamente en el perfil.
document.addEventListener("DOMContentLoaded", function () {
    const input = document.getElementById("foto_perfil");
    const imagen = document.getElementById("perfil-foto-preview");
    const iniciales = document.getElementById("perfil-avatar-iniciales");
    if (!input || !imagen) return;
    input.addEventListener("change", function () {
        const archivo = input.files && input.files[0];
        if (!archivo) return;
        const url = URL.createObjectURL(archivo);
        imagen.src = url;
        imagen.hidden = false;
        if (iniciales) iniciales.hidden = true;
    });
});


// Confirma el cierre de sesión desde la barra lateral o el perfil.
document.addEventListener("DOMContentLoaded", function () {
    const dialogo = document.getElementById("confirmar-sesion");
    const cancelar = document.getElementById("cancelar-cierre-sesion");
    const aceptar = document.getElementById("aceptar-cierre-sesion");
    if (!dialogo || !cancelar || !aceptar) return;

    let destinoCierre = "";
    document.querySelectorAll(".js-confirmar-cierre").forEach(function (enlace) {
        enlace.addEventListener("click", function (evento) {
            evento.preventDefault();
            destinoCierre = enlace.href;
            if (typeof dialogo.showModal === "function") {
                dialogo.showModal();
                cancelar.focus();
            } else if (window.confirm("¿Seguro que quieres cerrar sesión?")) {
                window.location.assign(destinoCierre);
            }
        });
    });

    cancelar.addEventListener("click", function () { dialogo.close(); });
    aceptar.addEventListener("click", function () {
        dialogo.close();
        if (destinoCierre) window.location.assign(destinoCierre);
    });
});
