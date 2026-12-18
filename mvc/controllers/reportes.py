import logging
import unicodedata
import web
from mvc.models.auth_users import AuthUsers
from mvc.models.model_alumnos import ModelAlumnos

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

ROLES = ["entrenador", "capitan", "coordinacion"]
TALLERES = [
    "Arte Textil",
    "Artes Visuales",
    "Baile Moderno",
    "Basquetbol",
    "Bordado de Tenangos",
    "Canto y/o Guitarra",
    "Danza Folklórica",
    "Futbol",
    "Popotillo",
    "Taekwondo",
    "Teatro",
    "Voleibol",
]


def _norm(txt):
    s = str(txt or "").strip().lower()
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c))


class Reportes:
    def GET(self):
        auth = AuthUsers()
        if not auth.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")
        if not auth.tieneRol(ROLES):
            return render.sin_permiso()

        q = web.input(taller="")
        taller = str(q.taller).strip()

        modelo = ModelAlumnos()
        crudos = modelo.obtenerAlumnos(rama="", estado="", buscar="")

        alumnos = []
        for r in crudos:
            item = dict(r) if isinstance(r, dict) else dict(r.items())
            if taller and _norm(item.get("taller") or item.get("deporte")) != _norm(taller):
                continue
            alumnos.append(item)

        activos = sum(1 for a in alumnos if _norm(a.get("estado")) == "activo")
        bajas = sum(1 for a in alumnos if _norm(a.get("estado")) == "baja")

        resumen = {
            "total": len(alumnos),
            "activos": activos,
            "bajas": bajas,
        }

        return render.reportes(alumnos, taller, TALLERES, resumen)
    