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

CARRERAS: list[str] = [
    "Ambiental y sustentabilidad",
    "Contaduría",
    "Criminalística y Ciencias Forenses",
    "Diseño Digital",
    "Negocios y Mercadotecnia",
    "Enfermería",
    "Energía y Desarrollo Sostenible",
    "Mecatrónica",
    "Industrial",
    "Nanotecnología",
    "Médico Cirujano",
    "Partería y Salud Reproductiva",
    "Tecnologías de la Información",
    "Terapia Física",
]

POSICIONES: list[tuple[str, str]] = [
    ("colocador", "Colocador(a)"),
    ("opuesto", "Opuesto(a)"),
    ("central", "Central"),
    ("receptor", "Receptor(a)"),
    ("libero", "Líbero"),
]

TURNOS: list[tuple[str, str]] = [
    ("matutino", "Matutino"),
    ("vespertino", "Vespertino"),
]

PERIODOS: list[str] = [
    "SEP-DIC",
    "ENE-ABR",
    "MAY-AGO",
]

OBLIGATORIOS: list[str] = [
    "nombre",
    "primer_apellido",
    "segundo_apellido",
    "matricula",
    "correo",
    "edad",
    "cuatrimestre",
    "carrera",
    "turno",
    "periodo",
    "anio",
]

ROLES = ["coordinacion"]


def validarAlumno(datos: dict[str, Any], model_alumnos: ModelAlumnos, obligatorios: list[str], excluir_id: int | None = None) -> list[str]:
    """RF-02 y RF-11: revisa los datos del formulario. La usan Agregar y Editar alumno.
    excluir_id es el id del alumno que se edita, para no compararlo consigo mismo."""
    errores: list[str] = []

    for campo in obligatorios:
        if datos.get(campo, "") == "":
            errores.append("Completa todos los campos marcados con *.")
            break

    if datos["matricula"] != "" and (not datos["matricula"].isdigit() or len(datos["matricula"]) != 10):
        errores.append("La matrícula debe tener 10 dígitos.")
    if datos["correo"] != "" and ("@" not in datos["correo"] or "." not in datos["correo"].split("@")[-1]):
        errores.append("El correo no es válido.")
    if datos["telefono"] != "" and (not datos["telefono"].isdigit() or len(datos["telefono"]) != 10):
        errores.append("El teléfono debe tener 10 dígitos.")
    if datos["edad"] != "" and (not datos["edad"].isdigit() or not 15 <= int(datos["edad"]) <= 60):
        errores.append("La edad debe estar entre 15 y 60 años.")
    if datos["cuatrimestre"] != "" and (not datos["cuatrimestre"].isdigit() or not 1 <= int(datos["cuatrimestre"]) <= 11):
        errores.append("El cuatrimestre debe estar entre 1 y 11.")
    if datos["carrera"] != "" and datos["carrera"] not in CARRERAS:
        errores.append("Selecciona una carrera de la lista.")

    if "turno" in obligatorios and datos.get("turno", "") != "" and datos["turno"] not in [valor for valor, texto in TURNOS]:
        errores.append("Selecciona un turno válido.")
    if "periodo" in obligatorios and datos.get("periodo", "") != "" and datos["periodo"] not in PERIODOS:
        errores.append("Selecciona un periodo válido.")
    if "anio" in obligatorios and datos.get("anio", "") != "" and (not datos["anio"].isdigit() or len(datos["anio"]) != 4):
        errores.append("El año debe tener exactamente 4 dígitos (ej. 2026).")

    if "rama" in obligatorios and datos.get("rama", "") != "" and datos["rama"] not in ["femenil", "varonil"]:
        errores.append("Selecciona una rama válida.")
    if "posicion" in obligatorios and datos.get("posicion", "") != "" and datos["posicion"] not in [valor for valor, texto in POSICIONES]:
        errores.append("Selecciona una posición de la lista.")
    if "numero_playera" in obligatorios and datos.get("numero_playera", "") != "" and (not datos["numero_playera"].isdigit() or not 0 <= int(datos["numero_playera"]) <= 99):
        errores.append("El número de playera debe estar entre 0 y 99.")

    if datos["matricula"] != "" and model_alumnos.existeMatricula(datos["matricula"], excluir_id):
        errores.append(f"La matrícula {datos['matricula']} ya está registrada.")
    if "rama" in obligatorios and datos.get("rama", "") != "" and datos.get("numero_playera", "").isdigit():
        if model_alumnos.existeNumero(datos["rama"], int(datos["numero_playera"]), excluir_id):
            errores.append(f"El número {datos['numero_playera']} ya lo usa otro alumno de la rama {datos['rama']}.")

    return errores


class InsertarAlumno:
    """Agregar alumno: RF-02 (validación) y RF-11 (guardar). Exclusivo de coordinación."""

    def GET(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        return render.insertar_alumno({}, [], CARRERAS, TURNOS, PERIODOS)  # type: ignore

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

        if datos["matricula"] != "":
            datos["correo"] = f"{datos['matricula']}{DOMINIO_CORREO}"

        errores: list[str] = []

        try:
            model_alumnos = ModelAlumnos()

            errores = validarAlumno(datos, model_alumnos, OBLIGATORIOS)

            if errores != []:
                return render.insertar_alumno(datos, errores, CARRERAS, TURNOS, PERIODOS)  # type: ignore

            datos["foto"] = FOTO_DEFAULT
            if datos["telefono"] == "":
                datos["telefono"] = None
            datos["edad"] = int(datos["edad"])
            datos["cuatrimestre"] = int(datos["cuatrimestre"])
            datos["anio"] = int(datos["anio"])

            registro = dict(datos)
            registro["nombre"] = f"{datos['nombre']} {datos['primer_apellido']} {datos['segundo_apellido']}".strip()
            del registro["primer_apellido"]
            del registro["segundo_apellido"]

            alumno = model_alumnos.insertarAlumno(registro)
            if alumno == []:
                errores.append("No se pudo guardar el alumno, intente de nuevo.")
                return render.insertar_alumno(datos, errores, CARRERAS, TURNOS, PERIODOS)  # type: ignore

            logger.info("Alumno registrado por coordinación: %s", datos["matricula"])
            return render.alumno_insertado(alumno)  # type: ignore
        except Exception as error:
            logger.error("ERROR 504: %s", error)
            print(f"ERROR 504: {str(error)}")
            errores.append("Ocurrió un error, intente de nuevo.")
            return render.insertar_alumno(datos, errores, CARRERAS, TURNOS, PERIODOS)  # type: ignore
        