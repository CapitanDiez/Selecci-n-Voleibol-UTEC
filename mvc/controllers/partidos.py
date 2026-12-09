import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_jugadores import ModelJugadores
from mvc.models.model_partidos import ModelPartidos, limiteDisponibilidad, MAXIMO_CONVOCADOS
from mvc.models.model_base import hoy, aFecha, fechaCorta

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

# El capitán solo ve resultados y registra la disponibilidad (RF-20)
ROLES = ["entrenador", "capitan"]


class Partidos:
    """Partidos y torneos: competencias, resultados, convocatoria y disponibilidad (RF-07, RF-08, RF-09, RF-16, RF-17)."""

    def GET(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        filtros = web.input(rama="varonil")
        rama: str = filtros.rama
        vista: dict[str, Any] = {"competencias": [], "resultados": [], "disponibilidad": None}

        try:
            model_partidos = ModelPartidos()
            competencias = model_partidos.obtenerCompetencias()
            partidos = []
            for p in model_partidos.obtenerPartidos():
                if p["rama"] == rama:
                    partidos.append(p)
            jugadores = ModelJugadores().obtenerActivos(rama)
            ids_rama = []
            for j in jugadores:
                ids_rama.append(j["id"])
            convocatorias = model_partidos.obtenerConvocatorias()

            nombres_competencia: dict[int, dict[str, Any]] = {}
            for c in competencias:
                nombres_competencia[c["id"]] = c

            # Tarjetas de cada competencia
            for c in competencias:
                inicio = aFecha(c["fecha_inicio"])
                fin = aFecha(c["fecha_fin"])
                if inicio is not None and hoy() < inicio:
                    estado = "Próximamente"
                elif fin is not None and hoy() > fin:
                    estado = "Terminada"
                else:
                    estado = "En curso"
                ganados = 0
                perdidos = 0
                proximo = ""
                for p in reversed(partidos):
                    if p["competencia_id"] == c["id"]:
                        if p["resultado"] == "ganado":
                            ganados = ganados + 1
                        elif p["resultado"] == "perdido":
                            perdidos = perdidos + 1
                        elif proximo == "" and aFecha(p["fecha"]) is not None and aFecha(p["fecha"]) >= hoy():  # type: ignore
                            proximo = f"Próximo: {fechaCorta(p['fecha'])} vs {p['rival']}"
                convocados = 0
                for cv in convocatorias:
                    if cv["competencia_id"] == c["id"] and cv["jugador_id"] in ids_rama:
                        convocados = convocados + 1
                vista["competencias"].append({
                    "nombre": c["nombre"].upper(),
                    "tipo": c["tipo"],
                    "fechas": f"{fechaCorta(c['fecha_inicio'])} al {fechaCorta(c['fecha_fin'])}",
                    "estado": estado,
                    "ganados": ganados,
                    "perdidos": perdidos,
                    "proximo": proximo,
                    "convocados": convocados,
                    "maximo": MAXIMO_CONVOCADOS,
                    "porcentaje": round(convocados * 100 / MAXIMO_CONVOCADOS),
                    "id_hash": model_partidos.generarHash(c["id"]),
                })

            # Tabla de partidos de la rama
            for p in partidos:
                competencia = nombres_competencia.get(p["competencia_id"]) if p["competencia_id"] else None
                vista["resultados"].append({
                    "fecha": fechaCorta(p["fecha"]),
                    "competencia": competencia["tipo"].capitalize() if competencia else "Amistoso",
                    "rival": p["rival"],
                    "sets": p["sets"] or "—",
                    "resultado": (p["resultado"] or "programado").capitalize(),
                })

            # RF-16: disponibilidad para el siguiente partido de liga de la rama
            siguiente = None
            for p in reversed(partidos):
                competencia = nombres_competencia.get(p["competencia_id"]) if p["competencia_id"] else None
                fecha = aFecha(p["fecha"])
                if siguiente is None and p["resultado"] is None and competencia and competencia["tipo"] == "liga" and fecha is not None and fecha >= hoy():
                    siguiente = p
            if siguiente is not None:
                respuestas: dict[int, bool] = {}
                for d in model_partidos.obtenerDisponibilidad():
                    if d["partido_id"] == siguiente["id"]:
                        respuestas[d["jugador_id"]] = d["puede_asistir"]
                lista = []
                confirmados = 0
                for j in jugadores:
                    if j["id"] in respuestas:
                        respuesta = "Puede" if respuestas[j["id"]] else "No puede"
                        if respuestas[j["id"]]:
                            confirmados = confirmados + 1
                    else:
                        respuesta = "Sin respuesta"
                    lista.append({"nombre": j["nombre"], "respuesta": respuesta})
                limite = limiteDisponibilidad(aFecha(siguiente["fecha"]))  # type: ignore
                vista["disponibilidad"] = {
                    "titulo": fechaCorta(siguiente["fecha"]).upper(),
                    "partido": f"{nombres_competencia[siguiente['competencia_id']]['nombre']} vs {siguiente['rival']}",
                    "jugadores": lista,
                    "confirmados": confirmados,
                    "total": len(jugadores),
                    "porcentaje": round(confirmados * 100 / len(jugadores)) if len(jugadores) > 0 else 0,
                    "limite": fechaCorta(limite.isoformat()),
                    "abierta": hoy() <= limite,
                    "id_hash": model_partidos.generarHash(siguiente["id"]),
                }
        except Exception as error:
            logger.error("ERROR 541: %s", error)
            print(f"ERROR 541: {str(error)}")

        return render.partidos(vista, rama)  # type: ignore
