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

# 1. Primero se definen y registran las rutas cifradas en web.config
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
    "lista_jugadores": cifrar_ruta("lista_jugadores"),
    "insertar_jugador": cifrar_ruta("insertar_jugador"),
    "editar_jugador": cifrar_ruta("editar_jugador"),
    "cambiar_estado_jugador": cifrar_ruta("cambiar_estado_jugador"),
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

# 2. Después se importan los controladores (ya encuentran web.config.ruta)
from mvc.controllers.login import Login
from mvc.controllers.cerrar_sesion import CerrarSesion
from mvc.controllers.index import Index
from mvc.controllers.lista_jugadores import ListaJugadores
from mvc.controllers.insertar_jugador import InsertarJugador
from mvc.controllers.editar_jugador import EditarJugador
from mvc.controllers.cambiar_estado_jugador import CambiarEstadoJugador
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
    RUTAS["lista_jugadores"], "ListaJugadores",
    RUTAS["insertar_jugador"], "InsertarJugador",
    f"{RUTAS['editar_jugador']}/(.*)", "EditarJugador",
    f"{RUTAS['cambiar_estado_jugador']}/(.*)", "CambiarEstadoJugador",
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

# Sesión de web.py (RTT05). Se guarda en web.config.sesion para usarla en todos los controladores
sesion = web.session.Session(
    app,
    web.session.DiskStore("sesiones"),
    initializer={"token": "", "email": "", "nombre": "", "rol": ""},
)
web.config.sesion = sesion

if __name__ == "__main__":
    app.run()
    