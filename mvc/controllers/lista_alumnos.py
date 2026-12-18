import logging
import os
import unicodedata
import web
from mvc.models.auth_users import AuthUsers
from mvc.models.model_alumnos import ModelAlumnos

logger = logging.getLogger(__name__)

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})

ROLES = ["entrenador", "capitan", "coordinacion"]
PERIODOS = ["SEP-DIC", "ENE-ABR", "MAY-AGO"]
ANIOS = [str(a) for a in range(2020, 2036)]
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


def _norm_periodo(val):
    s = _norm(val).replace(" ", "")
    if "sep" in s or "dic" in s or s == "3":
        return "SEP-DIC"
    if "ene" in s or "abr" in s or s == "1":
        return "ENE-ABR"
    if "may" in s or "ago" in s or s == "2":
        return "MAY-AGO"
    return str(val or "").strip().upper()


def _foto_valida(ruta):
    r = str(ruta or "").strip()
    if not r:
        return "/static/fotos/default.png"
    if r.startswith(("http://", "https://")):
        return r
    web_path = r if r.startswith("/") else (f"/{r}" if r.startswith("static/") else f"/static/fotos/{r}")
    disk_path = os.path.join(os.getcwd(), web_path.lstrip("/").replace("/", os.sep))
    return web_path if os.path.isfile(disk_path) else "/static/fotos/default.png"


def _calcular_asistencias_desde_bd(cli):
    """Calcula el porcentaje real de asistencia indexado por id y por matrícula."""
    if cli is None:
        return {}

    tablas_candidatas = (
        "asistencias",
        "asistencia",
        "asistencias_alumnos",
        "alumno_asistencias",
        "pase_lista",
        "pases_lista",
        "registro_asistencias",
        "historial_asistencias",
    )

    for tabla in tablas_candidatas:
        try:
            resp = cli.table(tabla).select("*").execute()
            filas = resp.data if hasattr(resp, "data") and isinstance(resp.data, list) else []
            if not filas:
                continue

            conteo = {}
            for f in filas:
                claves_id = []
                for k_id in ("id_jugador", "jugador_id", "id_alumno", "alumno_id", "id_usuario", "usuario_id", "matricula"):
                    v = f.get(k_id)
                    if v not in (None, ""):
                        claves_id.append(str(v).strip())
                if not claves_id:
                    continue

                val_asist = None
                for k_val in ("asistio", "presente", "asistencia", "estado", "estatus", "valor", "tipo"):
                    if k_val in f and f.get(k_val) is not None:
                        val_asist = f.get(k_val)
                        break

                if isinstance(val_asist, bool):
                    presente = val_asist
                elif isinstance(val_asist, (int, float)):
                    presente = val_asist == 1
                else:
                    txt = _norm(val_asist)
                    presente = txt in ("1", "true", "t", "si", "sí", "asistio", "presente", "justificado", "justificada", "retardo", "a")

                for key in claves_id:
                    if key not in conteo:
                        conteo[key] = {"total": 0, "presentes": 0}
                    conteo[key]["total"] += 1
                    if presente:
                        conteo[key]["presentes"] += 1

            porcentajes = {}
            for key, datos in conteo.items():
                if datos["total"] > 0:
                    porcentajes[key] = round((datos["presentes"] * 100) / datos["total"])
            if porcentajes:
                return porcentajes
        except Exception:
            continue
    return {}


def _resolver_id_edicion(modelo, item):
    for clave in ("id_hash", "id_cifrado", "hash", "token"):
        val = item.get(clave)
        if val not in (None, ""):
            return str(val)

    raw_id = item.get("id") if item.get("id") not in (None, "") else item.get("id_alumno")
    if raw_id in (None, ""):
        return ""

    for fn_name in ("generarHash", "crearHash", "firmarId", "hashId", "cifrarId", "encriptarId", "codificarId", "encode_id"):
        fn = getattr(modelo, fn_name, None)
        if callable(fn):
            try:
                cod = fn(raw_id)
                if cod:
                    return str(cod)
            except Exception:
                continue

    return str(raw_id)


class ListaAlumnos:
    def GET(self):
        auth = AuthUsers()
        if not auth.sesionValida():
            return render_login.login("Inicie sesión para continuar", "error")
        if not auth.tieneRol(ROLES):
            return render.sin_permiso()

        sesion = web.config.sesion
        rol = str(sesion.get("rol", "")).strip()

        q = web.input(buscar="", rama="", estado="", taller="", periodo="", turno="", anio="")
        filtros = {
            "buscar": str(q.buscar).strip(),
            "rama": str(q.rama).strip(),
            "estado": str(q.estado).strip(),
            "taller": str(q.taller).strip(),
            "periodo": _norm_periodo(q.periodo) if str(q.periodo).strip() else "",
            "turno": str(q.turno).strip(),
            "anio": str(q.anio).strip(),
        }

        modelo = ModelAlumnos()
        crudos = modelo.obtenerAlumnos(
            rama="" if rol == "coordinacion" else filtros["rama"],
            estado="",
            buscar=filtros["buscar"],
        )

        cli = getattr(modelo, "supabase", None)
        asistencias_bd = _calcular_asistencias_desde_bd(cli)

        todos = []
        turnos_set = set()

        for r in crudos:
            item = dict(r) if isinstance(r, dict) else dict(r.items())
            item["foto"] = _foto_valida(item.get("foto"))

            cuatri_raw = item.get("cuatrimestre")
            item["cuatri_fmt"] = f"{cuatri_raw}°" if cuatri_raw not in (None, "") else "—"

            pos_raw = str(item.get("posicion") or "").replace(".capitalize()", "").strip()
            item["pos_fmt"] = pos_raw.capitalize() if pos_raw else "—"

            num_raw = item.get("numero_playera")
            if num_raw in (None, ""):
                num_raw = item.get("numero")
            item["num_fmt"] = f"#{num_raw}" if num_raw not in (None, "") else "—"

            posibles_claves = [
                str(item.get("id") or "").strip(),
                str(item.get("id_alumno") or "").strip(),
                str(item.get("matricula") or "").strip(),
            ]
            asist_encontrada = None
            for ck in posibles_claves:
                if ck and ck in asistencias_bd:
                    asist_encontrada = asistencias_bd[ck]
                    break

            if asist_encontrada is not None:
                asist_num = asist_encontrada
            else:
                asist_val = None
                for k_asist in ("porcentaje_asistencia", "asistencia_porcentaje", "asistencia", "pct_asistencia"):
                    if item.get(k_asist) not in (None, ""):
                        asist_val = item.get(k_asist)
                        break
                if asist_val is not None:
                    try:
                        asist_num = int(round(float(asist_val)))
                    except (TypeError, ValueError):
                        asist_num = 100
                else:
                    asist_num = 100

            item["asist_num"] = max(0, min(100, asist_num))

            est_norm = _norm(item.get("estado") or item.get("estatus") or "activo")
            if est_norm == "baja" or item.get("activo") is False or item.get("activo") == 0:
                item["estado_fmt"] = "baja"
            elif est_norm in ("posible_baja", "posible baja") or item["asist_num"] < 80:
                item["estado_fmt"] = "posible_baja"
            else:
                item["estado_fmt"] = "activo"

            item["id_edit"] = _resolver_id_edicion(modelo, item)

            turno_val = str(item.get("turno") or "").strip()
            if turno_val:
                turnos_set.add(turno_val.capitalize())

            todos.append(item)

        filtrados = []
        for a in todos:
            if filtros["estado"] == "activos" and a["estado_fmt"] not in ("activo", "posible_baja"):
                continue
            if filtros["estado"] == "posible_baja" and a["estado_fmt"] != "posible_baja":
                continue
            if filtros["estado"] == "baja" and a["estado_fmt"] != "baja":
                continue

            if rol == "coordinacion":
                if filtros["taller"] and _norm(a.get("taller") or a.get("deporte")) != _norm(filtros["taller"]):
                    continue
                if filtros["periodo"] and _norm_periodo(a.get("periodo")) != filtros["periodo"]:
                    continue
                if filtros["turno"] and _norm(a.get("turno")) != _norm(filtros["turno"]):
                    continue
                if filtros["anio"]:
                    anio_reg = str(a.get("anio") or a.get("fecha_registro") or a.get("created_at") or "")
                    if filtros["anio"] not in anio_reg:
                        continue

            filtrados.append(a)

        base = filtrados if any(filtros.values()) else todos
        activos = sum(1 for a in base if a["estado_fmt"] in ("activo", "posible_baja"))
        posible_baja = sum(1 for a in base if a["estado_fmt"] == "posible_baja")
        asist_vals = [a["asist_num"] for a in base if a["estado_fmt"] != "baja"]
        prom_asist = round(sum(asist_vals) / len(asist_vals)) if asist_vals else 0

        resumen = {
            "total": len(base),
            "activos": activos,
            "asistencia": prom_asist,
            "posible_baja": posible_baja,
        }

        catalogos = {
            "talleres": TALLERES,
            "periodos": PERIODOS,
            "turnos": sorted(turnos_set) if turnos_set else ["Matutino", "Vespertino"],
            "anios": ANIOS,
        }

        return render.lista_alumnos(filtrados, filtros, resumen, catalogos)
    