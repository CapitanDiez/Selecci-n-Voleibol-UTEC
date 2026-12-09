import logging

import web

from mvc.models.auth_users import AuthUsers
from mvc.models.model_fotos import ModelFotos

logger = logging.getLogger(__name__)
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})
ROLES_PERMITIDOS = ["entrenador", "capitan", "coordinacion"]
NOMBRES_ROL = {
    "entrenador": "Entrenador",
    "capitan": "Capitán",
    "coordinacion": "Coordinación",
}


class Perfil:
    """Muestra y permite actualizar los datos editables de la cuenta activa."""

    def _sesion_permitida(self):
        auth = AuthUsers()
        if not auth.sesionValida() or not auth.tieneRol(ROLES_PERMITIDOS):
            return None
        sesion = web.config.sesion
        usuario = {
            "nombre": sesion.get("nombre", ""),
            "email": sesion.get("email", ""),
            "rol": NOMBRES_ROL.get(sesion.get("rol", ""), ""),
        }
        foto = ModelFotos().obtenerFotoPerfil(usuario["email"])
        usuario["foto_url"] = f"/static/fotos/perfiles/{foto}" if foto else ""
        return usuario

    def GET(self):
        usuario = self._sesion_permitida()
        if usuario is None:
            return render.sin_permiso()
        return render.perfil(usuario, "", "")

    def POST(self):
        usuario = self._sesion_permitida()
        if usuario is None:
            return render.sin_permiso()

        formulario = web.input(
            accion="cambiar_contrasena",
            nombre="",
            foto={},
            contrasena_actual="",
            contrasena_nueva="",
            confirmar_contrasena="",
        )

        if formulario.accion == "actualizar_foto":
            archivo = formulario.foto
            if not hasattr(archivo, "filename") or not archivo.filename:
                return render.perfil(usuario, "", "Selecciona una foto para subir.")
            model_fotos = ModelFotos()
            if not model_fotos.extensionValida(archivo.filename):
                return render.perfil(usuario, "", "La foto debe ser JPG, PNG o WEBP.")
            nombre_foto = model_fotos.guardarFotoPerfil(archivo, usuario["email"])
            if nombre_foto is None:
                return render.perfil(usuario, "", "La imagen debe ser válida y no superar 2 MB.")
            usuario["foto_url"] = f"/static/fotos/perfiles/{nombre_foto}"
            logger.info("Foto de perfil actualizada para la cuenta %s", usuario["email"])
            return render.perfil(usuario, "Tu foto de perfil se actualizó correctamente.", "")

        if formulario.accion == "actualizar_datos":
            nombre = formulario.nombre.strip()
            if not nombre:
                return render.perfil(usuario, "", "El nombre no puede quedar vacío.")
            if len(nombre) > 100:
                return render.perfil(usuario, "", "El nombre no puede superar 100 caracteres.")
            if nombre == usuario["nombre"]:
                return render.perfil(usuario, "", "No hiciste cambios en el nombre.")
            if not AuthUsers().actualizarNombre(usuario["email"], nombre):
                return render.perfil(usuario, "", "No se pudo actualizar el nombre. Inténtalo de nuevo.")

            web.config.sesion.nombre = nombre
            usuario["nombre"] = nombre
            logger.info("Nombre actualizado para la cuenta %s", usuario["email"])
            return render.perfil(usuario, "Tus datos se actualizaron correctamente.", "")

        actual = formulario.contrasena_actual
        nueva = formulario.contrasena_nueva
        confirmar = formulario.confirmar_contrasena

        if not actual or not nueva or not confirmar:
            return render.perfil(usuario, "", "Completa los tres campos de contraseña.")
        if len(nueva) < 8:
            return render.perfil(usuario, "", "La nueva contraseña debe tener al menos 8 caracteres.")
        if nueva != confirmar:
            return render.perfil(usuario, "", "La confirmación no coincide con la nueva contraseña.")
        if nueva == actual:
            return render.perfil(usuario, "", "La nueva contraseña debe ser distinta a la actual.")

        if not AuthUsers().cambiarContrasena(usuario["email"], actual, nueva):
            return render.perfil(usuario, "", "No se pudo cambiar la contraseña. Verifica la actual e inténtalo de nuevo.")

        logger.info("Contraseña actualizada para la cuenta %s", usuario["email"])
        return render.perfil(usuario, "La contraseña se actualizó correctamente.", "")
