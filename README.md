# Gestor de la Selección de Voleibol · UTEC Tulancingo

Módulo **Acceso y gestión de jugadores** (`app.py`): RF-01, RF-02, RF-11, RF-12, RF-20,
más RF-06, RF-09 y RF-13 en la pantalla de Lista de jugadores.

Sigue la especificación del profe: MVC con controladores de acción única, Supabase Auth,
sesiones validadas contra `sesiones_abiertas`, IDs firmados con HMAC-SHA256 en la URL,
tipado, `try/except` con errores numerados, `logging` y fotos en `static/fotos/`.

## 1. Base de datos

1. Si aún no existen, crea las tablas del equipo (script `gestor_voleibol.sql`).
2. Ejecuta **`sql/ajustes_voleibol.sql`** en Supabase > SQL Editor (una sola vez). Hace esto:
   - Agrega `email` a `usuarios` y quita `contrasena` (la contraseña ahora la guarda Supabase Auth).
   - Crea la tabla `sesiones_abiertas`.
   - Agrega `foto` a `jugadores`.
3. En Supabase > **Authentication > Users > Add user**, crea los 3 usuarios con **los mismos emails**
   que pusiste en la tabla `usuarios` y márcalos como confirmados (*Auto Confirm User*).

## 2. Ejecutar

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 app.py
```

Crea un `.env` con `SUPABASE_URL` y `SUPABASE_KEY`.

## 3. Rutas

| Ruta | Controlador | Quién entra | RF |
|---|---|---|---|
| `/login` | `login.py` | Todos | RF-01 |
| `/cerrar_sesion` | `cerrar_sesion.py` | Todos | — |
| `/` | `index.py` | Con sesión | — |
| `/lista_jugadores` | `lista_jugadores.py` | Los 3 roles | RF-06, RF-09, RF-13 |
| `/insertar_jugador` | `insertar_jugador.py` | Entrenador, capitán | RF-02, RF-11 |
| `/cambiar_estado_jugador/id:HASH` | `cambiar_estado_jugador.py` | Entrenador | RF-12 |
| `/entrenamientos` | `entrenamientos.py` | Entrenador | RF-04, RF-15 |
| `/cancelar_entrenamiento/id:HASH` | `cancelar_entrenamiento.py` | Entrenador | — |
| `/pase_lista` | `pase_lista.py` | Entrenador, capitán | RF-03, RF-05, RF-14 |
| `/historial_asistencias` | `historial_asistencias.py` | Entrenador | RF-06, RF-13 |
| `/partidos` | `partidos.py` | Entrenador, capitán | RF-09 |
| `/registrar_competencia` | `registrar_competencia.py` | Entrenador | RF-08 |
| `/registrar_partido` | `registrar_partido.py` | Entrenador | RF-07 |
| `/disponibilidad/id:HASH` | `disponibilidad.py` | Capitán, entrenador | RF-16 |
| `/convocatoria/id:HASH` | `convocatoria.py` | Entrenador | RF-17 |
| `/reportes` | `reportes.py` | Entrenador, coordinación | RF-10, RF-18, RF-19 |

RF-20 (permisos por rol): el menú de `template.html` solo muestra lo de cada rol y cada controlador
lo vuelve a revisar con `tieneRol()`. Si alguien escribe la URL a mano, ve `sin_permiso.html`.

### Notas

- **RF-15:** web.py no tiene un reloj que se ejecute solo el lunes a las 00:00. Los entrenamientos
  fijos de la semana se crean la primera vez que alguien abre Entrenamientos o Pase de lista esa semana
  (`generarSemana()` en `model_entrenamientos.py`), y nunca se duplican.
- **RF-19:** "Descargar PDF" usa la impresión del navegador (`window.print()`); en el cuadro de
  impresión se elige "Guardar como PDF". El CSS oculta el menú al imprimir.
- **Modelos:** `model_base.py` tiene la conexión a Supabase y `generarHash`/`validarHash`;
  los demás modelos heredan de `ModelBase`.
- **Errores:** `1xx` sesiones · `2xx` jugadores · `3xx` fotos · `4xx` entrenamientos ·
  `5xx` controladores · `6xx` asistencias · `7xx` partidos · `9xx` base.

## 4. Para el resto del equipo

Cada controlador privado debe empezar así (RNT01 y RF-20). Igual que en el repo del profe,
no se usan redirecciones: si no hay sesión se muestra el login, y si el rol no tiene permiso
se muestra `sin_permiso.html`.

```python
from mvc.models.auth_users import AuthUsers

render_login = web.template.render("mvc/views")
render = web.template.render("mvc/views", base="template", globals={"web": web})

def GET(self):
    auth_users = AuthUsers()
    if not auth_users.sesionValida():
        return render_login.login("Inicie sesión para continuar", "error")
    if not auth_users.tieneRol(["entrenador"]):   # roles que pueden entrar
        return render.sin_permiso()
```

El `globals={"web": web}` es para que el menú y el usuario de `template.html` funcionen.

Para firmar ids en la URL, usar `generarHash` / `validarHash` (como en `model_jugadores.py`).

Rangos de errores: `1xx` sesiones · `2xx` jugadores · `3xx` fotos · `5xx` controladores.
