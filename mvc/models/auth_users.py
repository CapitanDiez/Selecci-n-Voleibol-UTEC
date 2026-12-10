import os
import logging
from typing import Any, cast
import web
from supabase import create_client, Client
from dotenv import load_dotenv
from mvc.models.model_base import ModelBase

load_dotenv()

logger = logging.getLogger(__name__)


class AuthUsers(ModelBase):
    """Autenticación con Supabase Auth, control de sesiones abiertas, roles y profesores."""

    def __init__(self) -> None:
        super().__init__()
        try:
            self.supabase: Client = create_client(
                os.environ.get("SUPABASE_URL", ""),
                os.environ.get("SUPABASE_KEY", "")
            )
        except Exception as error:
            logger.error("ERROR 100: %s", error)
            print(f"ERROR 100: {str(error)}")

    def iniciarSesion(self, email: str, password: str) -> str | None:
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
        try:
            response = self.supabase.table("usuarios").select("*").eq("email", email).eq("activo", True).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 102: %s", error)
            print(f"ERROR 102: {str(error)}")
            return []

    def obtenerProfesores(self) -> list[dict[str, Any]]:
        """Lista todos los usuarios con rol 'entrenador' (profesores)."""
        try:
            response = self.supabase.table("usuarios").select("*").eq("rol", "entrenador").order("nombre").execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 111: %s", error)
            print(f"ERROR 111: {str(error)}")
            return []

    def buscarProfesor(self, id_hash: str) -> list[dict[str, Any]]:
        """Busca un profesor por 'id:HASH'."""
        try:
            id = self.validarHash(id_hash)
            if id is None:
                return []
            response = self.supabase.table("usuarios").select("*").eq("id", id).eq("rol", "entrenador").execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 112: %s", error)
            print(f"ERROR 112: {str(error)}")
            return []

    def actualizarProfesor(self, id_hash: str, datos: dict[str, Any]) -> list[dict[str, Any]]:
        """Actualiza nombre y estado activo de un profesor."""
        try:
            id = self.validarHash(id_hash)
            if id is None:
                return []
            response = self.supabase.table("usuarios").update(datos).eq("id", id).eq("rol", "entrenador").execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 113: %s", error)
            print(f"ERROR 113: {str(error)}")
            return []

    def existeCorreo(self, email: str) -> bool:
        try:
            response = self.supabase.table("usuarios").select("id").eq("email", email).execute()
            return response.data != []
        except Exception as error:
            logger.error("ERROR 110: %s", error)
            print(f"ERROR 110: {str(error)}")
            return False

    def registrarUsuario(self, nombre: str, email: str, password: str, rol: str = "entrenador") -> tuple[bool, str]:
        try:
            if self.existeCorreo(email):
                return False, f"El correo {email} ya está registrado."

            res = self.supabase.auth.sign_up({"email": email, "password": password})
            if not res.user:
                return False, "No se pudo crear la cuenta en autenticación."

            self.supabase.table("usuarios").insert({
                "nombre": nombre,
                "email": email,
                "rol": rol,
                "activo": True,
            }).execute()
            return True, ""
        except Exception as error:
            logger.error("ERROR 109: %s", error)
            print(f"ERROR 109: {str(error)}")
            return False, f"Error al registrar cuenta: {str(error)}"

    def registrarToken(self, token: str) -> bool:
        try:
            self.supabase.table("sesiones_abiertas").insert({"token": token}).execute()
            return True
        except Exception as error:
            logger.error("ERROR 103: %s", error)
            print(f"ERROR 103: {str(error)}")
            return False

    def eliminarToken(self, token: str) -> bool:
        try:
            self.supabase.table("sesiones_abiertas").delete().eq("token", token).execute()
            return True
        except Exception as error:
            logger.error("ERROR 104: %s", error)
            print(f"ERROR 104: {str(error)}")
            return False

    def sesionValida(self) -> bool:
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
        try:
            rol: str = web.config.sesion.get("rol", "")
            return rol in roles_permitidos
        except Exception as error:
            logger.error("ERROR 106: %s", error)
            print(f"ERROR 106: {str(error)}")
            return False

    def actualizarNombre(self, email: str, nombre: str) -> bool:
        try:
            response = self.supabase.table("usuarios").update({"nombre": nombre}).eq("email", email).execute()
            return response.data != []
        except Exception as error:
            logger.error("ERROR 107: %s", error)
            print(f"ERROR 107: {str(error)}")
            return False

    def cambiarContrasena(self, email: str, actual: str, nueva: str) -> bool:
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
        