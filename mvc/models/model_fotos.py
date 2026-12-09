import os
import time
import logging
import hashlib

# Configura el sistema de logging
logger = logging.getLogger(__name__)

CARPETA_FOTOS = "static/fotos/"
CARPETA_FOTOS_PERFIL = os.path.join(CARPETA_FOTOS, "perfiles")
MAX_FOTO_PERFIL = 2 * 1024 * 1024
EXTENSIONES = [".jpg", ".jpeg", ".png", ".webp"]
FOTO_DEFAULT = "default.png"


class ModelFotos:
    """RTT04: guarda y borra las fotos de los jugadores en static/fotos/."""

    def extensionValida(self, nombre_archivo: str) -> bool:
        """Solo acepta .jpg, .jpeg, .png y .webp."""
        try:
            extension = os.path.splitext(nombre_archivo)[1].lower()
            return extension in EXTENSIONES
        except Exception as error:
            logger.error("ERROR 301: %s", error)
            print(f"ERROR 301: {str(error)}")
            return False

    def guardarFoto(self, archivo) -> str | None:
        """
        Guarda la imagen con un timestamp al inicio para evitar nombres repetidos.
        Regresa el nombre con el que se guardó, o None si falla.
        """
        try:
            nombre_original = os.path.basename(archivo.filename)
            nombre = f"{int(time.time())}_{nombre_original.replace(' ', '_')}"
            with open(CARPETA_FOTOS + nombre, "wb") as destino:
                destino.write(archivo.file.read())
            return nombre
        except Exception as error:
            logger.error("ERROR 302: %s", error)
            print(f"ERROR 302: {str(error)}")
            return None

    def _prefijoFotoPerfil(self, email: str) -> str:
        return hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()[:24]

    def obtenerFotoPerfil(self, email: str) -> str | None:
        """Devuelve el nombre del archivo privado al perfil, si ya tiene foto."""
        try:
            if not os.path.isdir(CARPETA_FOTOS_PERFIL):
                return None
            prefijo = self._prefijoFotoPerfil(email) + "_"
            archivos = [
                os.path.join(CARPETA_FOTOS_PERFIL, nombre)
                for nombre in os.listdir(CARPETA_FOTOS_PERFIL)
                if nombre.startswith(prefijo) and self.extensionValida(nombre)
            ]
            if not archivos:
                return None
            ruta = max(archivos, key=os.path.getmtime)
            return os.path.basename(ruta)
        except Exception as error:
            logger.error("ERROR 304 al buscar foto de perfil: %s", error)
            return None

    def guardarFotoPerfil(self, archivo, email: str) -> str | None:
        """Valida y guarda una foto por cuenta, limitada a 2 MB y con nombre seguro."""
        temporal = None
        try:
            extension = os.path.splitext(os.path.basename(archivo.filename or ""))[1].lower()
            if extension not in EXTENSIONES:
                return None
            contenido = archivo.file.read(MAX_FOTO_PERFIL + 1)
            if not contenido or len(contenido) > MAX_FOTO_PERFIL:
                return None
            imagen_valida = (
                (extension in [".jpg", ".jpeg"] and contenido.startswith(b"\xff\xd8\xff"))
                or (extension == ".png" and contenido.startswith(b"\x89PNG\r\n\x1a\n"))
                or (extension == ".webp" and contenido.startswith(b"RIFF") and contenido[8:12] == b"WEBP")
            )
            if not imagen_valida:
                return None

            os.makedirs(CARPETA_FOTOS_PERFIL, exist_ok=True)
            nombre = f"{self._prefijoFotoPerfil(email)}_{time.time_ns()}{extension}"
            destino = os.path.join(CARPETA_FOTOS_PERFIL, nombre)
            temporal = destino + ".tmp"
            with open(temporal, "wb") as salida:
                salida.write(contenido)
            os.replace(temporal, destino)
            temporal = None

            prefijo = self._prefijoFotoPerfil(email) + "_"
            for anterior in os.listdir(CARPETA_FOTOS_PERFIL):
                ruta_anterior = os.path.join(CARPETA_FOTOS_PERFIL, anterior)
                if anterior.startswith(prefijo) and anterior != nombre and os.path.isfile(ruta_anterior):
                    os.remove(ruta_anterior)
            return nombre
        except Exception as error:
            logger.error("ERROR 305 al guardar foto de perfil: %s", error)
            return None
        finally:
            if temporal and os.path.exists(temporal):
                os.remove(temporal)

    def borrarFoto(self, nombre: str) -> bool:
        """Borra el archivo si existe y no es la imagen por defecto."""
        try:
            ruta = CARPETA_FOTOS + nombre
            if nombre != FOTO_DEFAULT and os.path.exists(ruta):
                os.remove(ruta)
            return True
        except Exception as error:
            logger.error("ERROR 303: %s", error)
            print(f"ERROR 303: {str(error)}")
            return False
