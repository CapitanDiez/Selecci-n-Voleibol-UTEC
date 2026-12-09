import web
import logging
from mvc.models.auth_users import AuthUsers
from mvc.models.model_partidos import ModelPartidos
from mvc.models.model_base import aFecha, hoy

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "hoy": hoy, "ruta": web.config.ruta})

ROLES = ["entrenador"]


class RegistrarCompetencia:
    """RF-08: registrar una liga o un torneo."""

    def GET(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        return render.registrar_competencia({}, [], "")  # type: ignore

    def POST(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        formulario = web.input(nombre="", tipo="", fecha_inicio="", fecha_fin="")
        datos = {
            "nombre": formulario.nombre.strip(),
            "tipo": formulario.tipo.strip(),
            "fecha_inicio": formulario.fecha_inicio.strip(),
            "fecha_fin": formulario.fecha_fin.strip(),
        }
        errores: list[str] = []

        try:
            inicio = aFecha(datos["fecha_inicio"])
            fin = aFecha(datos["fecha_fin"])
            if datos["nombre"] == "" or datos["tipo"] not in ["liga", "torneo"] or inicio is None or fin is None:
                errores.append("Completa todos los campos marcados con *.")
            elif fin < inicio:
                errores.append("La fecha de fin no puede ser antes de la fecha de inicio.")
            elif inicio < hoy():
                errores.append("La fecha de inicio no puede ser una fecha pasada.")

            if errores != []:
                return render.registrar_competencia(datos, errores, "")  # type: ignore

            competencia = ModelPartidos().insertarCompetencia(datos["nombre"], datos["tipo"], datos["fecha_inicio"], datos["fecha_fin"])
            if competencia == []:
                return render.registrar_competencia(datos, ["No se pudo guardar la competencia, intente de nuevo."], "")  # type: ignore

            logger.info("Competencia registrada: %s", datos["nombre"])
            return render.registrar_competencia({}, [], f"Competencia '{datos['nombre']}' registrada correctamente.")  # type: ignore
        except Exception as error:
            logger.error("ERROR 542: %s", error)
            print(f"ERROR 542: {str(error)}")
            return render.registrar_competencia(datos, ["Ocurrió un error, intente de nuevo."], "")  # type: ignore
        