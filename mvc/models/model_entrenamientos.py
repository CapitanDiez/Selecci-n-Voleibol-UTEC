from typing import Any, cast
from datetime import date, timedelta
import logging
from mvc.models.model_base import ModelBase

logger = logging.getLogger(__name__)

HORARIO_FIJO: list[dict[str, Any]] = [
    {"dia": 0, "inicio": "13:00", "fin": "15:00"},
    {"dia": 1, "inicio": "16:30", "fin": "18:00"},
    {"dia": 3, "inicio": "16:30", "fin": "18:00"},
    {"dia": 4, "inicio": "08:30", "fin": "10:30"},
]

DIA_EXTRA = 5
HORA_EXTRA_INICIO = "13:00"
HORA_EXTRA_FIN = "16:00"

RAMAS: list[str] = ["femenil", "varonil"]


class ModelEntrenamientos(ModelBase):
    """Entrenamientos: horario fijo (RF-15) y entrenamientos extra (RF-04)."""

    def obtenerEntrenamientos(self, desde: str, hasta: str) -> list[dict[str, Any]]:
        try:
            response = self.supabase.table("entrenamientos").select("*").gte("fecha", desde).lte("fecha", hasta).order("fecha").order("hora_inicio").execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 401: %s", error)
            print(f"ERROR 401: {str(error)}")
            return []

    def buscarEntrenamiento(self, id_hash: str) -> list[dict[str, Any]]:
        try:
            id = self.validarHash(id_hash)
            if id is None:
                return []
            response = self.supabase.table("entrenamientos").select("*").eq("id", id).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 402: %s", error)
            print(f"ERROR 402: {str(error)}")
            return []

    def hayEmpalme(self, fecha: str, inicio: str, fin: str, rama: str) -> bool:
        try:
            response = self.supabase.table("entrenamientos").select("*").eq("fecha", fecha).eq("rama", rama).eq("estado", "programado").execute()
            for otro in response.data or []:
                if inicio < otro["hora_fin"][:5] and fin > otro["hora_inicio"][:5]:
                    return True
            return False
        except Exception as error:
            logger.error("ERROR 403: %s", error)
            print(f"ERROR 403: {str(error)}")
            return True

    def insertarEntrenamiento(self, fecha: str, inicio: str, fin: str, rama: str, tipo: str) -> list[dict[str, Any]]:
        try:
            datos = {
                "fecha": fecha,
                "hora_inicio": inicio,
                "hora_fin": fin,
                "rama": rama,
                "tipo": tipo,
                "estado": "programado",
            }
            response = self.supabase.table("entrenamientos").insert(datos).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 404: %s", error)
            print(f"ERROR 404: {str(error)}")
            return []

    def cancelarEntrenamiento(self, id_hash: str) -> list[dict[str, Any]]:
        try:
            id = self.validarHash(id_hash)
            if id is None:
                return []
            response = self.supabase.table("entrenamientos").update({"estado": "cancelado"}).eq("id", id).execute()
            return cast(list[dict[str, Any]], response.data or [])
        except Exception as error:
            logger.error("ERROR 405: %s", error)
            print(f"ERROR 405: {str(error)}")
            return []

    def generarSemana(self, lunes: date) -> int:
        creados = 0
        try:
            viernes = lunes + timedelta(days=4)
            existentes = self.obtenerEntrenamientos(lunes.isoformat(), viernes.isoformat())
            for clase in HORARIO_FIJO:
                fecha = (lunes + timedelta(days=clase["dia"])).isoformat()
                for rama in RAMAS:
                    ya_existe = False
                    for e in existentes:
                        if e["fecha"] == fecha and e["rama"] == rama and e["hora_inicio"][:5] == clase["inicio"]:
                            ya_existe = True
                    if not ya_existe:
                        if self.insertarEntrenamiento(fecha, clase["inicio"], clase["fin"], rama, "fijo") != []:
                            creados = creados + 1
            if creados > 0:
                logger.info("RF-15: se crearon %s entrenamientos de la semana del %s", creados, lunes)
        except Exception as error:
            logger.error("ERROR 406: %s", error)
            print(f"ERROR 406: {str(error)}")
        return creados
    