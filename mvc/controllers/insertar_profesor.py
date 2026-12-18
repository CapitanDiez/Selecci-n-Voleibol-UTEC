import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_fotos import FOTO_DEFAULT

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

DOMINIO_CORREO = "@utectulancingo.edu.mx"

TALLERES = [
    "Arte Textil",
    "Artes Visuales",
    "Baile Moderno",
    "Basquetbol",
    "Bordado de Tenangos",
    "Canto y/o Guitarra",
    "Danza Folklórica",
    "Futbol",
    "Popotillo",
    "Taekwondo",
    "Teatro",
    "Voleibol",
]

OBLIGATORIOS: list[str] = [
    "nombre",
    "primer_apellido",
    "segundo_apellido",
    "matricula",
    "edad",
    "taller",
]

ROLES = ["coordinacion"]


def validarProfesor(datos: dict[str, Any], auth_users: AuthUsers, excluir_id: int | None = None) -> list[str]:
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
    if datos["taller"] != "" and datos["taller"] not in TALLERES:
        errores.append("Selecciona un taller válido de la lista.")

    if datos["matricula"] != "" and auth_users.existeMatriculaProfesor(datos["matricula"], excluir_id):
        errores.append(f"La matrícula {datos['matricula']} ya está registrada.")
    if excluir_id is None and datos.get("correo", "") != "" and auth_users.existeCorreo(datos["correo"]):
        errores.append(f"El correo {datos['correo']} ya está registrado.")

    return errores


class InsertarProfesor:
    """Agregar profesor con rol predeterminado 'profesor' y taller asignado."""

    def GET(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        return render.insertar_profesor({"rol": "profesor"}, [], DOMINIO_CORREO, TALLERES)  # type: ignore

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

        datos["rol"] = "profesor"
        if datos["matricula"] != "":
            datos["correo"] = f"{datos['matricula']}{DOMINIO_CORREO}"
            datos["contrasena"] = datos["matricula"]
        else:
            datos["correo"] = ""
            datos["contrasena"] = ""

        try:
            errores = validarProfesor(datos, auth_users)
            if errores != []:
                return render.insertar_profesor(datos, errores, DOMINIO_CORREO, TALLERES)  # type: ignore

            registro: dict[str, Any] = {
                "nombre": f"{datos['nombre']} {datos['primer_apellido']} {datos['segundo_apellido']}".strip(),
                "matricula": datos["matricula"],
                "correo": datos["correo"],
                "contrasena": datos["contrasena"],
                "telefono": None if datos["telefono"] == "" else datos["telefono"],
                "edad": int(datos["edad"]),
                "taller": datos["taller"],
                "rol": "profesor",
            }

            profesor = auth_users.registrarProfesor(registro)
            if profesor == []:
                errores.append("No se pudo registrar el profesor, intente de nuevo.")
                return render.insertar_profesor(datos, errores, DOMINIO_CORREO, TALLERES)  # type: ignore

            profesor[0]["foto"] = FOTO_DEFAULT
            logger.info("Profesor registrado por coordinación: %s - Taller: %s", datos["matricula"], datos["taller"])
            return render.profesor_insertado(profesor)  # type: ignore
        except Exception as error:
            logger.error("ERROR 507: %s", error)
            print(f"ERROR 507: {str(error)}")
            return render.insertar_profesor(datos, ["Ocurrió un error, intente de nuevo."], DOMINIO_CORREO, TALLERES)  # type: ignore
        