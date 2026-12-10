import os
import logging
from typing import Any, cast
from supabase import create_client, Client
from dotenv import load_dotenv
from mvc.models.model_base import ModelBase

load_dotenv()

logger = logging.getLogger(__name__)


def resumenAlumno(registros: list[dict[str, Any]]) -> dict[str, int]:
    """Calcula totales y porcentaje de asistencia de un alumno a partir de sus registros."""
    total = len(registros)
    if total == 0:
        return {"total": 0, "presentes": 0, "faltas": 0, "justificadas": 0, "porcentaje": 100}

    presentes = len([r for r in registros if r.get("estado") in ["presente", "asistio"]])
    justificadas = len([r for r in registros if r.get("estado") == "justificado"])
    faltas = total - presentes - justificadas
    porcentaje = round(((presentes + justificadas) / total) * 100)

    return {
        "total": total,
        "presentes": presentes,
        "faltas": faltas,
        "justificadas": justificadas,
        "porcentaje": porcentaje,
    }


class ModelAsistencias(ModelBase):
    """Consultas y cálculo de asistencia de alumnos en Supabase (tabla 'asistencias')."""

    def __init__(self) -> None:
        super().__init__()
        try:
            self.supabase: Client = create_client(
                os.environ.get("SUPABASE_URL", ""),
                os.environ.get("SUPABASE_KEY", "")
            )
        except Exception as error:
            logger.error("ERROR 300: %s", error)
            print(f"ERROR 300: {str(error)}")

    def obtenerAsistencias(self, entrenamiento_id: int | None = None, jugador_id: int | None = None) -> list[dict[str, Any]]:
        """Obtiene registros de asistencia filtrados por entrenamiento o alumno."""
        try:
            query = self.supabase.table("asistencias").select("*")
            if entrenamiento_id is not None:
                query = query.eq("entrenamiento_id", entrenamiento_id)
            if jugador_id is not None:
                query = query.eq("jugador_id", jugador_id)
            response = query.execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 301: %s", error)
            print(f"ERROR 301: {str(error)}")
            return []

    def registrarAsistencia(self, datos: dict[str, Any]) -> list[dict[str, Any]]:
        """Registra un pase de lista en la tabla asistencias."""
        try:
            response = self.supabase.table("asistencias").insert(datos).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 302: %s", error)
            print(f"ERROR 302: {str(error)}")
            return []

    def actualizarAsistencia(self, id_asistencia: int, datos: dict[str, Any]) -> list[dict[str, Any]]:
        """Actualiza el estado o justificación de una asistencia."""
        try:
            response = self.supabase.table("asistencias").update(datos).eq("id", id_asistencia).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 303: %s", error)
            print(f"ERROR 303: {str(error)}")
            return []

    def calcularPorcentaje(self, jugador_id: int) -> int:
        """Calcula el porcentaje de asistencia de un alumno (100% si aún no tiene asistencias registradas)."""
        try:
            registros = self.obtenerAsistencias(jugador_id=jugador_id)
            return resumenAlumno(registros)["porcentaje"]
        except Exception as error:
            logger.error("ERROR 305: %s", error)
            print(f"ERROR 305: {str(error)}")
            return 100
        