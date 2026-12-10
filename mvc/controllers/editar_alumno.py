import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_alumnos import ModelAlumnos
from mvc.models.model_fotos import ModelFotos
from mvc.controllers.insertar_alumno import CARRERAS, POSICIONES, validarAlumno

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

OBLIGATORIOS: list[str] = ["nombre", "matricula", "correo", "edad", "cuatrimestre", "carrera", "rama", "posicion", "numero_playera"]
CAMPOS: list[str] = OBLIGATORIOS + ["telefono"]

ROLES = ["entrenador"]


class EditarAlumno:
    """Editar alumno: corrige los datos de un alumno ya registrado (RF-02 y RF-11)."""

    def GET(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        datos: dict[str, Any] = {}
        try:
            alumno = ModelAlumnos().buscarAlumno(id_hash)
            if alumno != []:
                for campo in CAMPOS + ["foto", "estado"]:
                    valor = alumno[0].get(campo)
                    datos[campo] = "" if valor is None else str(valor)
        except Exception as error:
            logger.error("ERROR 581: %s", error)
            print(f"ERROR 581: {str(error)}")
            datos = {}

        return render.editar_alumno(datos, [], CARRERAS, POSICIONES, id_hash)  # type: ignore

    def POST(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        formulario = web.input(foto={})
        datos: dict[str, Any] = {}
        for campo in CAMPOS:
            datos[campo] = str(formulario.get(campo, "")).strip()

        errores: list[str] = []

        try:
            model_alumnos = ModelAlumnos()
            model_fotos = ModelFotos()

            alumno = model_alumnos.buscarAlumno(id_hash)
            if alumno == []:
                return render.editar_alumno({}, [], CARRERAS, POSICIONES, id_hash)  # type: ignore
            datos["foto"] = alumno[0].get("foto") or "default.png"
            datos["estado"] = alumno[0]["estado"]

            errores = validarAlumno(datos, model_alumnos, OBLIGATORIOS, alumno[0]["id"])

            archivo = formulario.foto
            hay_foto = hasattr(archivo, "filename") and archivo.filename != ""
            if hay_foto and not model_fotos.extensionValida(archivo.filename):
                errores.append("La foto debe ser .jpg, .jpeg, .png o .webp.")

            if errores != []:
                return render.editar_alumno(datos, errores, CARRERAS, POSICIONES, id_hash)  # type: ignore

            registro: dict[str, Any] = {
                "nombre": datos["nombre"],
                "matricula": datos["matricula"],
                "correo": datos["correo"],
                "telefono": datos["telefono"] if datos["telefono"] != "" else None,
                "edad": int(datos["edad"]),
                "cuatrimestre": int(datos["cuatrimestre"]),
                "carrera": datos["carrera"],
                "rama": datos["rama"],
                "posicion": datos["posicion"],
                "numero_playera": int(datos["numero_playera"]),
            }

            foto_anterior = datos["foto"]
            if hay_foto:
                nombre_foto = model_fotos.guardarFoto(archivo)
                if nombre_foto is None:
                    errores.append("No se pudo guardar la foto.")
                    return render.editar_alumno(datos, errores, CARRERAS, POSICIONES, id_hash)  # type: ignore
                registro["foto"] = nombre_foto

            actualizado = model_alumnos.actualizarAlumno(id_hash, registro)
            if actualizado == []:
                if hay_foto:
                    model_fotos.borrarFoto(registro["foto"])
                errores.append("No se pudo guardar los cambios, intente de nuevo.")
                return render.editar_alumno(datos, errores, CARRERAS, POSICIONES, id_hash)  # type: ignore

            if hay_foto:
                model_fotos.borrarFoto(foto_anterior)

            logger.info("Alumno editado: %s", datos["matricula"])
            return render.alumno_editado(actualizado)  # type: ignore
        except Exception as error:
            logger.error("ERROR 582: %s", error)
            print(f"ERROR 582: {str(error)}")
            errores.append("Ocurrió un error, intente de nuevo.")
            return render.editar_alumno(datos, errores, CARRERAS, POSICIONES, id_hash)  # type: ignore
        