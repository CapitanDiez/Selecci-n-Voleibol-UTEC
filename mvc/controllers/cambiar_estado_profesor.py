import web
import logging
from mvc.models.auth_users import AuthUsers
from mvc.models.model_fotos import FOTO_DEFAULT

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

ROLES = ["coordinacion"]


class CambiarEstadoProfesor:
    """Dar de baja o reactivar profesor desde coordinación sin eliminar su registro."""

    def GET(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        try:
            profesor = auth_users.buscarProfesor(id_hash)
            if profesor != []:
                profesor[0]["foto"] = FOTO_DEFAULT
                profesor[0]["matricula"] = profesor[0].get("email", "").split("@")[0]
            return render.cambiar_estado_profesor(profesor, id_hash)  # type: ignore
        except Exception as error:
            logger.error("ERROR 509: %s", error)
            print(f"ERROR 509: {str(error)}")
            return render.cambiar_estado_profesor([], id_hash)  # type: ignore

    def POST(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        try:
            profesor = auth_users.buscarProfesor(id_hash)
            if profesor == []:
                return render.estado_profesor_cambiado([])  # type: ignore

            nuevo_estado = not bool(profesor[0].get("activo", True))
            actualizado = auth_users.actualizarProfesor(id_hash, {"activo": nuevo_estado})
            if actualizado != []:
                actualizado[0]["foto"] = FOTO_DEFAULT
                actualizado[0]["matricula"] = actualizado[0].get("email", "").split("@")[0]
            logger.info("Estado de profesor actualizado por coordinación: %s -> activo=%s", profesor[0].get("email"), nuevo_estado)
            return render.estado_profesor_cambiado(actualizado)  # type: ignore
        except Exception as error:
            logger.error("ERROR 510: %s", error)
            print(f"ERROR 510: {str(error)}")
            return render.estado_profesor_cambiado([])  # type: ignore
        