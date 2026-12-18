import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_alumnos import ModelAlumnos
from mvc.models.model_fotos import ModelFotos, FOTO_DEFAULT
from mvc.controllers.insertar_alumno import CARRERAS, POSICIONES, TURNOS, PERIODOS, DOMINIO_CORREO, validarAlumno

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

ROLES = ["entrenador", "coordinacion"]


def prepararDatos(alumno: dict[str, Any]) -> dict[str, str]:
    datos: dict[str, str] = {}
    for clave, valor in alumno.items():
        datos[clave] = "" if valor is None else str(valor)
    return datos


class EditarAlumno:
    """Editar alumno: accesible para entrenador y coordinación."""

    def GET(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        try:
            model_alumnos = ModelAlumnos()
            alumno = model_alumnos.buscarAlumno(id_hash)
            if alumno == []:
                return render.editar_alumno({}, [], CARRERAS, POSICIONES, TURNOS, PERIODOS, id_hash)  # type: ignore

            return render.editar_alumno(prepararDatos(alumno[0]), [], CARRERAS, POSICIONES, TURNOS, PERIODOS, id_hash)  # type: ignore
        except Exception as error:
            logger.error("ERROR 505: %s", error)
            print(f"ERROR 505: {str(error)}")
            return render.editar_alumno({}, ["Ocurrió un error al cargar el alumno."], CARRERAS, POSICIONES, TURNOS, PERIODOS, id_hash)  # type: ignore

    def POST(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        rol_actual = web.config.sesion.get("rol", "")
        model_alumnos = ModelAlumnos()
        alumno = model_alumnos.buscarAlumno(id_hash)
        if alumno == []:
            return render.editar_alumno({}, [], CARRERAS, POSICIONES, TURNOS, PERIODOS, id_hash)  # type: ignore

        actual = alumno[0]
        formulario = web.input(foto={})

        if rol_actual == "coordinacion":
            obligatorios = ["nombre", "primer_apellido", "segundo_apellido", "matricula", "correo", "edad", "cuatrimestre", "carrera", "turno", "periodo", "anio"]
            campos = obligatorios + ["telefono"]
        else:
            obligatorios = ["nombre", "primer_apellido", "matricula", "correo", "edad", "cuatrimestre", "carrera", "rama", "posicion", "numero_playera"]
            campos = obligatorios + ["segundo_apellido", "telefono", "turno", "periodo", "anio"]

        datos: dict[str, Any] = {}
        for campo in campos:
            datos[campo] = str(formulario.get(campo, "")).strip()

        if datos["matricula"] != "":
            datos["correo"] = f"{datos['matricula']}{DOMINIO_CORREO}"

        datos["nombre_solo"] = datos["nombre"]
        datos["foto"] = actual.get("foto") or FOTO_DEFAULT
        datos["estado"] = actual.get("estado", "activo")
        if rol_actual == "coordinacion":
            datos["rama"] = "" if actual.get("rama") is None else str(actual.get("rama"))
            datos["posicion"] = "" if actual.get("posicion") is None else str(actual.get("posicion"))
            datos["numero_playera"] = "" if actual.get("numero_playera") is None else str(actual.get("numero_playera"))

        try:
            model_fotos = ModelFotos()
            errores = validarAlumno(datos, model_alumnos, obligatorios, excluir_id=actual["id"])

            archivo = formulario.foto
            hay_foto = rol_actual == "entrenador" and hasattr(archivo, "filename") and archivo.filename != ""
            if hay_foto and not model_fotos.extensionValida(archivo.filename):
                errores.append("La foto debe ser .jpg, .jpeg, .png o .webp.")

            if errores != []:
                return render.editar_alumno(datos, errores, CARRERAS, POSICIONES, TURNOS, PERIODOS, id_hash)  # type: ignore

            foto_anterior = actual.get("foto") or FOTO_DEFAULT
            foto_nueva: str | None = None
            if hay_foto:
                foto_nueva = model_fotos.guardarFoto(archivo)
                if foto_nueva is None:
                    errores.append("No se pudo guardar la foto.")
                    return render.editar_alumno(datos, errores, CARRERAS, POSICIONES, TURNOS, PERIODOS, id_hash)  # type: ignore
                datos["foto"] = foto_nueva

            cambios: dict[str, Any] = {
                "nombre": f"{datos['nombre']} {datos['primer_apellido']} {datos.get('segundo_apellido', '')}".strip(),
                "matricula": datos["matricula"],
                "correo": datos["correo"],
                "telefono": None if datos["telefono"] == "" else datos["telefono"],
                "edad": int(datos["edad"]),
                "cuatrimestre": int(datos["cuatrimestre"]),
                "carrera": datos["carrera"],
                "foto": datos["foto"],
            }
            if datos.get("turno") and "turno" in actual:
                cambios["turno"] = datos["turno"]
            if datos.get("periodo") and "periodo" in actual:
                cambios["periodo"] = datos["periodo"]
            if datos.get("anio") and "anio" in actual:
                cambios["anio"] = int(datos["anio"])
            if rol_actual == "entrenador":
                cambios["rama"] = datos["rama"]
                cambios["posicion"] = datos["posicion"]
                cambios["numero_playera"] = int(datos["numero_playera"])

            guardado = model_alumnos.actualizarAlumno(id_hash, cambios)
            if guardado == []:
                if foto_nueva is not None:
                    model_fotos.borrarFoto(foto_nueva)
                errores.append("No se pudieron guardar los cambios, intente de nuevo.")
                return render.editar_alumno(datos, errores, CARRERAS, POSICIONES, TURNOS, PERIODOS, id_hash)  # type: ignore

            if foto_nueva is not None and foto_anterior != foto_nueva:
                model_fotos.borrarFoto(foto_anterior)

            logger.info("Alumno editado por %s: %s", rol_actual, datos["matricula"])
            return render.alumno_editado(guardado)  # type: ignore
        except Exception as error:
            logger.error("ERROR 506: %s", error)
            print(f"ERROR 506: {str(error)}")
            return render.editar_alumno(datos, ["Ocurrió un error, intente de nuevo."], CARRERAS, POSICIONES, TURNOS, PERIODOS, id_hash)  # type: ignore
        