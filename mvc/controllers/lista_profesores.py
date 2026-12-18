import web
import logging
from typing import Any
from mvc.models.auth_users import AuthUsers
from mvc.models.model_fotos import FOTO_DEFAULT

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

ROLES = ["coordinacion"]


class ListaProfesores:
    """Plantilla de profesores registrados desde coordinación."""

    def GET(self):
        auth_users = AuthUsers()
        if not auth_users.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")  # type: ignore
        if not auth_users.tieneRol(ROLES):
            return render.sin_permiso()  # type: ignore

        parametros = web.input(buscar="")
        buscar = str(parametros.buscar).strip()

        try:
            todos = auth_users.obtenerProfesores()
            filtrados = auth_users.obtenerProfesores(buscar=buscar) if buscar != "" else todos

            lista: list[dict[str, Any]] = []
            for prof in filtrados:
                item = dict(prof)
                item["id_hash"] = auth_users.generarHash(prof["id"])
                item["foto"] = FOTO_DEFAULT
                if item.get("matricula", "") == "" and "@" in item.get("email", ""):
                    item["matricula"] = item["email"].split("@")[0]
                lista.append(item)

            activos = len([p for p in todos if p.get("activo", True)])
            bajas = len(todos) - activos

            datos = {
                "total": len(todos),
                "activos": activos,
                "bajas": bajas,
            }

            return render.lista_profesores(lista, datos, buscar)  # type: ignore
        except Exception as error:
            logger.error("ERROR 508: %s", error)
            print(f"ERROR 508: {str(error)}")
            datos_vacios = {"total": 0, "activos": 0, "bajas": 0}
            return render.lista_profesores([], datos_vacios, buscar)  # type: ignore
        