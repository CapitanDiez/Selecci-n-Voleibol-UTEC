import web
import logging
from datetime import timedelta
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_entrenamientos import ModelEntrenamientos, HORARIO_FIJO
from mvc.models.model_asistencias import ModelAsistencias
from mvc.models.model_base import hoy, lunesDeSemana, aFecha, fechaConDia, hora, DIAS, MESES_LARGOS

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web})

# RF-20: solo el entrenador programa entrenamientos
ROLES = ["entrenador"]


def mostrarEntrenamientos(rama: str, mensaje: str, errores: list[str], datos: dict[str, str]):
    """Arma la pantalla de Entrenamientos (la usan Entrenamientos y CancelarEntrenamiento)."""
    filas: list[dict[str, Any]] = []
    titulo_semana = ""
    horario: list[dict[str, str]] = []
    try:
        model_entrenamientos = ModelEntrenamientos()
        lunes = lunesDeSemana(hoy())
        domingo = lunes + timedelta(days=6)

        # RF-15: crea los entrenamientos fijos de la semana si todavía no existen
        model_entrenamientos.generarSemana(lunes)

        # Tarjetas del horario fijo semanal (lunes a viernes)
        for dia in range(5):
            texto = "Sin entrenamiento"
            for clase in HORARIO_FIJO:
                if clase["dia"] == dia:
                    texto = f"{clase['inicio']} – {clase['fin']}"
            horario.append({"dia": DIAS[dia].upper(), "texto": texto})

        titulo_semana = f"{lunes.day} al {domingo.day} de {MESES_LARGOS[domingo.month - 1]}"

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
            filas.append({
                "dia": fechaConDia(e["fecha"]),
                "horario": f"{hora(e['hora_inicio'])} – {hora(e['hora_fin'])}",
                "rama": e["rama"].capitalize(),
                "tipo": e["tipo"].capitalize(),
                "estado": estado,
                "rama_valor": e["rama"],
                "id_hash": model_entrenamientos.generarHash(e["id"]),
                "se_puede_cancelar": e["tipo"] == "extra" and estado == "Programado",
            })
    except Exception as error:
        logger.error("ERROR 511: %s", error)
        print(f"ERROR 511: {str(error)}")

    return render.entrenamientos(horario, filas, titulo_semana, rama, mensaje, errores, datos)  # type: ignore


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

        formulario = web.input(fecha="", hora_inicio="", hora_fin="", rama="")
        datos = {
            "fecha": formulario.fecha.strip(),
            "hora_inicio": formulario.hora_inicio.strip(),
            "hora_fin": formulario.hora_fin.strip(),
            "rama": formulario.rama.strip(),
        }
        errores: list[str] = []

        try:
            fecha = aFecha(datos["fecha"])
            if fecha is None or datos["hora_inicio"] == "" or datos["hora_fin"] == "" or datos["rama"] == "":
                errores.append("Completa todos los campos marcados con *.")
            elif datos["hora_inicio"] < "08:00" or datos["hora_fin"] > "20:00":
                errores.append("El horario permitido es de 08:00 a 20:00.")
            elif datos["hora_fin"] <= datos["hora_inicio"]:
                errores.append("La hora de fin debe ser después de la hora de inicio.")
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
