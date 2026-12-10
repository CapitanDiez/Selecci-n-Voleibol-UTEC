import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_alumnos import ModelAlumnos
from mvc.models.model_fotos import FOTO_DEFAULT

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

DOMINIO_CORREO = "@utectulancingo.edu.mx"

OBLIGATORIOS: list[str] = [
    "nombre",
    "primer_apellido",
    "segundo_apellido",
    "matricula",
    "edad",
]

ROLES = ["coordinacion"]


def validarProfesor(datos: dict[str, Any], auth_users: AuthUsers, model_alumnos: ModelAlumnos) -> list[str]:
    errores: list[str] = []

    for campo in OBLIGATORIOS:
        if datos.get(campo, "") == "":
            errores.append("Completa todos los campos marcados con *.")
            break

    if datos["matricula"] != "" and (not datos["matricula"].isdigit() or len(datos["matricula"]) != 10):
        errores.append("La matrícula debe tener 10 dígitos.")
    if datos["telefono"] != "" and (not datos["telefono"].isdigit() or len(datos["telefono"]) != 10):
        errores.append("El teléfono debe tener 10 dígitos.")
    if datos["edad"] != "" and (not datos["edad"].isdigit() or not 18 <= int(datos["edad"]) <= 80):
        errores.append("La edad debe estar entre 18 y 80 años.")

    if datos["matricula"] != "" and datos["matricula"].isdigit() and len(datos["matricula"]) == 10:
        correo = f"{datos['matricula']}{DOMINIO_CORREO}"
        if auth_users.existeCorreo(correo) or model_alumnos.existeMatricula(datos["matricula"]):
            errores.append(f"El correo {correo} (matrícula {datos['matricula']}) ya existe en el sistema.")

    return errores


class InsertarProfesor:
    """Registrar profesor (entrenador) desde coordinación."""

    def GET(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        return render.insertar_profesor({}, [], DOMINIO_CORREO)  # type: ignore

    def POST(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        formulario = web.input()
        datos: dict[str, Any] = {}
        for campo in OBLIGATORIOS + ["telefono"]:
            datos[campo] = str(formulario.get(campo, "")).strip()

        try:
            model_alumnos = ModelAlumnos()
            errores: list[str] = validarProfesor(datos, auth_users, model_alumnos)
            if errores != []:
                return render.insertar_profesor(datos, errores, DOMINIO_CORREO)  # type: ignore

            nombre_completo = f"{datos['nombre']} {datos['primer_apellido']} {datos['segundo_apellido']}".strip()
            correo = f"{datos['matricula']}{DOMINIO_CORREO}"
            contrasena = datos["matricula"]

            creado, msg_error = auth_users.registrarUsuario(nombre_completo, correo, contrasena, "entrenador")
            if not creado:
                errores.append(msg_error)
                return render.insertar_profesor(datos, errores, DOMINIO_CORREO)  # type: ignore

            profesor = {
                "nombre": nombre_completo,
                "matricula": datos["matricula"],
                "correo": correo,
                "contrasena": contrasena,
                "telefono": datos["telefono"] or "—",
                "edad": datos["edad"],
                "foto": FOTO_DEFAULT,
            }

            logger.info("Profesor registrado por coordinación: %s (%s)", nombre_completo, correo)
            return render.profesor_insertado(profesor)  # type: ignore
        except Exception as error:
            logger.error("ERROR 507: %s", error)
            print(f"ERROR 507: {str(error)}")
            return render.insertar_profesor(datos, ["Ocurrió un error al registrar al profesor, intente de nuevo."], DOMINIO_CORREO)  # type: ignore
        