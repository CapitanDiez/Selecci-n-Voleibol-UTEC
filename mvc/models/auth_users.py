import os
import logging
from typing import Any, cast
import web
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class AuthUsers:
    """Autenticación con Supabase Auth, control de sesiones abiertas y roles (RF-01, RF-02, RF-20)."""

    def __init__(self) -> None:
        try:
            self.supabase: Client = create_client(
                os.environ.get("SUPABASE_URL", ""),
                os.environ.get("SUPABASE_KEY", "")
            )
        except Exception as error:
            logger.error("ERROR 100: %s", error)
            print(f"ERROR 100: {str(error)}")

    def iniciarSesion(self, email: str, password: str) -> str | None:
        """Valida credenciales en Supabase Authentication y devuelve el access_token."""
        try:
            res = self.supabase.auth.sign_in_with_password({"email": email, "password": password})
            if res.session and res.session.access_token:
                return res.session.access_token
            return None
        except Exception as error:
            logger.error("ERROR 101: %s", error)
            print(f"ERROR 101: {str(error)}")
            return None

    def obtenerUsuario(self, email: str) -> list[dict[str, Any]]:
        """Busca el usuario activo en la tabla usuarios para obtener su nombre y rol."""
        try:
            response = self.supabase.table("usuarios").select("*").eq("email", email).eq("activo", True).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 102: %s", error)
            print(f"ERROR 102: {str(error)}")
            return []

    def registrarToken(self, token: str) -> bool:
        """Guarda el token activo en la tabla sesiones_abiertas."""
        try:
            self.supabase.table("sesiones_abiertas").insert({"token": token}).execute()
            return True
        except Exception as error:
            logger.error("ERROR 103: %s", error)
            print(f"ERROR 103: {str(error)}")
            return False

    def eliminarToken(self, token: str) -> bool:
        """Elimina el token de sesiones_abiertas al cerrar sesión."""
        try:
            self.supabase.table("sesiones_abiertas").delete().eq("token", token).execute()
            return True
        except Exception as error:
            logger.error("ERROR 104: %s", error)
            print(f"ERROR 104: {str(error)}")
            return False

    def sesionValida(self) -> bool:
        """RNT01: verifica que exista sesión local y que su token siga en sesiones_abiertas."""
        try:
            sesion = web.config.sesion
            token: str = sesion.get("token", "")
            if token == "":
                return False
            response = self.supabase.table("sesiones_abiertas").select("token").eq("token", token).execute()
            return response.data != []
        except Exception as error:
            logger.error("ERROR 105: %s", error)
            print(f"ERROR 105: {str(error)}")
            return False

    def tieneRol(self, roles_permitidos: list[str]) -> bool:
        """RF-20: valida si el rol de la sesión está permitido."""
        try:
            rol: str = web.config.sesion.get("rol", "")
            return rol in roles_permitidos
        except Exception as error:
            logger.error("ERROR 106: %s", error)
            print(f"ERROR 106: {str(error)}")
            return False

    def actualizarNombre(self, email: str, nombre: str) -> bool:
        """Actualiza el nombre visible del usuario en la tabla usuarios."""
        try:
            response = self.supabase.table("usuarios").update({"nombre": nombre}).eq("email", email).execute()
            return response.data != []
        except Exception as error:
            logger.error("ERROR 107: %s", error)
            print(f"ERROR 107: {str(error)}")
            return False

    def cambiarContrasena(self, email: str, actual: str, nueva: str) -> bool:
        """Verifica la contraseña actual y actualiza a la nueva en Supabase Auth."""
        try:
            res = self.supabase.auth.sign_in_with_password({"email": email, "password": actual})
            if not res.session:
                return False
            self.supabase.auth.update_user({"password": nueva})
            return True
        except Exception as error:
            logger.error("ERROR 108: %s", error)
            print(f"ERROR 108: {str(error)}")
            return False
        