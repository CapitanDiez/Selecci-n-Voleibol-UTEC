import web
import logging
from datetime import date
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_jugadores import ModelJugadores
from mvc.models.model_entrenamientos import ModelEntrenamientos
from mvc.models.model_asistencias import ModelAsistencias, resumenJugador
from mvc.models.model_base import hoy, aFecha, fechaCorta

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

ROLES = ["entrenador"]


def inicioCuatrimestre(fecha: date) -> date:
    """Ene–Abr, May–Ago, Sep–Dic."""
    if fecha.month >= 9:
        return date(fecha.year, 9, 1)
    if fecha.month >= 5:
        return date(fecha.year, 5, 1)
    return date(fecha.year, 1, 1)


def historialPorJugador(rama: str, desde: str, hasta: str) -> dict[str, Any]:
    """
    Calcula el historial de asistencias de los jugadores activos de una rama en un periodo.
    Lo usan Historial de asistencias y Reportes.
    """
    resultado: dict[str, Any] = {"filas": [], "realizados": 0, "promedio": 0, "justificadas": 0, "posibles_bajas": 0}

    entrenamientos = ModelEntrenamientos().obtenerEntrenamientos(desde, hasta)
    fechas: dict[int, str] = {}
    for e in entrenamientos:
        if e["rama"] == rama:
            fechas[e["id"]] = e["fecha"]

    asistencias = ModelAsistencias().obtenerAsistencias()
    realizados = set()
    for a in asistencias:
        if a["entrenamiento_id"] in fechas:
            realizados.add(a["entrenamiento_id"])
    resultado["realizados"] = len(realizados)

    suma = 0
    con_datos = 0
    for j in ModelJugadores().obtenerActivos(rama):
        # Registros del jugador en el periodo, del más reciente al más antiguo
        registros = []
        for a in asistencias:
            if a["jugador_id"] == j["id"] and a["entrenamiento_id"] in fechas:
                registros.append(a)
        registros.sort(key=lambda a: fechas[a["entrenamiento_id"]], reverse=True)

        resumen = resumenJugador(registros)
        palabras = j["nombre"].split()
        iniciales = palabras[0][0] + (palabras[1][0] if len(palabras) > 1 else "")

        if resumen["posible_baja"]:
            alerta = "Posible baja"
            resultado["posibles_bajas"] = resultado["posibles_bajas"] + 1
        elif resumen["total"] > 0 and resumen["porcentaje"] < 80:
            alerta = "Revisar"
        else:
            alerta = ""

        if resumen["total"] > 0:
            suma = suma + resumen["porcentaje"]
            con_datos = con_datos + 1
        resultado["justificadas"] = resultado["justificadas"] + resumen["justificadas"]

        resumen.update({
            "id": j["id"],
            "nombre": j["nombre"],
            "matricula": j["matricula"],
            "foto": j.get("foto") or "default.png",
            "numero": j["numero_playera"],
            "iniciales": iniciales.upper(),
            "alerta": alerta,
        })
        resultado["filas"].append(resumen)

    if con_datos > 0:
        resultado["promedio"] = round(suma / con_datos)
    return resultado


class HistorialAsistencias:
    """Historial de asistencias por rama y periodo (RF-06, RF-09, RF-13)."""

    def GET(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        filtros = web.input(rama="femenil", desde=inicioCuatrimestre(hoy()).isoformat(), hasta=hoy().isoformat())
        errores: list[str] = []
        datos: dict[str, Any] = {"filas": [], "realizados": 0, "promedio": 0, "justificadas": 0, "posibles_bajas": 0}

        try:
            desde = aFecha(filtros.desde)
            hasta = aFecha(filtros.hasta)
            if desde is None or hasta is None or desde > hasta:
                errores.append("Revisa el periodo: la fecha inicial debe ser antes que la final.")
            else:
                datos = historialPorJugador(filtros.rama, filtros.desde, filtros.hasta)
                # Texto del periodo en día/mes/año, ej. "22/06/2026"
                datos["periodo"] = f"Del {fechaCorta(filtros.desde)} al {fechaCorta(filtros.hasta)}"
        except Exception as error:
            logger.error("ERROR 531: %s", error)
            print(f"ERROR 531: {str(error)}")
            errores.append("Ocurrió un error al consultar el historial.")

        datos["hoy"] = hoy().isoformat()
        return render.historial_asistencias(datos, filtros, errores)  # type: ignore
