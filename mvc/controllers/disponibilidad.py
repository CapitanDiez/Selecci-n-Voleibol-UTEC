import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_jugadores import ModelJugadores
from mvc.models.model_partidos import ModelPartidos, limiteDisponibilidad
from mvc.models.model_base import hoy, aFecha, fechaLarga, fechaCorta

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

# RF-16 y RF-20: el capitán registra la disponibilidad (el entrenador también puede)
ROLES = ["capitan", "entrenador"]


def mostrarDisponibilidad(id_hash: str, mensaje: str, errores: list[str]):
    vista: dict[str, Any] = {"partido": None, "jugadores": [], "mensaje": mensaje, "errores": errores, "id_hash": id_hash}
    try:
        model_partidos = ModelPartidos()
        partido = model_partidos.buscarPartido(id_hash)
        if partido == []:
            return render.disponibilidad(vista)  # type: ignore
        p = partido[0]
        competencia = model_partidos.buscarCompetencia(model_partidos.generarHash(p["competencia_id"])) if p["competencia_id"] else []
        if competencia == [] or competencia[0]["tipo"] != "liga":
            vista["errores"] = ["La disponibilidad solo se registra para partidos de liga."]
            return render.disponibilidad(vista)  # type: ignore

        limite = limiteDisponibilidad(aFecha(p["fecha"]))  # type: ignore
        vista["partido"] = {
            "titulo": f"{competencia[0]['nombre']} vs {p['rival']}",
            "fecha": fechaLarga(p["fecha"]),
            "rama": p["rama"],
            "limite": fechaLarga(limite.isoformat()),
            "abierta": hoy() <= limite,
        }

        respuestas: dict[int, bool] = {}
        for d in model_partidos.obtenerDisponibilidad():
            if d["partido_id"] == p["id"]:
                respuestas[d["jugador_id"]] = d["puede_asistir"]

        for j in ModelJugadores().obtenerActivos(p["rama"]):
            valor = ""
            if j["id"] in respuestas:
                valor = "si" if respuestas[j["id"]] else "no"
            vista["jugadores"].append({"id": j["id"], "nombre": j["nombre"], "numero": j["numero_playera"], "valor": valor})
    except Exception as error:
        logger.error("ERROR 551: %s", error)
        print(f"ERROR 551: {str(error)}")
    return render.disponibilidad(vista)  # type: ignore


class Disponibilidad:
    """RF-16: disponibilidad para un partido de liga, con cambios hasta el sábado anterior."""

    def GET(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        return mostrarDisponibilidad(id_hash, "", [])

    def POST(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        formulario = web.input()
        try:
            model_partidos = ModelPartidos()
            partido = model_partidos.buscarPartido(id_hash)
            if partido == []:
                return mostrarDisponibilidad(id_hash, "", ["Partido no encontrado."])
            p = partido[0]

            # RF-16: solo se permiten cambios hasta el sábado anterior al partido
            limite = limiteDisponibilidad(aFecha(p["fecha"]))  # type: ignore
            if hoy() > limite:
                return mostrarDisponibilidad(id_hash, "", [f"Ya no se pueden hacer cambios: el límite era el {fechaCorta(limite.isoformat())}."])

            registros = []
            for j in ModelJugadores().obtenerActivos(p["rama"]):
                valor = formulario.get(f"puede_{j['id']}", "")
                if valor in ["si", "no"]:
                    registros.append({"partido_id": p["id"], "jugador_id": j["id"], "puede_asistir": valor == "si"})

            if not model_partidos.guardarDisponibilidad(p["id"], registros):
                return mostrarDisponibilidad(id_hash, "", ["No se pudo guardar la disponibilidad, intente de nuevo."])

            logger.info("Disponibilidad guardada: partido %s (%s respuestas)", p["id"], len(registros))
            return mostrarDisponibilidad(id_hash, "Disponibilidad guardada correctamente.", [])
        except Exception as error:
            logger.error("ERROR 552: %s", error)
            print(f"ERROR 552: {str(error)}")
            return mostrarDisponibilidad(id_hash, "", ["Ocurrió un error, intente de nuevo."])
