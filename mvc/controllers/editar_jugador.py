import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_jugadores import ModelJugadores
from mvc.models.model_fotos import ModelFotos
from mvc.controllers.insertar_jugador import CARRERAS, POSICIONES, validarJugador

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

# En la tabla el nombre y los apellidos se guardan juntos, por eso aquí es un solo campo
OBLIGATORIOS: list[str] = ["nombre", "matricula", "correo", "edad", "cuatrimestre", "carrera", "rama", "posicion", "numero_playera"]
CAMPOS: list[str] = OBLIGATORIOS + ["telefono"]

# RF-20: solo el entrenador edita jugadores (igual que dar de baja)
ROLES = ["entrenador"]


class EditarJugador:
    """Editar jugador: corrige los datos de un jugador ya registrado (RF-02 y RF-11)."""

    def GET(self, id_hash: str):
        # RNT01: valida la sesión antes de ejecutar
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        datos: dict[str, Any] = {}
        try:
            # Si el HASH fue alterado, buscarJugador regresa []
            jugador = ModelJugadores().buscarJugador(id_hash)
            if jugador != []:
                # Pasa todo a texto para llenar el formulario
                for campo in CAMPOS + ["foto", "estado"]:
                    valor = jugador[0].get(campo)
                    datos[campo] = "" if valor is None else str(valor)
        except Exception as error:
            logger.error("ERROR 581: %s", error)
            print(f"ERROR 581: {str(error)}")
            datos = {}

        return render.editar_jugador(datos, [], CARRERAS, POSICIONES, id_hash)  # type: ignore

    def POST(self, id_hash: str):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        # foto={} hace que web.py entregue el archivo completo
        formulario = web.input(foto={})
        datos: dict[str, Any] = {}
        for campo in CAMPOS:
            datos[campo] = str(formulario.get(campo, "")).strip()

        errores: list[str] = []

        try:
            model_jugadores = ModelJugadores()
            model_fotos = ModelFotos()

            # Valida de nuevo el id:HASH antes de cambiar nada
            jugador = model_jugadores.buscarJugador(id_hash)
            if jugador == []:
                return render.editar_jugador({}, [], CARRERAS, POSICIONES, id_hash)  # type: ignore
            datos["foto"] = jugador[0].get("foto") or "default.png"
            datos["estado"] = jugador[0]["estado"]

            # RF-02 y RF-11: mismas reglas que Agregar jugador, sin compararlo consigo mismo
            errores = validarJugador(datos, model_jugadores, OBLIGATORIOS, jugador[0]["id"])

            # RTT04: la foto es opcional; si viene, se valida la extensión
            archivo = formulario.foto
            hay_foto = hasattr(archivo, "filename") and archivo.filename != ""
            if hay_foto and not model_fotos.extensionValida(archivo.filename):
                errores.append("La foto debe ser .jpg, .jpeg, .png o .webp.")

            if errores != []:
                return render.editar_jugador(datos, errores, CARRERAS, POSICIONES, id_hash)  # type: ignore

            registro: dict[str, Any] = {
                "nombre": datos["nombre"],
                "matricula": datos["matricula"],
                "correo": datos["correo"],
                "telefono": datos["telefono"] if datos["telefono"] != "" else None,
                "edad": int(datos["edad"]),
                "cuatrimestre": int(datos["cuatrimestre"]),
                "carrera": datos["carrera"],
                "rama": datos["rama"],
                "posicion": datos["posicion"],
                "numero_playera": int(datos["numero_playera"]),
            }

            # Si eligió una foto nueva, la guarda en static/fotos/
            foto_anterior = datos["foto"]
            if hay_foto:
                nombre_foto = model_fotos.guardarFoto(archivo)
                if nombre_foto is None:
                    errores.append("No se pudo guardar la foto.")
                    return render.editar_jugador(datos, errores, CARRERAS, POSICIONES, id_hash)  # type: ignore
                registro["foto"] = nombre_foto

            actualizado = model_jugadores.actualizarJugador(id_hash, registro)
            if actualizado == []:
                # Si no se guardó, borra la foto nueva para no dejar archivos sueltos
                if hay_foto:
                    model_fotos.borrarFoto(registro["foto"])
                errores.append("No se pudo guardar los cambios, intente de nuevo.")
                return render.editar_jugador(datos, errores, CARRERAS, POSICIONES, id_hash)  # type: ignore

            # Ya guardado, borra la foto anterior (nunca borra default.png)
            if hay_foto:
                model_fotos.borrarFoto(foto_anterior)

            logger.info("Jugador editado: %s", datos["matricula"])
            return render.jugador_editado(actualizado)  # type: ignore
        except Exception as error:
            logger.error("ERROR 582: %s", error)
            print(f"ERROR 582: {str(error)}")
            errores.append("Ocurrió un error, intente de nuevo.")
            return render.editar_jugador(datos, errores, CARRERAS, POSICIONES, id_hash)  # type: ignore
