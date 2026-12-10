from typing import Any, cast
import logging
from mvc.models.model_base import ModelBase

logger = logging.getLogger(__name__)


class ModelAlumnos(ModelBase):
    """Gestión de alumnos (RF-02, RF-11, RF-12) y asistencias (RF-06, RF-13).
    La conexión a Supabase y generarHash/validarHash vienen de ModelBase."""

    def obtenerAlumnos(self) -> list[dict[str, Any]]:
        try:
            response = self.supabase.table("jugadores").select("*").order("nombre").execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 203: %s", error)
            print(f"ERROR 203: {str(error)}")
            return []

    def obtenerActivos(self, rama: str) -> list[dict[str, Any]]:
        """RF-03: solo alumnos con estado 'activo' de una rama."""
        try:
            response = self.supabase.table("jugadores").select("*").eq("rama", rama).eq("estado", "activo").order("nombre").execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 210: %s", error)
            print(f"ERROR 210: {str(error)}")
            return []

    def buscarAlumno(self, id_hash: str) -> list[dict[str, Any]]:
        """Busca por 'id:HASH'. Si la firma no es válida regresa lista vacía."""
        try:
            id = self.validarHash(id_hash)
            if id is None:
                return []
            response = self.supabase.table("jugadores").select("*").eq("id", id).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 204: %s", error)
            print(f"ERROR 204: {str(error)}")
            return []

    def existeMatricula(self, matricula: str, excluir_id: int | None = None) -> bool:
        """RF-11: la matrícula no puede estar registrada."""
        try:
            consulta = self.supabase.table("jugadores").select("id").eq("matricula", matricula)
            if excluir_id is not None:
                consulta = consulta.neq("id", excluir_id)
            response = consulta.execute()
            return response.data != []
        except Exception as error:
            logger.error("ERROR 205: %s", error)
            print(f"ERROR 205: {str(error)}")
            return False

    def existeNumero(self, rama: str, numero_playera: int, excluir_id: int | None = None) -> bool:
        """RF-11: el número de playera no se repite dentro de la misma rama."""
        try:
            consulta = self.supabase.table("jugadores").select("id").eq("rama", rama).eq("numero_playera", numero_playera)
            if excluir_id is not None:
                consulta = consulta.neq("id", excluir_id)
            response = consulta.execute()
            return response.data != []
        except Exception as error:
            logger.error("ERROR 206: %s", error)
            print(f"ERROR 206: {str(error)}")
            return False

    def insertarAlumno(self, datos: dict[str, Any]) -> list[dict[str, Any]]:
        """RF-11: guarda al alumno con estado 'activo'."""
        try:
            datos["estado"] = "activo"
            response = self.supabase.table("jugadores").insert(datos).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 207: %s", error)
            print(f"ERROR 207: {str(error)}")
            return []

    def actualizarAlumno(self, id_hash: str, datos: dict[str, Any]) -> list[dict[str, Any]]:
        """Editar alumno: actualiza sus datos. No cambia el estado (eso es RF-12)."""
        try:
            id = self.validarHash(id_hash)
            if id is None:
                return []
            datos.pop("estado", None)
            datos.pop("id", None)
            response = self.supabase.table("jugadores").update(datos).eq("id", id).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 211: %s", error)
            print(f"ERROR 211: {str(error)}")
            return []

    def cambiarEstado(self, id_hash: str, estado: str) -> list[dict[str, Any]]:
        """RF-12: cambia a 'baja' o 'activo' sin borrar el registro ni su historial."""
        try:
            id = self.validarHash(id_hash)
            if id is None:
                return []
            response = self.supabase.table("jugadores").update({"estado": estado}).eq("id", id).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 208: %s", error)
            print(f"ERROR 208: {str(error)}")
            return []

    def obtenerAsistencias(self) -> list[dict[str, Any]]:
        """Asistencias de todos los alumnos, de la más reciente a la más antigua."""
        try:
            response = self.supabase.table("asistencias").select("*").order("entrenamiento_id", desc=True).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 209: %s", error)
            print(f"ERROR 209: {str(error)}")
            return []


if __name__ == "__main__":
    model_alumnos = ModelAlumnos()
    print(model_alumnos.obtenerAlumnos())
    firma = model_alumnos.generarHash(1)
    print(firma, model_alumnos.validarHash(firma), model_alumnos.validarHash("1:alterado"))
    