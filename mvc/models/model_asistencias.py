from typing import Any, cast
import logging
from mvc.models.model_base import ModelBase

logger = logging.getLogger(__name__)


class ModelAsistencias(ModelBase):
    """Asistencias: registro (RF-05), sin duplicados (RF-14) y cálculos (RF-06, RF-13)."""

    def obtenerAsistencias(self) -> list[dict[str, Any]]:
        """Todas las asistencias, de la más reciente a la más antigua."""
        try:
            response = self.supabase.table("asistencias").select("*").order("entrenamiento_id", desc=True).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 601: %s", error)
            print(f"ERROR 601: {str(error)}")
            return []

    def asistenciasDeEntrenamiento(self, entrenamiento_id: int) -> list[dict[str, Any]]:
        try:
            response = self.supabase.table("asistencias").select("*").eq("entrenamiento_id", entrenamiento_id).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 602: %s", error)
            print(f"ERROR 602: {str(error)}")
            return []

    def existeAsistencia(self, entrenamiento_id: int, alumno_id: int) -> bool:
        """RF-14: revisa si ese alumno ya tiene registro en ese entrenamiento."""
        try:
            response = self.supabase.table("asistencias").select("id").eq("entrenamiento_id", entrenamiento_id).eq("jugador_id", alumno_id).execute()
            return response.data != []
        except Exception as error:
            logger.error("ERROR 603: %s", error)
            print(f"ERROR 603: {str(error)}")
            return True

    def insertarAsistencias(self, registros: list[dict[str, Any]]) -> bool:
        """RF-05: guarda el pase de lista completo de un entrenamiento."""
        try:
            self.supabase.table("asistencias").insert(registros).execute()
            return True
        except Exception as error:
            logger.error("ERROR 604: %s", error)
            print(f"ERROR 604: {str(error)}")
            return False


LIMITE_ASISTENCIA = 80


def resumenAlumno(registros: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Calcula los datos de un alumno con sus registros de asistencia
    (deben venir del más reciente al más antiguo).
    """
    presentes = 0
    faltas = 0
    justificadas = 0
    for registro in registros:
        if registro["estado"] == "presente":
            presentes = presentes + 1
        elif registro["estado"] == "falta":
            faltas = faltas + 1
        else:
            justificadas = justificadas + 1

    total = len(registros)
    asistencia = 100.0
    porcentaje = 0
    if total > 0:
        asistencia = (presentes + justificadas) * 100 / total
        porcentaje = int(asistencia)

    cumple_asistencia = asistencia >= LIMITE_ASISTENCIA

    ultimos = registros[:12]
    asistio_ultimos = False
    for registro in ultimos:
        if registro["estado"] == "presente":
            asistio_ultimos = True
    posible_baja = (not cumple_asistencia) or (len(ultimos) == 12 and not asistio_ultimos)

    return {
        "presentes": presentes,
        "faltas": faltas,
        "justificadas": justificadas,
        "total": total,
        "porcentaje": porcentaje,
        "cumple_asistencia": cumple_asistencia,
        "posible_baja": posible_baja,
    }
