import web
import logging
from mvc.models.auth_users import AuthUsers
from mvc.models.model_fotos import FOTO_DEFAULT

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

ROLES = ["coordinacion"]


class ListaProfesores:
    """Lista de profesores (entrenadores) para edición desde coordinación."""

    def GET(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        try:
            profesores = auth_users.obtenerProfesores()
            for p in profesores:
                p["id_hash"] = auth_users.generarHash(p["id"])
                p["foto"] = FOTO_DEFAULT
                p["matricula"] = p.get("email", "").split("@")[0]
            return render.lista_profesores(profesores)  # type: ignore
        except Exception as error:
            logger.error("ERROR 508: %s", error)
            print(f"ERROR 508: {str(error)}")
            return render.lista_profesores([])  # type: ignore
        