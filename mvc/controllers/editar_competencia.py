import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_partidos import ModelPartidos
from mvc.models.model_base import aFecha, hoy, fechaCorta

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "hoy": hoy, "ruta": web.config.ruta})

# Solo el entrenador cambia las fechas de ligas y torneos
ROLES = ["entrenador"]


def mostrarCompetencia(id_hash: str, mensaje: str, errores: list[str], fechas: dict[str, str] | None):
    """Arma los datos de la competencia para la vista."""
    vista: dict[str, Any] = {"competencia": None, "id_hash": id_hash, "mensaje": mensaje, "errores": errores}
    try:
        competencia = ModelPartidos().buscarCompetencia(id_hash)
        if competencia != []:
            c = competencia[0]
            vista["competencia"] = {
                "nombre": c["nombre"],
                "tipo": c["tipo"].capitalize(),
                "fechas": f"{fechaCorta(c['fecha_inicio'])} al {fechaCorta(c['fecha_fin'])}",
                "fecha_inicio": str(c["fecha_inicio"])[:10],
                "fecha_fin": str(c["fecha_fin"])[:10],
            }
            # Si hubo error se dejan las fechas que escribió el usuario
            if fechas is not None:
                vista["competencia"]["fecha_inicio"] = fechas["fecha_inicio"]
                vista["competencia"]["fecha_fin"] = fechas["fecha_fin"]
    except Exception as error:
        logger.error("ERROR 571: %s", error)
        print(f"ERROR 571: {str(error)}")
    return render.editar_competencia(vista)  # type: ignore


class EditarCompetencia:
    """Cambia las fechas de una liga o torneo (si se extiende o se retrasa)."""

    def GET(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        return mostrarCompetencia(id_hash, "", [], None)

    def POST(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        formulario = web.input(fecha_inicio="", fecha_fin="")
        fechas = {"fecha_inicio": formulario.fecha_inicio.strip(), "fecha_fin": formulario.fecha_fin.strip()}

        try:
            model_partidos = ModelPartidos()
            # Si el HASH fue alterado, buscarCompetencia regresa []
            competencia = model_partidos.buscarCompetencia(id_hash)
            if competencia == []:
                return mostrarCompetencia(id_hash, "", ["Competencia no encontrada."], None)
            c = competencia[0]

            inicio = aFecha(fechas["fecha_inicio"])
            fin = aFecha(fechas["fecha_fin"])
            if inicio is None or fin is None:
                return mostrarCompetencia(id_hash, "", ["Escribe la fecha de inicio y la de fin."], fechas)
            if fin < inicio:
                return mostrarCompetencia(id_hash, "", ["La fecha de fin no puede ser antes de la fecha de inicio."], fechas)
            # Si ya empezó se puede dejar su inicio igual, pero no poner otra fecha pasada
            if inicio < hoy() and fechas["fecha_inicio"] != str(c["fecha_inicio"])[:10]:
                return mostrarCompetencia(id_hash, "", ["La fecha de inicio no puede ser una fecha pasada."], fechas)
            if fin < hoy():
                return mostrarCompetencia(id_hash, "", ["La fecha de fin no puede ser una fecha pasada."], fechas)

            if model_partidos.actualizarFechas(c["id"], fechas["fecha_inicio"], fechas["fecha_fin"]) == []:
                return mostrarCompetencia(id_hash, "", ["No se pudieron cambiar las fechas, intente de nuevo."], fechas)

            logger.info("Fechas de la competencia %s cambiadas: %s al %s", c["id"], fechas["fecha_inicio"], fechas["fecha_fin"])
            return mostrarCompetencia(id_hash, "Fechas actualizadas correctamente.", [], None)
        except Exception as error:
            logger.error("ERROR 572: %s", error)
            print(f"ERROR 572: {str(error)}")
            return mostrarCompetencia(id_hash, "", ["Ocurrió un error, intente de nuevo."], fechas)
        