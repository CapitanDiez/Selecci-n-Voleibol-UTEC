import web
import logging
from datetime import timedelta
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_alumnos import ModelAlumnos
from mvc.models.model_entrenamientos import ModelEntrenamientos
from mvc.models.model_asistencias import ModelAsistencias
from mvc.models.model_base import hoy, lunesDeSemana, aFecha, fechaLarga, fechaConDia, hora

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

ROLES = ["entrenador", "capitan"]


def mostrarPaseLista(rama: str, entrenamiento_hash: str, mensaje: str, errores: list[str], marcados: dict[str, Any]):
    """Arma la pantalla de Pase de lista."""
    vista: dict[str, Any] = {
        "rama": rama, "opciones": [], "entrenamiento": None, "alumnos": [],
        "registrado": False, "mensaje": mensaje, "errores": errores,
        "conteo": {"presente": 0, "falta": 0, "justificada": 0, "sin_marcar": 0},
    }
    try:
        model_entrenamientos = ModelEntrenamientos()
        model_entrenamientos.generarSemana(lunesDeSemana(hoy()))

        desde = (hoy() - timedelta(days=14)).isoformat()
        entrenamientos = model_entrenamientos.obtenerEntrenamientos(desde, hoy().isoformat())
        disponibles = []
        for e in entrenamientos:
            if e["rama"] == rama and e["estado"] == "programado":
                disponibles.append(e)

        elegido = None
        id_url = model_entrenamientos.validarHash(entrenamiento_hash) if entrenamiento_hash != "" else None
        for e in disponibles:
            if e["id"] == id_url:
                elegido = e
        if elegido is None:
            for e in disponibles:
                if aFecha(e["fecha"]) == hoy():
                    elegido = e
        if elegido is None and disponibles != []:
            elegido = disponibles[-1]

        for e in reversed(disponibles):
            vista["opciones"].append({
                "hash": model_entrenamientos.generarHash(e["id"]),
                "texto": f"{fechaConDia(e['fecha'])} · {hora(e['hora_inicio'])} – {hora(e['hora_fin'])} ({e['tipo']})",
                "sel": elegido is not None and e["id"] == elegido["id"],
            })

        if elegido is None:
            return render.pase_lista(vista)  # type: ignore

        es_hoy = aFecha(elegido["fecha"]) == hoy()
        vista["entrenamiento"] = {
            "hash": model_entrenamientos.generarHash(elegido["id"]),
            "etiqueta": "ENTRENAMIENTO DE HOY" if es_hoy else "ENTRENAMIENTO",
            "titulo": f"{fechaLarga(elegido['fecha'])} · {hora(elegido['hora_inicio'])} – {hora(elegido['hora_fin'])}",
            "tipo": "Horario fijo" if elegido["tipo"] == "fijo" else "Entrenamiento extra",
        }

        alumnos = ModelAlumnos().obtenerActivos(rama)

        guardadas = ModelAsistencias().asistenciasDeEntrenamiento(elegido["id"])
        if guardadas != []:
            vista["registrado"] = True
            marcados = {}
            for a in guardadas:
                marcados[f"estado_{a['jugador_id']}"] = a["estado"]
                marcados[f"motivo_{a['jugador_id']}"] = a["motivo"] or ""

        for a in alumnos:
            palabras = a["nombre"].split()
            iniciales = palabras[0][0] + (palabras[1][0] if len(palabras) > 1 else "")
            estado = marcados.get(f"estado_{a['id']}", "")
            if estado in vista["conteo"]:
                vista["conteo"][estado] = vista["conteo"][estado] + 1
            else:
                vista["conteo"]["sin_marcar"] = vista["conteo"]["sin_marcar"] + 1
            vista["alumnos"].append({
                "id": a["id"],
                "nombre": a["nombre"],
                "matricula": a["matricula"],
                "iniciales": iniciales.upper(),
                "posicion": a["posicion"].capitalize(),
                "numero": a["numero_playera"],
                "estado": estado,
                "motivo": marcados.get(f"motivo_{a['id']}", ""),
            })
    except Exception as error:
        logger.error("ERROR 521: %s", error)
        print(f"ERROR 521: {str(error)}")

    return render.pase_lista(vista)  # type: ignore


class PaseLista:
    """RF-03 (solo activos), RF-05 (registrar asistencia) y RF-14 (sin duplicados)."""

    def GET(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        filtros = web.input(rama="femenil", entrenamiento="")
        return mostrarPaseLista(filtros.rama, filtros.entrenamiento, "", [], {})

    def POST(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        formulario = web.input(rama="femenil", entrenamiento="")
        rama: str = formulario.rama
        entrenamiento_hash: str = formulario.entrenamiento
        marcados: dict[str, Any] = dict(formulario)
        errores: list[str] = []

        try:
            model_entrenamientos = ModelEntrenamientos()
            model_asistencias = ModelAsistencias()

            entrenamiento = model_entrenamientos.buscarEntrenamiento(entrenamiento_hash)
            if entrenamiento == [] or entrenamiento[0]["estado"] != "programado" or entrenamiento[0]["rama"] != rama:
                return mostrarPaseLista(rama, "", "", ["Entrenamiento no encontrado."], {})
            entrenamiento_id = entrenamiento[0]["id"]

            alumnos = ModelAlumnos().obtenerActivos(rama)
            registros: list[dict[str, Any]] = []
            for a in alumnos:
                estado = marcados.get(f"estado_{a['id']}", "")
                motivo = str(marcados.get(f"motivo_{a['id']}", "")).strip()
                if estado not in ["presente", "falta", "justificada"]:
                    errores.append(f"Falta marcar a {a['nombre']}.")
                    continue
                if estado == "justificada" and len(motivo) < 10:
                    errores.append(f"Escribe el motivo de la falta justificada de {a['nombre']} (mínimo 10 caracteres).")
                if model_asistencias.existeAsistencia(entrenamiento_id, a["id"]):
                    errores.append(f"{a['nombre']} ya tiene asistencia registrada en este entrenamiento.")
                registros.append({
                    "entrenamiento_id": entrenamiento_id,
                    "jugador_id": a["id"],
                    "estado": estado,
                    "motivo": motivo if estado == "justificada" else None,
                })

            if errores != []:
                return mostrarPaseLista(rama, entrenamiento_hash, "", errores, marcados)

            if not model_asistencias.insertarAsistencias(registros):
                return mostrarPaseLista(rama, entrenamiento_hash, "", ["No se pudo guardar la asistencia, intente de nuevo."], marcados)

            logger.info("Pase de lista guardado: entrenamiento %s (%s registros)", entrenamiento_id, len(registros))
            return mostrarPaseLista(rama, entrenamiento_hash, "Asistencia guardada correctamente.", [], {})
        except Exception as error:
            logger.error("ERROR 522: %s", error)
            print(f"ERROR 522: {str(error)}")
            return mostrarPaseLista(rama, entrenamiento_hash, "", ["Ocurrió un error, intente de nuevo."], marcados)
        