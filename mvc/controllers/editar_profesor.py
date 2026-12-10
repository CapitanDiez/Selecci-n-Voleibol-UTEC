import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_fotos import FOTO_DEFAULT

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

ROLES = ["coordinacion"]


class EditarProfesor:
    """Editar perfil de profesor desde coordinación."""

    def GET(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        profesor = auth_users.buscarProfesor(id_hash)
        if profesor == []:
            return render.editar_profesor({}, [], id_hash)  # type: ignore

        datos = dict(profesor[0])
        datos["matricula"] = datos.get("email", "").split("@")[0]
        datos["foto"] = FOTO_DEFAULT
        return render.editar_profesor(datos, [], id_hash)  # type: ignore

    def POST(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        profesor = auth_users.buscarProfesor(id_hash)
        if profesor == []:
            return render.editar_profesor({}, [], id_hash)  # type: ignore

        actual = profesor[0]
        formulario = web.input()
        nombre = str(formulario.get("nombre", "")).strip()
        primer_apellido = str(formulario.get("primer_apellido", "")).strip()
        segundo_apellido = str(formulario.get("segundo_apellido", "")).strip()
        activo = str(formulario.get("activo", "true")).strip() == "true"

        datos: dict[str, Any] = {
            "nombre": nombre,
            "primer_apellido": primer_apellido,
            "segundo_apellido": segundo_apellido,
            "email": actual.get("email", ""),
            "matricula": actual.get("email", "").split("@")[0],
            "activo": activo,
            "foto": FOTO_DEFAULT,
        }

        errores: list[str] = []
        if nombre == "" or primer_apellido == "" or segundo_apellido == "":
            errores.append("Completa nombre(s), primer apellido y segundo apellido.")

        if errores != []:
            return render.editar_profesor(datos, errores, id_hash)  # type: ignore

        nombre_completo = f"{nombre} {primer_apellido} {segundo_apellido}".strip()
        guardado = auth_users.actualizarProfesor(id_hash, {"nombre": nombre_completo, "activo": activo})
        if guardado == []:
            errores.append("No se pudieron guardar los cambios del profesor.")
            return render.editar_profesor(datos, errores, id_hash)  # type: ignore

        guardado[0]["foto"] = FOTO_DEFAULT
        guardado[0]["matricula"] = datos["matricula"]
        logger.info("Profesor editado por coordinación: %s", datos["email"])
        return render.profesor_editado(guardado[0])  # type: ignore
    