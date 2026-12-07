from typing import Any, cast
from datetime import date, timedelta
import logging
from mvc.models.model_base import ModelBase

# Configura el sistema de logging
logger = logging.getLogger(__name__)

MAXIMO_CONVOCADOS = 12


class ModelPartidos(ModelBase):
    """Partidos (RF-07), competencias (RF-08), disponibilidad (RF-16) y convocatorias (RF-17)."""

    # ===== Competencias =====

    def obtenerCompetencias(self) -> list[dict[str, Any]]:
        try:
            # SELECT * FROM competencias ORDER BY fecha_inicio;
            response = self.supabase.table("competencias").select("*").order("fecha_inicio").execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 701: %s", error)
            print(f"ERROR 701: {str(error)}")
            return []

    def buscarCompetencia(self, id_hash: str) -> list[dict[str, Any]]:
        try:
            id = self.validarHash(id_hash)
            if id is None:
                return []
            # SELECT * FROM competencias WHERE id = ?;
            response = self.supabase.table("competencias").select("*").eq("id", id).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 702: %s", error)
            print(f"ERROR 702: {str(error)}")
            return []

    def insertarCompetencia(self, nombre: str, tipo: str, fecha_inicio: str, fecha_fin: str) -> list[dict[str, Any]]:
        """RF-08: registra una liga o un torneo."""
        try:
            datos = {"nombre": nombre, "tipo": tipo, "fecha_inicio": fecha_inicio, "fecha_fin": fecha_fin}
            # INSERT INTO competencias(...) VALUES(...);
            response = self.supabase.table("competencias").insert(datos).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 703: %s", error)
            print(f"ERROR 703: {str(error)}")
            return []

    def actualizarFechas(self, competencia_id: int, fecha_inicio: str, fecha_fin: str) -> list[dict[str, Any]]:
        """Cambia las fechas de una competencia (por ejemplo, si se mueve el regional)."""
        try:
            datos = {"fecha_inicio": fecha_inicio, "fecha_fin": fecha_fin}
            # UPDATE competencias SET fecha_inicio = ?, fecha_fin = ? WHERE id = ?;
            response = self.supabase.table("competencias").update(datos).eq("id", competencia_id).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 711: %s", error)
            print(f"ERROR 711: {str(error)}")
            return []

    # ===== Partidos =====

    def obtenerPartidos(self) -> list[dict[str, Any]]:
        try:
            # SELECT * FROM partidos ORDER BY fecha DESC;
            response = self.supabase.table("partidos").select("*").order("fecha", desc=True).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 704: %s", error)
            print(f"ERROR 704: {str(error)}")
            return []

    def buscarPartido(self, id_hash: str) -> list[dict[str, Any]]:
        try:
            id = self.validarHash(id_hash)
            if id is None:
                return []
            # SELECT * FROM partidos WHERE id = ?;
            response = self.supabase.table("partidos").select("*").eq("id", id).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 705: %s", error)
            print(f"ERROR 705: {str(error)}")
            return []

    def insertarPartido(self, datos: dict[str, Any]) -> list[dict[str, Any]]:
        """RF-07: guarda rival, fecha, sets y resultado."""
        try:
            # INSERT INTO partidos(...) VALUES(...);
            response = self.supabase.table("partidos").insert(datos).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 706: %s", error)
            print(f"ERROR 706: {str(error)}")
            return []

    # ===== Disponibilidad (RF-16) =====

    def obtenerDisponibilidad(self) -> list[dict[str, Any]]:
        try:
            # SELECT * FROM disponibilidad;
            response = self.supabase.table("disponibilidad").select("*").execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 707: %s", error)
            print(f"ERROR 707: {str(error)}")
            return []

    def guardarDisponibilidad(self, partido_id: int, registros: list[dict[str, Any]]) -> bool:
        """Reemplaza la disponibilidad de un partido por la nueva."""
        try:
            # DELETE FROM disponibilidad WHERE partido_id = ?;
            self.supabase.table("disponibilidad").delete().eq("partido_id", partido_id).execute()
            if registros != []:
                # INSERT INTO disponibilidad(partido_id, jugador_id, puede_asistir) VALUES (...);
                self.supabase.table("disponibilidad").insert(registros).execute()
            return True
        except Exception as error:
            logger.error("ERROR 708: %s", error)
            print(f"ERROR 708: {str(error)}")
            return False

    # ===== Convocatorias (RF-17) =====

    def obtenerConvocatorias(self) -> list[dict[str, Any]]:
        try:
            # SELECT * FROM convocatorias;
            response = self.supabase.table("convocatorias").select("*").execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 709: %s", error)
            print(f"ERROR 709: {str(error)}")
            return []

    def guardarConvocatoria(self, competencia_id: int, quitar: list[int], agregar: list[int]) -> bool:
        """Quita a los jugadores de la rama que ya estaban y guarda la nueva convocatoria."""
        try:
            for jugador_id in quitar:
                # DELETE FROM convocatorias WHERE competencia_id = ? AND jugador_id = ?;
                self.supabase.table("convocatorias").delete().eq("competencia_id", competencia_id).eq("jugador_id", jugador_id).execute()
            registros = []
            for jugador_id in agregar:
                registros.append({"competencia_id": competencia_id, "jugador_id": jugador_id})
            if registros != []:
                # INSERT INTO convocatorias(competencia_id, jugador_id) VALUES (...);
                self.supabase.table("convocatorias").insert(registros).execute()
            return True
        except Exception as error:
            logger.error("ERROR 710: %s", error)
            print(f"ERROR 710: {str(error)}")
            return False


def calcularResultado(sets: str) -> tuple[str | None, str]:
    """
    RF-07: recibe '25-19, 25-22, 25-18' y regresa ('ganado' | 'perdido', mensaje de error).
    Gana quien gane más sets. Si el texto está vacío, el partido queda programado (None).
    """
    texto = sets.strip()
    if texto == "":
        return None, ""
    ganados = 0
    perdidos = 0
    for un_set in texto.split(","):
        partes = un_set.strip().split("-")
        if len(partes) != 2 or not partes[0].strip().isdigit() or not partes[1].strip().isdigit():
            return None, "Escribe los sets como 25-19, 25-22, 25-18 (nuestros puntos - rival)."
        nuestros = int(partes[0])
        rival = int(partes[1])
        if nuestros == rival:
            return None, "Un set no puede terminar empatado."
        if nuestros > rival:
            ganados = ganados + 1
        else:
            perdidos = perdidos + 1
    if ganados == perdidos:
        return None, "El partido no puede quedar empatado en sets."
    if ganados > perdidos:
        return "ganado", ""
    return "perdido", ""


def limiteDisponibilidad(fecha_partido: date) -> date:
    """RF-16: los cambios se permiten hasta el sábado anterior al partido."""
    dias = (fecha_partido.weekday() - 5) % 7
    if dias == 0:
        dias = 7
    return fecha_partido - timedelta(days=dias)
