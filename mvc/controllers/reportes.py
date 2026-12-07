import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_jugadores import ModelJugadores
from mvc.models.model_entrenamientos import ModelEntrenamientos
from mvc.models.model_asistencias import ModelAsistencias, resumenJugador
from mvc.models.model_partidos import ModelPartidos
from mvc.models.model_base import hoy, aFecha, fechaCorta, MESES
from mvc.controllers.historial_asistencias import historialPorJugador, inicioCuatrimestre

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web})

# RF-20: la coordinación solo consulta su reporte
ROLES = ["entrenador", "coordinacion"]


def partidosDeRama(rama: str, desde: str, hasta: str) -> list[dict[str, Any]]:
    """Partidos jugados de una rama en un periodo, con el nombre de su competencia."""
    model_partidos = ModelPartidos()
    competencias: dict[int, dict[str, Any]] = {}
    for c in model_partidos.obtenerCompetencias():
        competencias[c["id"]] = c
    lista = []
    for p in model_partidos.obtenerPartidos():
        if p["rama"] != rama or p["resultado"] is None:
            continue
        if desde != "" and (p["fecha"] < desde or p["fecha"] > hasta):
            continue
        competencia = competencias.get(p["competencia_id"]) if p["competencia_id"] else None
        p["tipo"] = competencia["tipo"] if competencia else "amistoso"
        p["competencia"] = competencia["nombre"] if competencia else "Amistoso"
        p["fecha_corta"] = fechaCorta(p["fecha"])
        lista.append(p)
    return lista


def reporteGeneral(rama: str, desde: str, hasta: str) -> dict[str, Any]:
    """RF-10: asistencias y resultados de partidos en un rango de fechas."""
    reporte = historialPorJugador(rama, desde, hasta)
    partidos = partidosDeRama(rama, desde, hasta)
    ganados = 0
    for p in partidos:
        if p["resultado"] == "ganado":
            ganados = ganados + 1
    reporte["partidos"] = partidos
    reporte["ganados"] = ganados
    reporte["perdidos"] = len(partidos) - ganados
    return reporte


def reporteIndividual(jugador: dict[str, Any], desde: str, hasta: str) -> dict[str, Any]:
    """RF-18: días entrenados, faltas, % de asistencia y partidos disponible o convocado."""
    fechas: dict[int, str] = {}
    for e in ModelEntrenamientos().obtenerEntrenamientos(desde, hasta):
        fechas[e["id"]] = e["fecha"]
    registros = []
    for a in ModelAsistencias().obtenerAsistencias():
        if a["jugador_id"] == jugador["id"] and a["entrenamiento_id"] in fechas:
            registros.append(a)
    registros.sort(key=lambda a: fechas[a["entrenamiento_id"]], reverse=True)
    resumen = resumenJugador(registros)

    model_partidos = ModelPartidos()
    convocado_en = []
    for cv in model_partidos.obtenerConvocatorias():
        if cv["jugador_id"] == jugador["id"]:
            convocado_en.append(cv["competencia_id"])
    disponible_en = []
    for d in model_partidos.obtenerDisponibilidad():
        if d["jugador_id"] == jugador["id"] and d["puede_asistir"]:
            disponible_en.append(d["partido_id"])

    partidos = []
    for p in partidosDeRama(jugador["rama"], desde, hasta):
        if p["competencia_id"] in convocado_en:
            participacion = "Convocado"
        elif p["id"] in disponible_en:
            participacion = "Disponible"
        else:
            continue
        partidos.append({"fecha": p["fecha_corta"], "detalle": f"{p['tipo'].capitalize()} · {p['rival']}", "participacion": participacion})

    resumen["partidos"] = partidos
    return resumen


def reporteCoordinacion(rama: str) -> dict[str, Any]:
    """RF-19: jugadores activos y resultados de liga y torneos de una rama."""
    jugadores = ModelJugadores().obtenerActivos(rama)
    partidos = partidosDeRama(rama, "", "")
    totales = {"liga": {"ganados": 0, "perdidos": 0}, "torneo": {"ganados": 0, "perdidos": 0}}
    oficiales = []
    for p in partidos:
        if p["tipo"] in totales:
            totales[p["tipo"]]["ganados" if p["resultado"] == "ganado" else "perdidos"] += 1
            oficiales.append(p)
    ganados = totales["liga"]["ganados"] + totales["torneo"]["ganados"]
    perdidos = totales["liga"]["perdidos"] + totales["torneo"]["perdidos"]
    return {"jugadores": jugadores, "partidos": oficiales, "totales": totales, "ganados": ganados, "perdidos": perdidos}


class Reportes:
    """RF-10 (general), RF-18 (individual) y RF-19 (coordinación)."""

    def GET(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        filtros = web.input(tipo="general", rama="femenil", jugador="", ver="",
                            desde=inicioCuatrimestre(hoy()).isoformat(), hasta=hoy().isoformat())
        # RF-20: la coordinación solo ve su reporte
        if web.config.sesion.get("rol", "") == "coordinacion":
            filtros.tipo = "coordinacion"

        errores: list[str] = []
        reporte: dict[str, Any] | None = None
        model_jugadores = ModelJugadores()
        opciones: list[dict[str, Any]] = []

        try:
            for j in model_jugadores.obtenerJugadores():
                id_hash = model_jugadores.generarHash(j["id"])
                opciones.append({"hash": id_hash, "texto": f"{j['nombre']} · #{j['numero_playera']} ({j['rama']})",
                                 "sel": id_hash == filtros.jugador})

            if filtros.ver != "":
                desde = aFecha(filtros.desde)
                hasta = aFecha(filtros.hasta)
                if filtros.tipo != "coordinacion" and (desde is None or hasta is None or desde > hasta):
                    errores.append("Revisa el periodo: la fecha inicial debe ser antes que la final.")
                elif filtros.tipo == "general":
                    reporte = reporteGeneral(filtros.rama, filtros.desde, filtros.hasta)
                elif filtros.tipo == "individual":
                    jugador = model_jugadores.buscarJugador(filtros.jugador)
                    if jugador == []:
                        errores.append("Selecciona un jugador.")
                    else:
                        reporte = reporteIndividual(jugador[0], filtros.desde, filtros.hasta)
                        reporte["nombre"] = jugador[0]["nombre"]
                else:
                    reporte = reporteCoordinacion(filtros.rama)
        except Exception as error:
            logger.error("ERROR 571: %s", error)
            print(f"ERROR 571: {str(error)}")
            errores.append("Ocurrió un error al generar el reporte.")

        periodo = ""
        desde_f = aFecha(filtros.desde)
        hasta_f = aFecha(filtros.hasta)
        if desde_f is not None and hasta_f is not None:
            periodo = f"del {desde_f.day} {MESES[desde_f.month - 1]} {desde_f.year} al {hasta_f.day} {MESES[hasta_f.month - 1]} {hasta_f.year}"

        return render.reportes(filtros, opciones, reporte, errores, periodo)  # type: ignore
