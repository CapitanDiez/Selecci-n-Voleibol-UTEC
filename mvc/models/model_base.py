import os
from supabase import create_client, Client
from dotenv import load_dotenv
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
import hashlib
import hmac
import logging

# Lee las variables de entorno
load_dotenv()

# Configura el sistema de logging
logger = logging.getLogger(__name__)

# Clave para firmar los id en la URL (RTT05). Nota: no es la mejor opción tenerla aquí
CLAVE_SECRETA = b"voleibol_utec"

DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
                "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


class ModelBase:
    """Conexión a Supabase y firma de ids (RNT02) que comparten todos los modelos."""

    def __init__(self) -> None:
        try:
            self.supabase: Client = create_client(
                os.environ.get("SUPABASE_URL", ""),
                os.environ.get("SUPABASE_KEY", "")
            )
        except Exception as error:
            logger.error("ERROR 900: %s", error)
            print(f"ERROR 900: {str(error)}")

    def generarHash(self, id: int) -> str:
        """RNT02: regresa 'id:firma' con HMAC-SHA256."""
        try:
            mensaje = str(id).encode("utf-8")
            firma = hmac.new(CLAVE_SECRETA, mensaje, hashlib.sha256).hexdigest()
            return f"{id}:{firma}"
        except Exception as error:
            logger.error("ERROR 901: %s", error)
            print(f"ERROR 901: {str(error)}")
            return ""

    def validarHash(self, hash_a_validar: str) -> int | None:
        """RNT02: si la firma es correcta regresa el id; si fue alterada regresa None."""
        try:
            id_str, sep, _ = hash_a_validar.partition(":")
            if sep and id_str.isdigit():
                esperado = self.generarHash(int(id_str))
                if hmac.compare_digest(esperado, hash_a_validar):
                    return int(id_str)
            return None
        except Exception as error:
            logger.error("ERROR 902: %s", error)
            print(f"ERROR 902: {str(error)}")
            return None


# ===== Funciones de fechas =====

def hoy() -> date:
    """Fecha de hoy en la hora de México (Codespaces trabaja en UTC)."""
    try:
        return datetime.now(ZoneInfo("America/Mexico_City")).date()
    except Exception:
        return date.today()


def lunesDeSemana(fecha: date) -> date:
    """Regresa el lunes de la semana de esa fecha."""
    return fecha - timedelta(days=fecha.weekday())


def aFecha(texto: str) -> date | None:
    """Convierte 'AAAA-MM-DD' en date; si no es válida regresa None."""
    try:
        return date.fromisoformat(texto[:10])
    except Exception:
        return None


def fechaCorta(texto: str) -> str:
    """'2026-11-03' -> '3 nov'"""
    fecha = aFecha(texto)
    if fecha is None:
        return texto
    return f"{fecha.day} {MESES[fecha.month - 1]}"


def fechaConDia(texto: str) -> str:
    """'2026-11-03' -> 'Martes 3 nov'"""
    fecha = aFecha(texto)
    if fecha is None:
        return texto
    return f"{DIAS[fecha.weekday()]} {fecha.day} {MESES[fecha.month - 1]}"


def fechaLarga(texto: str) -> str:
    """'2026-11-03' -> 'Martes 3 de noviembre'"""
    fecha = aFecha(texto)
    if fecha is None:
        return texto
    return f"{DIAS[fecha.weekday()]} {fecha.day} de {MESES_LARGOS[fecha.month - 1]}"


def hora(texto: str) -> str:
    """'16:30:00' -> '16:30'"""
    return texto[:5]
