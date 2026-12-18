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
    """Autenticación, validación de sesión y gestión de profesores en Supabase."""

    def __init__(self) -> None:
        super().__init__()
        try:
            url = os.environ.get("SUPABASE_URL", "")
            key = os.environ.get("SUPABASE_SERVICE_KEY") or os.environ.get("SUPABASE_KEY", "")
            self.supabase: Client = create_client(url, key)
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
            logger.error("ERROR 110: %s", error)
            return None

    def obtenerUsuario(self, email: str) -> list[dict[str, Any]]:
        try:
            res = self.supabase.table("usuarios").select("*").eq("email", email).eq("activo", True).execute()
            return cast(list[dict[str, Any]], res.data or [])
        except Exception as error:
            logger.error("ERROR 111: %s", error)
            return []

    def registrarToken(self, token: str) -> None:
        try:
            self.supabase.table("sesiones_abiertas").insert({"token": token}).execute()
        except Exception as error:
            logger.error("ERROR 112: %s", error)

    def cambiarContrasena(self, email: str, actual: str, nueva: str) -> bool:
        try:
            res = self.supabase.auth.sign_in_with_password({"email": email, "password": actual})
            if not res.user:
                return False
            self.supabase.auth.admin.update_user_by_id(res.user.id, {"password": nueva})
            return True
        except Exception as error:
            logger.error("ERROR 113: %s", error)
            return False

    def sesionValida(self) -> bool:
        try:
            sesion = web.config.sesion
            token = sesion.get("token", "")
            if token == "":
                return False
            res = self.supabase.table("sesiones_abiertas").select("token").eq("token", token).execute()
            return bool(res.data)
        except Exception as error:
            logger.error("ERROR 101: %s", error)
            return False

    def tieneRol(self, roles_permitidos: list[str]) -> bool:
        rol = web.config.sesion.get("rol", "")
        return rol in roles_permitidos

    def eliminarToken(self, token: str) -> None:
        try:
            self.supabase.table("sesiones_abiertas").delete().eq("token", token).execute()
        except Exception as error:
            logger.error("ERROR 102: %s", error)

    def existeCorreo(self, correo: str) -> bool:
        try:
            res = self.supabase.table("usuarios").select("id").eq("email", correo).execute()
            return bool(res.data)
        except Exception as error:
            logger.error("ERROR 103: %s", error)
            return False

    def existeMatriculaProfesor(self, matricula: str, excluir_id: int | None = None) -> bool:
        try:
            query = self.supabase.table("usuarios").select("id").eq("matricula", matricula)
            if excluir_id is not None:
                query = query.neq("id", excluir_id)
            res = query.execute()
            return bool(res.data)
        except Exception as error:
            logger.error("ERROR 104: %s", error)
            return False

    def registrarProfesor(self, datos: dict[str, Any]) -> list[dict[str, Any]]:
        """Crea el usuario en Supabase Auth y guarda su perfil con rol predeterminado 'profesor'."""
        try:
            correo = datos["correo"]
            contrasena = datos["contrasena"]

            self.supabase.auth.admin.create_user({
                "email": correo,
                "password": contrasena,
                "email_confirm": True,
            })

            perfil: dict[str, Any] = {
                "nombre": datos["nombre"],
                "matricula": datos["matricula"],
                "email": correo,
                "telefono": datos.get("telefono"),
                "edad": datos["edad"],
                "taller": datos["taller"],
                "rol": "profesor",
                "activo": True,
            }

            res = self.supabase.table("usuarios").insert(perfil).execute()
            return cast(list[dict[str, Any]], res.data or [])
        except Exception as error:
            logger.error("ERROR 105: %s", error)
            print(f"ERROR 105 al registrar profesor: {str(error)}")
            return []

    def obtenerProfesores(self, buscar: str = "") -> list[dict[str, Any]]:
        try:
            res = self.supabase.table("usuarios").select("*").in_("rol", ["profesor", "entrenador"]).order("nombre").execute()
            profesores = cast(list[dict[str, Any]], res.data or [])
            if buscar != "":
                texto = buscar.lower()
                profesores = [
                    p for p in profesores
                    if texto in str(p.get("nombre", "")).lower()
                    or texto in str(p.get("matricula", "")).lower()
                    or texto in str(p.get("taller", "")).lower()
                ]
            return profesores
        except Exception as error:
            logger.error("ERROR 106: %s", error)
            return []

    def buscarProfesor(self, id_hash: str) -> list[dict[str, Any]]:
        try:
            id_prof = self.validarHash(id_hash)
            if id_prof is None:
                return []
            res = self.supabase.table("usuarios").select("*").eq("id", id_prof).execute()
            return cast(list[dict[str, Any]], res.data or [])
        except Exception as error:
            logger.error("ERROR 107: %s", error)
            return []

    def actualizarAuthProfesor(self, correo_anterior: str, nuevo_correo: str, nueva_contrasena: str) -> None:
        """Sincroniza el correo y la contraseña del profesor en Supabase Auth."""
        try:
            lista_usuarios = self.supabase.auth.admin.list_users()
            for usuario in lista_usuarios:
                if getattr(usuario, "email", "") == correo_anterior:
                    atributos: dict[str, Any] = {"email_confirm": True}
                    if nuevo_correo != "":
                        atributos["email"] = nuevo_correo
                    if nueva_contrasena != "":
                        atributos["password"] = nueva_contrasena
                    self.supabase.auth.admin.update_user_by_id(usuario.id, atributos)
                    break
        except Exception as error:
            logger.error("ERROR 109: %s", error)
            print(f"ERROR 109 al actualizar credenciales en Auth: {str(error)}")

    def actualizarProfesor(self, id_hash: str, cambios: dict[str, Any], correo_anterior: str = "", nueva_contrasena: str = "") -> list[dict[str, Any]]:
        try:
            id_prof = self.validarHash(id_hash)
            if id_prof is None:
                return []
            res = self.supabase.table("usuarios").update(cambios).eq("id", id_prof).execute()
            actualizado = cast(list[dict[str, Any]], res.data or [])
            if actualizado != [] and correo_anterior != "" and nueva_contrasena != "":
                self.actualizarAuthProfesor(correo_anterior, cambios.get("email", correo_anterior), nueva_contrasena)
            return actualizado
        except Exception as error:
            logger.error("ERROR 108: %s", error)
            print(f"ERROR 108 al actualizar profesor: {str(error)}")
            return []