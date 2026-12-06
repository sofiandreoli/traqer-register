"""Baja los datos para el dashboard de métricas de traQer.

Uso: python3 -I dashboard/actualizar.py

Escribe en dashboard/datos/:
  clockify.json  un registro de horas por fila, en hora de Montevideo
  ia.json        una fila por acción de traqer-skills (la carpeta register/ de este repo)
  cards.json     clave, título, estado y a quién está asignada cada card (Jira hoy, Azure DevOps después)
  corte.json     fecha de corte y semana de inicio del proyecto
y junta esos cuatro, más ceremonias.json y pausas.json, en dashboard/datos.js, que es lo que lee la página.

Variables de entorno:
  CLOCKIFY_API_KEY  obligatoria. Si no está, la busca en ~/.zshrc
  JIRA_EMAIL y JIRA_API_TOKEN  para traer las cards. Si faltan, se deja cards.json como está
"""
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

WORKSPACE = "6ac6ba9c28ab86045715ee09"  # Tesis
# Semana de la primera reunión de seguimiento con Gastón (14/10), primera semana de trabajo real
INICIO = "2026-10-12"
JIRA_SITE = "https://tesis-urudata.atlassian.net"
JIRA_URL = JIRA_SITE + "/browse/"
JIRA_PROJECT = "TES"
DASHBOARD = Path(__file__).resolve().parent
DATOS = DASHBOARD / "datos"
REGISTER = DASHBOARD.parent / "register"
TZ = timezone(timedelta(hours=-3))  # Montevideo, sin horario de verano
# Claves de card: TES-12 en Jira, AB#123 en Azure DevOps
CARD_RE = re.compile(r"\b(?:[A-Z][A-Z0-9]+-\d+|AB#\d+)\b")
# Lo que lee la página, en este orden
FUENTES = ["clockify", "ia", "cards", "corte", "ceremonias", "pausas"]


def api_key():
    key = os.environ.get("CLOCKIFY_API_KEY")
    if key:
        return key
    zshrc = Path.home() / ".zshrc"
    found = re.findall(r"CLOCKIFY_API_KEY=(\S+)", zshrc.read_text()) if zshrc.exists() else []
    if not found:
        sys.exit("Falta CLOCKIFY_API_KEY")
    return found[-1].strip("'\"")


def get(path, key):
    req = urllib.request.Request(
        "https://api.clockify.me/api/v1" + path,
        headers={"X-Api-Key": key, "User-Agent": "traqer-dashboard"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        # 429: el plan gratis de Clockify permite 30 consultas por hora, y cada corrida usa una por integrante más una
        sys.exit(f"Clockify respondió {e.code} en {path}: {e.read()[:300].decode(errors='replace')}")


def hours(iso):
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0.0
    h, mi, s = (int(x or 0) for x in m.groups())
    return round(h + mi / 60 + s / 3600, 2)


NOMBRES = {"agustin": "Agustín", "sofia": "Sofía", "nicolás": "Nicolás",
           "nicolas": "Nicolás", "dodinicolas": "Nicolás", "facundo": "Facundo"}


def persona(name):
    first = name.split()[0].lower()
    return NOMBRES.get(first, first.capitalize())


def monday(d):
    return d - timedelta(days=d.weekday())


def clockify(key):
    users = get(f"/workspaces/{WORKSPACE}/users", key)
    rows = []
    for u in users:
        page = 1
        while True:
            batch = get(
                f"/workspaces/{WORKSPACE}/user/{u['id']}/time-entries"
                f"?hydrated=true&page-size=200&page={page}",
                key,
            )
            for e in batch:
                if not e["timeInterval"].get("end"):
                    continue  # cronómetro corriendo
                start = datetime.fromisoformat(
                    e["timeInterval"]["start"].replace("Z", "+00:00")
                ).astimezone(TZ)
                desc = e.get("description") or ""
                rows.append({
                    "id": e["id"],
                    "fecha": start.date().isoformat(),
                    "semana": monday(start.date()).isoformat(),
                    "persona": persona(u["name"]),
                    "horas": hours(e["timeInterval"]["duration"]),
                    "tipo": (e.get("project") or {}).get("name") or "Sin proyecto",
                    "tarea": (e.get("task") or {}).get("name") or "Sin tarea",
                    "etiquetas": ", ".join(t["name"] for t in e.get("tags") or []),
                    "cards": ", ".join(dict.fromkeys(CARD_RE.findall(desc))),
                    "descripcion": desc,
                })
            if len(batch) < 200:
                break
            page += 1
    rows.sort(key=lambda r: (r["fecha"], r["persona"]))
    return rows


def ia():
    rows = []
    for f in sorted(REGISTER.glob("*/*.jsonl")):
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            tokens = sum(r.get(k) or 0 for k in (
                "input_tokens", "output_tokens",
                "cache_creation_tokens", "cache_read_tokens"))
            rows.append({
                "fecha": datetime.fromisoformat(r["date"].replace("Z", "+00:00"))
                .astimezone(TZ).date().isoformat(),
                "repo": f.parent.name,
                "persona": persona(r["person"]),
                "accion": "/" + r["action"],
                "ticket": str(r.get("ticket") or ""),
                "resultado": r.get("result") or "",
                "motivo": r.get("reason") or "",
                "tokens": tokens,
                "costo_usd": round(r.get("cost_usd") or 0, 4),
                "minutos": round((r.get("duration_s") or 0) / 60, 1),
                "pr": str(r.get("pr") or ""),
            })
    return rows


def cards():
    """Las cards del proyecto TES, o None si no hay credenciales de Jira."""
    email, token = os.environ.get("JIRA_EMAIL"), os.environ.get("JIRA_API_TOKEN")
    if not (email and token):
        return None
    auth = base64.b64encode(f"{email}:{token}".encode()).decode()
    nodes, next_token = [], None
    while True:
        params = {"jql": f"project = {JIRA_PROJECT} ORDER BY key",
                  "fields": "summary,status,assignee", "maxResults": 100}
        if next_token:
            params["nextPageToken"] = next_token
        req = urllib.request.Request(
            JIRA_SITE + "/rest/api/3/search/jql?" + urllib.parse.urlencode(params),
            headers={"Authorization": "Basic " + auth, "Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            page = json.load(r)
        nodes += page.get("issues", [])
        next_token = page.get("nextPageToken")
        if page.get("isLast", True) or not next_token:
            break
    rows = [{
        "clave": n["key"],
        "titulo": n["fields"]["summary"],
        "estado": n["fields"]["status"]["name"],
        "asignado": persona(n["fields"]["assignee"]["displayName"]) if n["fields"].get("assignee") else "",
        "origen": "Jira",
        "url": JIRA_URL + n["key"],
    } for n in nodes if n["key"].startswith(JIRA_PROJECT + "-")]
    return sorted(rows, key=lambda c: int(c["clave"].split("-")[1]))


def escribir(nombre, filas):
    (DATOS / f"{nombre}.json").write_text(json.dumps(filas, ensure_ascii=False, indent=1))


def main():
    DATOS.mkdir(parents=True, exist_ok=True)
    horas = clockify(api_key())
    today = datetime.now(TZ).date()
    corte = [{
        "fecha_corte": today.isoformat(),
        "semana_corte": monday(today).isoformat(),
        "inicio": INICIO,
    }]
    escribir("clockify", horas)
    escribir("ia", ia())
    escribir("corte", corte)
    nuevas = cards()
    if nuevas is None:
        print("Sin JIRA_EMAIL o JIRA_API_TOKEN: cards.json queda como estaba")
    else:
        escribir("cards", nuevas)

    datos = {n: json.loads((DATOS / f"{n}.json").read_text()) for n in FUENTES}
    (DASHBOARD / "datos.js").write_text(
        "// Lo genera actualizar.py a partir de datos/. No editar a mano.\n"
        "window.TQ_DATOS = " + json.dumps(datos, ensure_ascii=False) + ";\n")
    print(len(horas), "registros de horas;", corte[0])


if __name__ == "__main__":
    main()
