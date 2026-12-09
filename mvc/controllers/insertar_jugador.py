import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_jugadores import ModelJugadores
from mvc.models.model_fotos import ModelFotos, FOTO_DEFAULT

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

# Opciones de los <select> del formulario
CARRERAS: list[str] = [
    "TI e Innovación Digital",
    "Mecatrónica",
    "Contaduría",
    "Energías Renovables",
    "Enfermería",
    "Médico Cirujano Partero",
    "Ingeniería Industrial",
    "Terapia Física",
    "Diseño Digital",
    "Mercadotecnia",
    "Nanotecnología",
    "Criminalística y Ciencias Forenses",
    "Salud Reproductiva y Partería",
]

POSICIONES: list[tuple[str, str]] = [
    ("colocador", "Colocador(a)"),
    ("opuesto", "Opuesto(a)"),
    ("central", "Central"),
    ("receptor", "Receptor(a)"),
    ("libero", "Líbero"),
]

OBLIGATORIOS: list[str] = ["nombre", "primer_apellido", "matricula", "correo", "edad", "cuatrimestre", "carrera", "rama", "posicion", "numero_playera"]

# RF-20: solo el entrenador y el capitán registran jugadores
ROLES = ["entrenador", "capitan"]


def validarJugador(datos: dict[str, Any], model_jugadores: ModelJugadores, obligatorios: list[str], excluir_id: int | None = None) -> list[str]:
    """RF-02 y RF-11: revisa los datos del formulario. La usan Agregar y Editar jugador.
    excluir_id es el id del jugador que se edita, para no compararlo consigo mismo."""
    errores: list[str] = []

    # RF-02: todos los campos obligatorios completos
    for campo in obligatorios:
        if datos[campo] == "":
            errores.append("Completa todos los campos marcados con *.")
            break

    if datos["matricula"] != "" and (not datos["matricula"].isdigit() or len(datos["matricula"]) != 10):
        errores.append("La matrícula debe tener 10 dígitos.")
    if datos["correo"] != "" and ("@" not in datos["correo"] or "." not in datos["correo"].split("@")[-1]):
        errores.append("El correo no es válido.")
    if datos["telefono"] != "" and (not datos["telefono"].isdigit() or len(datos["telefono"]) != 10):
        errores.append("El teléfono debe tener 10 dígitos.")
    if datos["edad"] != "" and (not datos["edad"].isdigit() or not 15 <= int(datos["edad"]) <= 60):
        errores.append("La edad debe estar entre 15 y 60 años.")
    if datos["cuatrimestre"] != "" and (not datos["cuatrimestre"].isdigit() or not 1 <= int(datos["cuatrimestre"]) <= 11):
        errores.append("El cuatrimestre debe estar entre 1 y 11.")
    if datos["carrera"] != "" and datos["carrera"] not in CARRERAS:
        errores.append("Selecciona una carrera de la lista.")
    if datos["rama"] != "" and datos["rama"] not in ["femenil", "varonil"]:
        errores.append("Selecciona una rama válida.")
    if datos["posicion"] != "" and datos["posicion"] not in [valor for valor, texto in POSICIONES]:
        errores.append("Selecciona una posición de la lista.")
    if datos["numero_playera"] != "" and (not datos["numero_playera"].isdigit() or not 0 <= int(datos["numero_playera"]) <= 99):
        errores.append("El número de playera debe estar entre 0 y 99.")

    # RF-11: matrícula única y número de playera sin repetir en la rama
    if datos["matricula"] != "" and model_jugadores.existeMatricula(datos["matricula"], excluir_id):
        errores.append(f"La matrícula {datos['matricula']} ya está registrada.")
    if datos["rama"] != "" and datos["numero_playera"].isdigit():
        if model_jugadores.existeNumero(datos["rama"], int(datos["numero_playera"]), excluir_id):
            errores.append(f"El número {datos['numero_playera']} ya lo usa otro jugador de la rama {datos['rama']}.")

    return errores


class InsertarJugador:
    """Agregar jugador: RF-02 (validación) y RF-11 (guardar)."""

    def GET(self):
        # RNT01: valida la sesión antes de ejecutar
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        return render.insertar_jugador({}, [], CARRERAS, POSICIONES)  # type: ignore

    def POST(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        # foto={} hace que web.py entregue el archivo completo
        formulario = web.input(foto={})
        datos: dict[str, Any] = {}
        for campo in OBLIGATORIOS + ["segundo_apellido", "telefono"]:
            datos[campo] = str(formulario.get(campo, "")).strip()

        errores: list[str] = []

        try:
            model_jugadores = ModelJugadores()
            model_fotos = ModelFotos()

            # RF-02 y RF-11: valida campos, matrícula única y número de playera
            errores = validarJugador(datos, model_jugadores, OBLIGATORIOS)

            # RTT04: la foto es opcional; si viene, se valida la extensión
            archivo = formulario.foto
            hay_foto = hasattr(archivo, "filename") and archivo.filename != ""
            if hay_foto and not model_fotos.extensionValida(archivo.filename):
                errores.append("La foto debe ser .jpg, .jpeg, .png o .webp.")

            if errores != []:
                return render.insertar_jugador(datos, errores, CARRERAS, POSICIONES)  # type: ignore

            # Guarda la foto en static/fotos/
            datos["foto"] = FOTO_DEFAULT
            if hay_foto:
                nombre_foto = model_fotos.guardarFoto(archivo)
                if nombre_foto is None:
                    errores.append("No se pudo guardar la foto.")
                    return render.insertar_jugador(datos, errores, CARRERAS, POSICIONES)  # type: ignore
                datos["foto"] = nombre_foto

            if datos["telefono"] == "":
                datos["telefono"] = None
            datos["edad"] = int(datos["edad"])
            datos["cuatrimestre"] = int(datos["cuatrimestre"])
            datos["numero_playera"] = int(datos["numero_playera"])

            # Junta nombre y apellidos en la columna "nombre" de la tabla
            registro = dict(datos)
            registro["nombre"] = f"{datos['nombre']} {datos['primer_apellido']} {datos['segundo_apellido']}".strip()
            del registro["primer_apellido"]
            del registro["segundo_apellido"]

            # RF-11: guarda al jugador con estado activo
            jugador = model_jugadores.insertarJugador(registro)
            if jugador == []:
                # Si no se guardó, borra la foto para no dejar archivos sueltos
                model_fotos.borrarFoto(datos["foto"])
                errores.append("No se pudo guardar el jugador, intente de nuevo.")
                return render.insertar_jugador(datos, errores, CARRERAS, POSICIONES)  # type: ignore

            logger.info("Jugador registrado: %s", datos["matricula"])
            return render.jugador_insertado(jugador)  # type: ignore
        except Exception as error:
            logger.error("ERROR 504: %s", error)
            print(f"ERROR 504: {str(error)}")
            errores.append("Ocurrió un error, intente de nuevo.")
            return render.insertar_jugador(datos, errores, CARRERAS, POSICIONES)  # type: ignore
