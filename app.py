import web
import logging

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

logging.basicConfig(
    filename="aplicacion.log",
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    encoding="utf-8",
)

web.config.debug = False

urls = (
    '/login', 'Login',
    '/cerrar_sesion', 'CerrarSesion',
    '/', 'Index',
    '/lista_jugadores', 'ListaJugadores',
    '/insertar_jugador', 'InsertarJugador',
    '/editar_jugador/(.*)', 'EditarJugador',
    '/cambiar_estado_jugador/(.*)', 'CambiarEstadoJugador',
    '/entrenamientos', 'Entrenamientos',
    '/cancelar_entrenamiento/(.*)', 'CancelarEntrenamiento',
    '/pase_lista', 'PaseLista',
    '/historial_asistencias', 'HistorialAsistencias',
    '/partidos', 'Partidos',
    '/registrar_competencia', 'RegistrarCompetencia',
    '/registrar_partido', 'RegistrarPartido',
    '/disponibilidad/(.*)', 'Disponibilidad',
    '/convocatoria/(.*)', 'Convocatoria',
    '/editar_competencia/(.*)', 'EditarCompetencia',
    '/reportes', 'Reportes',
    '/perfil', 'Perfil',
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