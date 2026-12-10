import os
import logging
from typing import Any, cast
from supabase import create_client, Client
from dotenv import load_dotenv
from mvc.models.model_base import ModelBase

load_dotenv()

logger = logging.getLogger(__name__)


class ModelAlumnos(ModelBase):
    """Consultas de alumnos en Supabase (tabla 'jugadores')."""

    def __init__(self) -> None:
        super().__init__()
        try:
            self.supabase: Client = create_client(
                os.environ.get("SUPABASE_URL", ""),
                os.environ.get("SUPABASE_KEY", "")
            )
        except Exception as error:
            logger.error("ERROR 200: %s", error)
            print(f"ERROR 200: {str(error)}")

    def obtenerAlumnos(self, rama: str = "", estado: str = "", buscar: str = "") -> list[dict[str, Any]]:
        """Obtiene los alumnos filtrados por rama, estado y búsqueda por nombre o matrícula."""
        try:
            query = self.supabase.table("jugadores").select("*")
            if rama != "":
                query = query.eq("rama", rama)
            if estado == "activos":
                query = query.eq("estado", "activo")
            elif estado == "baja":
                query = query.eq("estado", "baja")

            response = query.order("nombre").execute()
            alumnos = cast(list[dict[str, Any]], response.data or [])

            if buscar != "":
                texto = buscar.lower()
                alumnos = [
                    a for a in alumnos
                    if texto in str(a.get("nombre", "")).lower() or texto in str(a.get("matricula", "")).lower()
                ]
            return alumnos
        except Exception as error:
            logger.error("ERROR 201: %s", error)
            print(f"ERROR 201: {str(error)}")
            return []

    def buscarAlumno(self, id_hash: str) -> list[dict[str, Any]]:
        """Busca un alumno por su identificador firmado 'id:HASH'."""
        try:
            id = self.validarHash(id_hash)
            if id is None:
                return []
            response = self.supabase.table("jugadores").select("*").eq("id", id).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 202: %s", error)
            print(f"ERROR 202: {str(error)}")
            return []

    def existeMatricula(self, matricula: str, excluir_id: int | None = None) -> bool:
        """Verifica si una matrícula ya existe en la tabla jugadores."""
        try:
            query = self.supabase.table("jugadores").select("id").eq("matricula", matricula)
            if excluir_id is not None:
                query = query.neq("id", excluir_id)
            response = query.execute()
            return response.data != []
        except Exception as error:
            logger.error("ERROR 203: %s", error)
            print(f"ERROR 203: {str(error)}")
            return False

    def existeNumero(self, rama: str, numero_playera: int, excluir_id: int | None = None) -> bool:
        """Verifica si el número de playera ya está ocupado dentro de la misma rama."""
        try:
            query = (
                self.supabase.table("jugadores")
                .select("id")
                .eq("rama", rama)
                .eq("numero_playera", numero_playera)
            )
            if excluir_id is not None:
                query = query.neq("id", excluir_id)
            response = query.execute()
            return response.data != []
        except Exception as error:
            logger.error("ERROR 204: %s", error)
            print(f"ERROR 204: {str(error)}")
            return False

    def insertarAlumno(self, datos: dict[str, Any]) -> list[dict[str, Any]]:
        """RF-11: inserta un nuevo alumno en la tabla jugadores."""
        try:
            datos.setdefault("estado", "activo")
            response = self.supabase.table("jugadores").insert(datos).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 205: %s", error)
            print(f"ERROR 205 al insertar alumno: {str(error)}")
            return []

    def actualizarAlumno(self, id_hash: str, datos: dict[str, Any]) -> list[dict[str, Any]]:
        """RF-12: actualiza los datos de un alumno identificado por 'id:HASH'."""
        try:
            id = self.validarHash(id_hash)
            if id is None:
                logger.warning("Hash inválido al actualizar alumno: %s", id_hash)
                return []
            response = self.supabase.table("jugadores").update(datos).eq("id", id).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 206: %s", error)
            print(f"ERROR 206 al actualizar alumno: {str(error)}")
            return []

    def cambiarEstadoAlumno(self, id_hash: str, nuevo_estado: str) -> list[dict[str, Any]]:
        """RF-13: cambia el estado ('activo' o 'baja') de un alumno sin borrar su registro."""
        try:
            id = self.validarHash(id_hash)
            if id is None:
                return []
            response = self.supabase.table("jugadores").update({"estado": nuevo_estado}).eq("id", id).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 207: %s", error)
            print(f"ERROR 207 al cambiar estado: {str(error)}")
            return []