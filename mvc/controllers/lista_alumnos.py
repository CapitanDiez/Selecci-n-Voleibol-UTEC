import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_alumnos import ModelAlumnos
from mvc.models.model_asistencias import resumenAlumno

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})


class ListaAlumnos:
    """Lista de alumnos: RF-06, RF-09, RF-13 y botones de RF-12."""

    def GET(self):
        if not AuthUsers().sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore

        filtros = web.input(rama="femenil", estado="todos", buscar="")

        lista: list[dict[str, Any]] = []
        datos: dict[str, int] = {"total": 0, "activos": 0, "activos_rama": 0, "promedio": 0, "posibles_bajas": 0}

        try:
            model_alumnos = ModelAlumnos()
            alumnos = model_alumnos.obtenerAlumnos()
            asistencias = model_alumnos.obtenerAsistencias()

            suma_porcentajes = 0
            datos["total"] = len(alumnos)

            for alumno in alumnos:
                registros = []
                for asistencia in asistencias:
                    if asistencia["jugador_id"] == alumno["id"]:
                        registros.append(asistencia)

                resumen = resumenAlumno(registros)
                porcentaje = resumen["porcentaje"]
                alumno["porcentaje"] = porcentaje
                alumno["cumple_asistencia"] = resumen["cumple_asistencia"]

                if alumno["estado"] == "baja":
                    alumno["situacion"] = "baja"
                elif resumen["posible_baja"]:
                    alumno["situacion"] = "posible baja"
                    datos["posibles_bajas"] = datos["posibles_bajas"] + 1
                else:
                    alumno["situacion"] = "activo"

                if alumno["estado"] == "activo":
                    datos["activos"] = datos["activos"] + 1
                    suma_porcentajes = suma_porcentajes + porcentaje
                    if alumno["rama"] == filtros.rama:
                        datos["activos_rama"] = datos["activos_rama"] + 1

                alumno["id_hash"] = model_alumnos.generarHash(alumno["id"])

            if datos["activos"] > 0:
                datos["promedio"] = round(suma_porcentajes / datos["activos"])

            texto = filtros.buscar.strip().lower()
            for alumno in alumnos:
                if alumno["rama"] != filtros.rama:
                    continue
                if filtros.estado == "activos" and alumno["situacion"] != "activo":
                    continue
                if filtros.estado == "posible_baja" and alumno["situacion"] != "posible baja":
                    continue
                if filtros.estado == "baja" and alumno["situacion"] != "baja":
                    continue
                if texto != "" and texto not in alumno["nombre"].lower() and texto not in alumno["matricula"]:
                    continue
                lista.append(alumno)
        except Exception as error:
            logger.error("ERROR 503: %s", error)
            print(f"ERROR 503: {str(error)}")

        return render.lista_alumnos(lista, datos, filtros)  # type: ignore
    