import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_alumnos import ModelAlumnos
from mvc.models.model_asistencias import ModelAsistencias
from mvc.models.model_fotos import FOTO_DEFAULT

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

ROLES = ["entrenador", "capitan", "coordinacion"]


class ListaAlumnos:
    """Plantilla de alumnos con filtros por rama, estado y búsqueda."""

    def GET(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        parametros = web.input(rama="todas", estado="todos", buscar="")
        rama = str(parametros.rama).strip().lower()
        estado = str(parametros.estado).strip().lower()
        buscar = str(parametros.buscar).strip()

        if rama not in ["todas", "femenil", "varonil"]:
            rama = "todas"
        if estado not in ["todos", "activos", "posible_baja", "baja"]:
            estado = "todos"

        filtros = web.storage(rama=rama, estado=estado, buscar=buscar)

        try:
            model_alumnos = ModelAlumnos()
            model_asistencias = ModelAsistencias()

            todos = model_alumnos.obtenerAlumnos()
            rama_consulta = "" if rama == "todas" else rama
            estado_consulta = "" if estado == "posible_baja" else estado
            filtrados = model_alumnos.obtenerAlumnos(rama=rama_consulta, estado=estado_consulta, buscar=buscar)

            lista: list[dict[str, Any]] = []
            posibles_bajas = 0
            suma_porcentaje = 0

            for alumno in todos:
                porcentaje = model_asistencias.calcularPorcentaje(alumno["id"])
                if alumno.get("estado") == "activo" and porcentaje < 80:
                    posibles_bajas += 1

            for alumno in filtrados:
                porcentaje = model_asistencias.calcularPorcentaje(alumno["id"])
                estado_actual = alumno.get("estado", "activo")
                if estado_actual == "baja":
                    situacion = "baja"
                elif porcentaje < 80:
                    situacion = "posible baja"
                else:
                    situacion = "activo"

                if estado == "posible_baja" and situacion != "posible baja":
                    continue

                item = dict(alumno)
                item["id_hash"] = model_alumnos.generarHash(alumno["id"])
                item["foto"] = alumno.get("foto") or FOTO_DEFAULT
                item["porcentaje"] = porcentaje
                item["cumple_asistencia"] = porcentaje >= 80
                item["situacion"] = situacion
                lista.append(item)
                suma_porcentaje += porcentaje

            activos_total = len([a for a in todos if a.get("estado") == "activo"])
            activos_rama = len([a for a in todos if a.get("estado") == "activo" and (rama == "todas" or a.get("rama") == rama)])
            promedio = round(suma_porcentaje / len(lista)) if lista != [] else 0

            datos = {
                "total": len(todos),
                "activos": activos_total,
                "activos_rama": activos_rama,
                "promedio": promedio,
                "posibles_bajas": posibles_bajas,
            }

            return render.lista_alumnos(lista, datos, filtros)  # type: ignore
        except Exception as error:
            logger.error("ERROR 503: %s", error)
            print(f"ERROR 503: {str(error)}")
            datos_vacios = {"total": 0, "activos": 0, "activos_rama": 0, "promedio": 0, "posibles_bajas": 0}
            return render.lista_alumnos([], datos_vacios, filtros)  # type: ignore
        