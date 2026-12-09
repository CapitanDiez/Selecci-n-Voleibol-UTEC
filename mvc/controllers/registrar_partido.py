import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_partidos import ModelPartidos, calcularResultado
from mvc.models.model_base import aFecha, hoy

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

ROLES = ["entrenador"]


def opcionesCompetencias() -> list[dict[str, str]]:
    """Competencias para el <select>, con su id firmado."""
    model_partidos = ModelPartidos()
    opciones = []
    for c in model_partidos.obtenerCompetencias():
        opciones.append({"hash": model_partidos.generarHash(c["id"]), "texto": f"{c['nombre']} ({c['tipo']})"})
    return opciones


class RegistrarPartido:
    """RF-07: guardar un partido con sus sets y su resultado."""

    def GET(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        return render.registrar_partido({}, [], "", opcionesCompetencias())  # type: ignore

    def POST(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        formulario = web.input(rama="", competencia="", rival="", fecha="", sets="")
        datos = {
            "rama": formulario.rama.strip(),
            "competencia": formulario.competencia.strip(),
            "rival": formulario.rival.strip(),
            "fecha": formulario.fecha.strip(),
            "sets": formulario.sets.strip(),
        }
        errores: list[str] = []

        try:
            model_partidos = ModelPartidos()
            fecha = aFecha(datos["fecha"])
            if datos["rama"] not in ["femenil", "varonil"] or datos["rival"] == "" or fecha is None:
                errores.append("Completa todos los campos marcados con *.")

            # La competencia es opcional (un amistoso no tiene); si viene, se valida su firma
            competencia_id = None
            if datos["competencia"] != "":
                competencia_id = model_partidos.validarHash(datos["competencia"])
                if competencia_id is None:
                    errores.append("Competencia no válida.")

            # RF-07: el resultado se calcula con los sets (gana quien gane más sets)
            resultado, error_sets = calcularResultado(datos["sets"])
            if error_sets != "":
                errores.append(error_sets)
            if fecha is not None and fecha < hoy() and datos["sets"] == "":
                errores.append("Un partido que ya se jugó debe llevar los sets.")

            if errores != []:
                return render.registrar_partido(datos, errores, "", opcionesCompetencias())  # type: ignore

            registro: dict[str, Any] = {
                "competencia_id": competencia_id,
                "rama": datos["rama"],
                "rival": datos["rival"],
                "fecha": datos["fecha"],
                "sets": datos["sets"] if datos["sets"] != "" else None,
                "resultado": resultado,
            }
            partido = model_partidos.insertarPartido(registro)
            if partido == []:
                return render.registrar_partido(datos, ["No se pudo guardar el partido, intente de nuevo."], "", opcionesCompetencias())  # type: ignore

            logger.info("Partido registrado: vs %s (%s)", datos["rival"], resultado or "programado")
            texto = f"Partido vs {datos['rival']} guardado: {resultado}." if resultado else f"Partido vs {datos['rival']} programado."
            return render.registrar_partido({}, [], texto, opcionesCompetencias())  # type: ignore
        except Exception as error:
            logger.error("ERROR 543: %s", error)
            print(f"ERROR 543: {str(error)}")
            return render.registrar_partido(datos, ["Ocurrió un error, intente de nuevo."], "", opcionesCompetencias())  # type: ignore
