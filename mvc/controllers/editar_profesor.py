import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_fotos import FOTO_DEFAULT
from mvc.controllers.insertar_profesor import TALLERES, DOMINIO_CORREO, validarProfesor

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

ROLES = ["coordinacion"]


def prepararDatosProfesor(profesor: dict[str, Any]) -> dict[str, str]:
    datos: dict[str, str] = {}
    for clave, valor in profesor.items():
        datos[clave] = "" if valor is None else str(valor)
    if datos.get("matricula", "") == "" and "@" in datos.get("email", ""):
        datos["matricula"] = datos["email"].split("@")[0]
    datos["contrasena"] = datos.get("matricula", "")
    datos["rol"] = "profesor"
    return datos


class EditarProfesor:
    """Editar profesor desde coordinación."""

    def GET(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        try:
            profesor = auth_users.buscarProfesor(id_hash)
            if profesor == []:
                return render.editar_profesor({}, [], DOMINIO_CORREO, TALLERES, id_hash)  # type: ignore

            return render.editar_profesor(prepararDatosProfesor(profesor[0]), [], DOMINIO_CORREO, TALLERES, id_hash)  # type: ignore
        except Exception as error:
            logger.error("ERROR 508: %s", error)
            print(f"ERROR 508: {str(error)}")
            return render.editar_profesor({}, ["Ocurrió un error al cargar el profesor."], DOMINIO_CORREO, TALLERES, id_hash)  # type: ignore

    def POST(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        profesor = auth_users.buscarProfesor(id_hash)
        if profesor == []:
            return render.editar_profesor({}, [], DOMINIO_CORREO, TALLERES, id_hash)  # type: ignore

        actual = profesor[0]
        correo_anterior = str(actual.get("email", "")).strip()
        formulario = web.input()
        campos = ["nombre", "primer_apellido", "segundo_apellido", "matricula", "edad", "taller", "telefono"]

        datos: dict[str, Any] = {}
        for campo in campos:
            datos[campo] = str(formulario.get(campo, "")).strip()

        datos["nombre_solo"] = datos["nombre"]
        datos["rol"] = "profesor"
        datos["activo"] = actual.get("activo", True)
        if datos["matricula"] != "":
            datos["correo"] = f"{datos['matricula']}{DOMINIO_CORREO}"
            datos["contrasena"] = datos["matricula"]
        else:
            datos["correo"] = ""
            datos["contrasena"] = ""

        try:
            errores = validarProfesor(datos, auth_users, excluir_id=actual["id"])
            if errores != []:
                return render.editar_profesor(datos, errores, DOMINIO_CORREO, TALLERES, id_hash)  # type: ignore

            cambios: dict[str, Any] = {
                "nombre": f"{datos['nombre']} {datos['primer_apellido']} {datos['segundo_apellido']}".strip(),
                "matricula": datos["matricula"],
                "email": datos["correo"],
                "telefono": None if datos["telefono"] == "" else datos["telefono"],
                "edad": int(datos["edad"]),
                "taller": datos["taller"],
                "rol": "profesor",
            }

            guardado = auth_users.actualizarProfesor(
                id_hash,
                cambios,
                correo_anterior=correo_anterior,
                nueva_contrasena=datos["contrasena"],
            )
            if guardado == []:
                errores.append("No se pudieron guardar los cambios, intente de nuevo.")
                return render.editar_profesor(datos, errores, DOMINIO_CORREO, TALLERES, id_hash)  # type: ignore

            guardado[0]["foto"] = FOTO_DEFAULT
            logger.info("Profesor editado por coordinación: %s", datos["matricula"])
            return render.profesor_editado(guardado)  # type: ignore
        except Exception as error:
            logger.error("ERROR 509: %s", error)
            print(f"ERROR 509: {str(error)}")
            return render.editar_profesor(datos, ["Ocurrió un error, intente de nuevo."], DOMINIO_CORREO, TALLERES, id_hash)  # type: ignore
        