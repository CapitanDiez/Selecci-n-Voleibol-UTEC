import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_jugadores import ModelJugadores
from mvc.models.model_partidos import ModelPartidos, MAXIMO_CONVOCADOS
from mvc.models.model_base import fechaCorta

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web})

ROLES = ["entrenador"]


def mostrarConvocatoria(id_hash: str, rama: str, mensaje: str, errores: list[str], seleccion: list[int] | None):
    vista: dict[str, Any] = {"competencia": None, "jugadores": [], "rama": rama, "mensaje": mensaje,
                             "errores": errores, "id_hash": id_hash, "maximo": MAXIMO_CONVOCADOS, "marcados": 0}
    try:
        model_partidos = ModelPartidos()
        competencia = model_partidos.buscarCompetencia(id_hash)
        if competencia == []:
            return render.convocatoria(vista)  # type: ignore
        c = competencia[0]
        if c["tipo"] != "torneo":
            vista["errores"] = ["La convocatoria solo aplica para torneos."]
            return render.convocatoria(vista)  # type: ignore
        vista["competencia"] = {"nombre": c["nombre"], "fechas": f"{fechaCorta(c['fecha_inicio'])} al {fechaCorta(c['fecha_fin'])}"}

        if seleccion is None:
            seleccion = []
            for cv in model_partidos.obtenerConvocatorias():
                if cv["competencia_id"] == c["id"]:
                    seleccion.append(cv["jugador_id"])

        for j in ModelJugadores().obtenerActivos(rama):
            marcado = j["id"] in seleccion
            if marcado:
                vista["marcados"] = vista["marcados"] + 1
            vista["jugadores"].append({"id": j["id"], "nombre": j["nombre"], "posicion": j["posicion"].capitalize(),
                                       "numero": j["numero_playera"], "marcado": marcado})
    except Exception as error:
        logger.error("ERROR 561: %s", error)
        print(f"ERROR 561: {str(error)}")
    return render.convocatoria(vista)  # type: ignore


class Convocatoria:
    """RF-17: convocatoria para un torneo, máximo 12 jugadores activos de la misma rama."""

    def GET(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        filtros = web.input(rama="varonil")
        return mostrarConvocatoria(id_hash, filtros.rama, "", [], None)

    def POST(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        # jugadores=[] hace que web.py entregue todas las casillas marcadas como lista
        formulario = web.input(rama="varonil", jugadores=[])
        rama: str = formulario.rama
        seleccion: list[int] = []
        for valor in formulario.jugadores:
            if str(valor).isdigit():
                seleccion.append(int(valor))

        try:
            model_partidos = ModelPartidos()
            competencia = model_partidos.buscarCompetencia(id_hash)
            if competencia == [] or competencia[0]["tipo"] != "torneo":
                return mostrarConvocatoria(id_hash, rama, "", ["Torneo no encontrado."], seleccion)

            # RF-17: solo jugadores activos de la rama y máximo 12
            activos = []
            for j in ModelJugadores().obtenerActivos(rama):
                activos.append(j["id"])
            for jugador_id in seleccion:
                if jugador_id not in activos:
                    return mostrarConvocatoria(id_hash, rama, "", ["Solo se pueden convocar jugadores activos de la rama."], seleccion)
            if len(seleccion) > MAXIMO_CONVOCADOS:
                return mostrarConvocatoria(id_hash, rama, "", [f"Máximo {MAXIMO_CONVOCADOS} jugadores por torneo; marcaste {len(seleccion)}."], seleccion)

            # Quita la convocatoria anterior de esta rama y guarda la nueva
            competencia_id = competencia[0]["id"]
            quitar = []
            for cv in model_partidos.obtenerConvocatorias():
                if cv["competencia_id"] == competencia_id and cv["jugador_id"] in activos:
                    quitar.append(cv["jugador_id"])
            if not model_partidos.guardarConvocatoria(competencia_id, quitar, seleccion):
                return mostrarConvocatoria(id_hash, rama, "", ["No se pudo guardar la convocatoria, intente de nuevo."], seleccion)

            logger.info("Convocatoria guardada: competencia %s, rama %s (%s jugadores)", competencia_id, rama, len(seleccion))
            return mostrarConvocatoria(id_hash, rama, "Convocatoria guardada correctamente.", [], None)
        except Exception as error:
            logger.error("ERROR 562: %s", error)
            print(f"ERROR 562: {str(error)}")
            return mostrarConvocatoria(id_hash, rama, "", ["Ocurrió un error, intente de nuevo."], seleccion)
