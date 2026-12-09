import web
import logging
from datetime import timedelta
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_entrenamientos import (
    ModelEntrenamientos,
    HORARIO_FIJO,
    DIA_EXTRA,
    HORA_EXTRA_INICIO,
    HORA_EXTRA_FIN,
)
from mvc.models.model_asistencias import ModelAsistencias
from mvc.models.model_base import hoy, lunesDeSemana, aFecha, fechaConDia, fechaCorta, hora, DIAS

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

# RF-20: solo el entrenador programa entrenamientos
ROLES = ["entrenador"]


def mostrarEntrenamientos(rama: str, mensaje: str, errores: list[str], datos: dict[str, str]):
    """Arma la pantalla de Entrenamientos (la usan Entrenamientos y CancelarEntrenamiento)."""
    filas: list[dict[str, Any]] = []
    extras_sabado: list[dict[str, Any]] = []
    titulo_semana = ""
    titulo_sabado = ""
    horario: list[dict[str, str]] = []
    try:
        model_entrenamientos = ModelEntrenamientos()
        lunes = lunesDeSemana(hoy())
        domingo = lunes + timedelta(days=6)
        sabado = lunes + timedelta(days=DIA_EXTRA)

        # RF-15: crea los entrenamientos fijos de la semana si todavía no existen
        model_entrenamientos.generarSemana(lunes)

        # Tarjetas del horario fijo semanal (lunes a viernes)
        for dia in range(5):
            texto = "Sin entrenamiento"
            for clase in HORARIO_FIJO:
                if clase["dia"] == dia:
                    texto = f"{clase['inicio']} – {clase['fin']}"
            horario.append({"dia": DIAS[dia].upper(), "texto": texto})

        titulo_semana = f"{fechaCorta(lunes.isoformat())} al {fechaCorta(domingo.isoformat())}"
        titulo_sabado = fechaConDia(sabado.isoformat())

        entrenamientos = model_entrenamientos.obtenerEntrenamientos(lunes.isoformat(), domingo.isoformat())
        asistencias = ModelAsistencias().obtenerAsistencias()
        con_asistencia = []
        for asistencia in asistencias:
            con_asistencia.append(asistencia["entrenamiento_id"])

        for e in entrenamientos:
            # RF-09: filtro por rama
            if rama != "todas" and e["rama"] != rama:
                continue
            fecha = aFecha(e["fecha"])
            if e["estado"] == "cancelado":
                estado = "Cancelado"
            elif e["id"] in con_asistencia:
                estado = "Con asistencia"
            elif fecha == hoy():
                estado = "Hoy"
            elif fecha is not None and fecha < hoy():
                estado = "Sin pase de lista"
            else:
                estado = "Programado"
            fila = {
                "dia": fechaConDia(e["fecha"]),
                "horario": f"{hora(e['hora_inicio'])} – {hora(e['hora_fin'])}",
                "rama": e["rama"].capitalize(),
                "tipo": e["tipo"].capitalize(),
                "estado": estado,
                "rama_valor": e["rama"],
                "id_hash": model_entrenamientos.generarHash(e["id"]),
                # Fijos y extras se pueden cancelar mientras no tengan pase de lista
                "se_puede_cancelar": estado in ["Programado", "Hoy", "Sin pase de lista"],
            }
            filas.append(fila)
            if e["tipo"] == "extra" and fecha == sabado:
                extras_sabado.append(fila)
    except Exception as error:
        logger.error("ERROR 511: %s", error)
        print(f"ERROR 511: {str(error)}")

    return render.entrenamientos(
        horario, titulo_sabado, extras_sabado, filas, titulo_semana, rama, mensaje, errores, datos
    )  # type: ignore


class Entrenamientos:
    """RF-04 (entrenamiento extra) y RF-15 (horario fijo de la semana)."""

    def GET(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        filtros = web.input(rama="todas")
        return mostrarEntrenamientos(filtros.rama, "", [], {})

    def POST(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        formulario = web.input(fecha="", rama="")
        datos = {
            "fecha": formulario.fecha.strip(),
            "hora_inicio": HORA_EXTRA_INICIO,
            "hora_fin": HORA_EXTRA_FIN,
            "rama": formulario.rama.strip(),
        }
        errores: list[str] = []

        try:
            fecha = aFecha(datos["fecha"])
            if fecha is None or datos["rama"] == "":
                errores.append("Completa todos los campos marcados con *.")
            elif fecha.weekday() != DIA_EXTRA:
                errores.append("Los entrenamientos extra solo se programan los sábados.")
            elif fecha < hoy():
                errores.append("No se puede programar un entrenamiento en una fecha que ya pasó.")

            ramas = [datos["rama"]]
            if datos["rama"] == "ambas":
                ramas = ["femenil", "varonil"]

            model_entrenamientos = ModelEntrenamientos()

            # RF-04: no se puede empalmar con otro entrenamiento de la misma rama
            if errores == []:
                for rama in ramas:
                    if model_entrenamientos.hayEmpalme(datos["fecha"], datos["hora_inicio"], datos["hora_fin"], rama):
                        errores.append(f"Se empalma con otro entrenamiento de la rama {rama} ese día.")

            if errores != []:
                return mostrarEntrenamientos("todas", "", errores, datos)

            for rama in ramas:
                model_entrenamientos.insertarEntrenamiento(datos["fecha"], datos["hora_inicio"], datos["hora_fin"], rama, "extra")
            logger.info("Entrenamiento extra creado: %s %s (%s)", datos["fecha"], datos["hora_inicio"], datos["rama"])
            return mostrarEntrenamientos("todas", "Entrenamiento extra creado y habilitado para el pase de lista.", [], {})
        except Exception as error:
            logger.error("ERROR 512: %s", error)
            print(f"ERROR 512: {str(error)}")
            return mostrarEntrenamientos("todas", "", ["Ocurrió un error, intente de nuevo."], datos)
