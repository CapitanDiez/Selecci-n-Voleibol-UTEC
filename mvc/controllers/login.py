import web
import logging
from mvc.models.auth_users import AuthUsers

logger = logging.getLogger(__name__)

# El login no usa template.html porque no lleva menú lateral
render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})


class Login:
    """RF-01: inicio de sesión con Supabase Authentication."""

    def GET(self):
        return render_login.login("", "", False)  # type: ignore

    def POST(self):
        formulario = web.input(email="", password="", accion="login", actual="", nueva="", confirmar="")
        email: str = formulario.email.strip()

        if formulario.accion == "cambiar_contrasena":
            actual: str = formulario.actual
            nueva: str = formulario.nueva
            confirmar: str = formulario.confirmar
            if not email or not actual or not nueva or not confirmar:
                return render_login.login("Completa todos los campos para cambiar la contraseña", "error", True)  # type: ignore
            if len(nueva) < 8:
                return render_login.login("La nueva contraseña debe tener al menos 8 caracteres", "error", True)  # type: ignore
            if nueva != confirmar:
                return render_login.login("La confirmación no coincide con la nueva contraseña", "error", True)  # type: ignore
            if actual == nueva:
                return render_login.login("La nueva contraseña debe ser distinta a la actual", "error", True)  # type: ignore
            if not AuthUsers().cambiarContrasena(email, actual, nueva):
                return render_login.login("No se pudo cambiar. Verifica tu correo y contraseña actual", "error", True)  # type: ignore
            logger.info("Contraseña actualizada desde iniciar sesión para la cuenta %s", email)
            return render_login.login("Tu contraseña se actualizó correctamente. Ya puedes iniciar sesión", "aviso", False)  # type: ignore

        password: str = formulario.password

        try:
            auth_users = AuthUsers()

            # 1. Valida email y contraseña en Supabase Authentication
            token = auth_users.iniciarSesion(email, password)
            if token is None:
                return render_login.login("Credenciales incorrectas, verifique sus datos", "error")  # type: ignore

            # 2. Revisa que esté activo en la tabla usuarios y obtiene su rol
            usuario = auth_users.obtenerUsuario(email)
            if usuario == []:
                return render_login.login("Su usuario no tiene acceso al sistema", "error")  # type: ignore

            # 3. Registra el token en sesiones_abiertas y lo guarda en la sesión local
            auth_users.registrarToken(token)
            sesion = web.config.sesion
            sesion.token = token
            sesion.email = email
            sesion.nombre = usuario[0]["nombre"]
            sesion.rol = usuario[0]["rol"]
            logger.info("Inicio de sesión: %s (%s)", email, sesion.rol)
        except Exception as error:
            logger.error("ERROR 501: %s", error)
            print(f"ERROR 501: {str(error)}")
            return render_login.login("No se pudo iniciar sesión, intente de nuevo", "error")  # type: ignore

        # 4. Muestra la página de bienvenida
        return render.index()  # type: ignore
