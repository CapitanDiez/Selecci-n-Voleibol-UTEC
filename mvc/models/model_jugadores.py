from typing import Any, cast
import logging
from mvc.models.model_base import ModelBase

# Configura el sistema de logging
logger = logging.getLogger(__name__)


class ModelJugadores(ModelBase):
    """Gestión de jugadores (RF-02, RF-11, RF-12) y asistencias (RF-06, RF-13).
    La conexión a Supabase y generarHash/validarHash vienen de ModelBase."""

    def obtenerJugadores(self) -> list[dict[str, Any]]:
        try:
            # SELECT * FROM jugadores ORDER BY nombre;
            response = self.supabase.table("jugadores").select("*").order("nombre").execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 203: %s", error)
            print(f"ERROR 203: {str(error)}")
            return []

    def obtenerActivos(self, rama: str) -> list[dict[str, Any]]:
        """RF-03: solo jugadores con estado 'activo' de una rama."""
        try:
            # SELECT * FROM jugadores WHERE rama = ? AND estado = 'activo' ORDER BY nombre;
            response = self.supabase.table("jugadores").select("*").eq("rama", rama).eq("estado", "activo").order("nombre").execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 210: %s", error)
            print(f"ERROR 210: {str(error)}")
            return []

    def buscarJugador(self, id_hash: str) -> list[dict[str, Any]]:
        """Busca por 'id:HASH'. Si la firma no es válida regresa lista vacía."""
        try:
            id = self.validarHash(id_hash)
            if id is None:
                return []
            # SELECT * FROM jugadores WHERE id = ?;
            response = self.supabase.table("jugadores").select("*").eq("id", id).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 204: %s", error)
            print(f"ERROR 204: {str(error)}")
            return []

    def existeMatricula(self, matricula: str, excluir_id: int | None = None) -> bool:
        """RF-11: la matrícula no puede estar registrada.
        Al editar se pasa excluir_id para no contar al mismo jugador."""
        try:
            # SELECT id FROM jugadores WHERE matricula = ? [AND id <> ?];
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
        """RF-11: el número de playera no se repite dentro de la misma rama.
        Al editar se pasa excluir_id para no contar al mismo jugador."""
        try:
            # SELECT id FROM jugadores WHERE rama = ? AND numero_playera = ? [AND id <> ?];
            consulta = self.supabase.table("jugadores").select("id").eq("rama", rama).eq("numero_playera", numero_playera)
            if excluir_id is not None:
                consulta = consulta.neq("id", excluir_id)
            response = consulta.execute()
            return response.data != []
        except Exception as error:
            logger.error("ERROR 206: %s", error)
            print(f"ERROR 206: {str(error)}")
            return False

    def insertarJugador(self, datos: dict[str, Any]) -> list[dict[str, Any]]:
        """RF-11: guarda al jugador con estado 'activo'."""
        try:
            datos["estado"] = "activo"
            # INSERT INTO jugadores(...) VALUES(...);
            response = self.supabase.table("jugadores").insert(datos).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 207: %s", error)
            print(f"ERROR 207: {str(error)}")
            return []

    def actualizarJugador(self, id_hash: str, datos: dict[str, Any]) -> list[dict[str, Any]]:
        """Editar jugador: actualiza sus datos. No cambia el estado (eso es RF-12)."""
        try:
            id = self.validarHash(id_hash)
            if id is None:
                return []
            datos.pop("estado", None)
            datos.pop("id", None)
            # UPDATE jugadores SET ... WHERE id = ?;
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
            # UPDATE jugadores SET estado = ? WHERE id = ?;
            response = self.supabase.table("jugadores").update({"estado": estado}).eq("id", id).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 208: %s", error)
            print(f"ERROR 208: {str(error)}")
            return []

    def obtenerAsistencias(self) -> list[dict[str, Any]]:
        """Asistencias de todos los jugadores, de la más reciente a la más antigua."""
        try:
            # SELECT * FROM asistencias ORDER BY entrenamiento_id DESC;
            response = self.supabase.table("asistencias").select("*").order("entrenamiento_id", desc=True).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 209: %s", error)
            print(f"ERROR 209: {str(error)}")
            return []


if __name__ == "__main__":
    model_jugadores = ModelJugadores()
    print(model_jugadores.obtenerJugadores())
    firma = model_jugadores.generarHash(1)
    print(firma, model_jugadores.validarHash(firma), model_jugadores.validarHash("1:alterado"))
