import web
import logging
import hmac
import hashlib

logging.basicConfig(
    filename="aplicacion.log",
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    encoding="utf-8",
)

web.config.debug = False

CLAVE_RUTAS = b"utec_voleibol_rutas_seguras_2026"

def cifrar_ruta(nombre):
    if nombre == "/":
        return "/"
    token = hmac.new(CLAVE_RUTAS, nombre.encode("utf-8"), hashlib.sha256).hexdigest()[:16]
    return f"/{token}"

RUTAS = {
    "login": cifrar_ruta("login"),
    "cerrar_sesion": cifrar_ruta("cerrar_sesion"),
    "index": "/",
    "lista_alumnos": cifrar_ruta("lista_alumnos"),
    "insertar_alumno": cifrar_ruta("insertar_alumno"),
    "editar_alumno": cifrar_ruta("editar_alumno"),
    "cambiar_estado_alumno": cifrar_ruta("cambiar_estado_alumno"),
    "lista_profesores": cifrar_ruta("lista_profesores"),
    "insertar_profesor": cifrar_ruta("insertar_profesor"),
    "editar_profesor": cifrar_ruta("editar_profesor"),
    "cambiar_estado_profesor": cifrar_ruta("cambiar_estado_profesor"),
    "entrenamientos": cifrar_ruta("entrenamientos"),
    "cancelar_entrenamiento": cifrar_ruta("cancelar_entrenamiento"),
    "pase_lista": cifrar_ruta("pase_lista"),
    "historial_asistencias": cifrar_ruta("historial_asistencias"),
    "partidos": cifrar_ruta("partidos"),
    "registrar_competencia": cifrar_ruta("registrar_competencia"),
    "registrar_partido": cifrar_ruta("registrar_partido"),
    "disponibilidad": cifrar_ruta("disponibilidad"),
    "convocatoria": cifrar_ruta("convocatoria"),
    "editar_competencia": cifrar_ruta("editar_competencia"),
    "reportes": cifrar_ruta("reportes"),
    "perfil": cifrar_ruta("perfil"),
}

def ruta(nombre, param=""):
    base = RUTAS.get(nombre, "/")
    return f"{base}/{param}" if param != "" else base

web.config.ruta = ruta
web.template.Template.globals["ruta"] = ruta

from mvc.controllers.login import Login
from mvc.controllers.cerrar_sesion import CerrarSesion
from mvc.controllers.index import Index
from mvc.controllers.lista_alumnos import ListaAlumnos
from mvc.controllers.insertar_alumno import InsertarAlumno
from mvc.controllers.editar_alumno import EditarAlumno
from mvc.controllers.cambiar_estado_alumno import CambiarEstadoAlumno
from mvc.controllers.lista_profesores import ListaProfesores
from mvc.controllers.insertar_profesor import InsertarProfesor
from mvc.controllers.editar_profesor import EditarProfesor
from mvc.controllers.cambiar_estado_profesor import CambiarEstadoProfesor
from mvc.controllers.entrenamientos import Entrenamientos
from mvc.controllers.cancelar_entrenamiento import CancelarEntrenamiento
from mvc.controllers.pase_lista import PaseLista
from mvc.controllers.historial_asistencias import HistorialAsistencias
from mvc.controllers.partidos import Partidos
from mvc.controllers.registrar_competencia import RegistrarCompetencia
from mvc.controllers.registrar_partido import RegistrarPartido
from mvc.controllers.disponibilidad import Disponibilidad
from mvc.controllers.convocatoria import Convocatoria
from mvc.controllers.editar_competencia import EditarCompetencia
from mvc.controllers.reportes import Reportes
from mvc.controllers.perfil import Perfil

urls = (
    RUTAS["login"], "Login",
    RUTAS["cerrar_sesion"], "CerrarSesion",
    "/", "Index",
    RUTAS["lista_alumnos"], "ListaAlumnos",
    RUTAS["insertar_alumno"], "InsertarAlumno",
    f"{RUTAS['editar_alumno']}/(.*)", "EditarAlumno",
    f"{RUTAS['cambiar_estado_alumno']}/(.*)", "CambiarEstadoAlumno",
    RUTAS["lista_profesores"], "ListaProfesores",
    RUTAS["insertar_profesor"], "InsertarProfesor",
    f"{RUTAS['editar_profesor']}/(.*)", "EditarProfesor",
    f"{RUTAS['cambiar_estado_profesor']}/(.*)", "CambiarEstadoProfesor",
    RUTAS["entrenamientos"], "Entrenamientos",
    f"{RUTAS['cancelar_entrenamiento']}/(.*)", "CancelarEntrenamiento",
    RUTAS["pase_lista"], "PaseLista",
    RUTAS["historial_asistencias"], "HistorialAsistencias",
    RUTAS["partidos"], "Partidos",
    RUTAS["registrar_competencia"], "RegistrarCompetencia",
    RUTAS["registrar_partido"], "RegistrarPartido",
    f"{RUTAS['disponibilidad']}/(.*)", "Disponibilidad",
    f"{RUTAS['convocatoria']}/(.*)", "Convocatoria",
    f"{RUTAS['editar_competencia']}/(.*)", "EditarCompetencia",
    RUTAS["reportes"], "Reportes",
    RUTAS["perfil"], "Perfil",
)

app = web.application(urls, globals())

sesion = web.session.Session(
    app,
    web.session.DiskStore("sesiones"),
    initializer={"token": "", "email": "", "nombre": "", "rol": ""},
)
web.config.sesion = sesion

if __name__ == "__main__":
    app.run()
    