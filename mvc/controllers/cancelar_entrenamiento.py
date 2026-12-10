import web
import logging
from mvc.models.auth_users import AuthUsers
from mvc.models.model_entrenamientos import ModelEntrenamientos
from mvc.controllers.entrenamientos import mostrarEntrenamientos

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

ROLES = ["entrenador"]


class CancelarEntrenamiento:
    """Cancela un entrenamiento fijo o extra (no se borra, cambia a 'cancelado')."""

    def POST(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        try:
            model_entrenamientos = ModelEntrenamientos()
            # Si el HASH fue alterado, buscarEntrenamiento regresa []
            entrenamiento = model_entrenamientos.buscarEntrenamiento(id_hash)
            if entrenamiento == [] or entrenamiento[0]["estado"] != "programado":
                return mostrarEntrenamientos("todas", "", ["Entrenamiento no encontrado."], {})
            model_entrenamientos.cancelarEntrenamiento(id_hash)
            logger.info("Entrenamiento %s cancelado", id_hash.split(":")[0])
            return mostrarEntrenamientos("todas", "Entrenamiento cancelado.", [], {})
        except Exception as error:
            logger.error("ERROR 513: %s", error)
            print(f"ERROR 513: {str(error)}")
            return mostrarEntrenamientos("todas", "", ["Ocurrió un error, intente de nuevo."], {})
        