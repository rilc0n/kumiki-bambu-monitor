"""Brücke zwischen Home Assistant und dem Kumiki-Widget "Bambu A1 Monitor"."""
import json
import os
import re
import textwrap
import unicodedata
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

API = os.environ.get("HA_API", "http://supervisor/core/api")
TOKEN = os.environ.get("SUPERVISOR_TOKEN", "")
PORT = int(os.environ.get("PORT", "8099"))

# Name -> (Typ, mögliche Endungen der Entität, deutsch und englisch)
WANTED = {
    "status": ("sensor", ["druckstatus", "print_status"]),
    "prog": ("sensor", ["druckfortschritt", "print_progress"]),
    "rest": ("sensor", ["verbleibende_zeit", "remaining_time"]),
    "end": ("sensor", ["endzeit", "end_time"]),
    "layer": ("sensor", ["aktuelle_schicht", "current_layer"]),
    "layers": ("sensor", ["gesamtzahl_der_schichten", "total_layer_count"]),
    "task": ("sensor", ["name_der_aufgabe", "task_name"]),
    "nozzle": ("sensor", ["temperatur_der_duse", "nozzle_temperature"]),
    "bed": ("sensor", ["druckbetttemperatur", "bed_temperature"]),
    "tl": ("binary_sensor", ["aufnahme_von_zeitraffern", "timelapse_active", "timelapse"]),
    "light": ("light", ["druckraumbeleuchtung", "chamber_light"]),
    "stage": ("sensor", ["aktueller_arbeitsschritt", "current_stage"]),
    "external": ("sensor", ["externe_spule", "external_spool"]),
    "online": ("binary_sensor", ["online"]),
    "perror": ("binary_sensor", ["druckfehler", "print_error"]),
    "hms": ("binary_sensor", ["hms_fehler", "hms_errors"]),
}


def call(path, data=None):
    body = None if data is None else json.dumps(data).encode()
    req = urllib.request.Request(API + path, data=body, headers={
        "Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=4) as res:
        return res.read().decode()


def template(text):
    return call("/template", {"template": text})


def discover():
    ids = sorted(json.loads(template("{{ integration_entities('bambu_lab') | list | to_json }}")))
    found = {}
    for name, (domain, endings) in WANTED.items():
        for ending in endings:
            hits = [i for i in ids if i.startswith(domain + ".") and i.endswith("_" + ending)]
            if hits:
                found[name] = hits[0]
                break
    trays = [i for i in ids if re.search(r"^sensor\..*_ams_1_(slot|tray)_[1-4]$", i)]
    found["trays"] = trays or ([found["external"]] if "external" in found else [])
    return found


# Arbeitsschritt der Integration -> kurzer Text (höchstens 13 Zeichen).
# Die erste passende Zeile gewinnt; "printing" und Unbekanntes bleibt "druckt".
STEPS = [
    (("bed_level",), "nivelliert"),
    (("heating", "preheating", "stabilizing", "waiting_for_heatbed", "preparing_hotend"), "heizt auf"),
    (("calibrat", "sweeping", "absolute_accuracy", "motor_noise"), "kalibriert"),
    (("changing_filament",), "Farbwechsel"),
    (("filament_loading",), "lädt Filament"),
    (("filament_unloading",), "entlädt"),
    (("homing",), "Referenzfahrt"),
    (("cleaning_nozzle",), "reinigt Düse"),
    (("cooling",), "kühlt ab"),
    (("check", "inspecting", "identifying", "scanning", "measuring", "detection"), "prüft"),
]


def step_text(stage):
    for parts, text in STEPS:
        if any(part in stage for part in parts):
            return text
    return None


def printer_name(custom, model):
    """Selbst vergebener Gerätename, sonst das Modell (ohne Seriennummer)."""
    if custom:
        return custom.upper()
    return "BAMBU A1 MINI" if "MINI" in model.upper() else "BAMBU A1"


def clean(text):
    """Nur Zeichen, die der Kumiki darstellen kann."""
    out = ""
    for ch in str(text).replace("\u0131", "i"):
        if " " <= ch <= "~" or ch in "äöüÄÖÜß°":
            out += ch
        else:
            plain = unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode()
            out += plain or "-"
    return out


# "Abgebrochen" ist Absicht und keine Störung
CANCELLED = {"0300_400C", "0500_400E"}


def hyphenate(word, width=22):
    """Zu lange Wörter mit Bindestrich trennen, möglichst zwischen Silben."""
    parts = []
    while len(word) > width:
        cuts = [m.start() for m in re.finditer(r"(?<=[aeiouyäöü])(?=[b-df-hj-np-tv-z][aeiouyäöü])", word)
                if 6 <= m.start() <= width - 1]
        cut = cuts[-1] if cuts else width - 1
        parts.append(word[:cut] + "-")
        word = word[cut:]
    return " ".join(parts + [word])


def error_info(print_error, hms):
    """Druckfehler zuerst, sonst die erste schwere HMS-Meldung. Hinweise werden ignoriert."""
    found = []
    if print_error.get("code") and print_error["code"] not in CANCELLED:
        found.append((print_error.get("error"), print_error["code"]))
    for i in range(1, int(hms.get("Count") or 0) + 1):
        if hms.get("%d-Severity" % i) in ("fatal", "serious"):
            found.append((hms.get("%d-Error" % i), hms.get("%d-Code" % i, "")))
    if not found:
        return None
    message, code = found[0]
    words = clean(message or "Bitte am Drucker nachsehen.").split()
    lines = textwrap.wrap(" ".join(hyphenate(w) for w in words), 23, break_on_hyphens=False)
    if len(lines) > 5:
        lines = lines[:5]
        lines[4] = lines[4][:20].rstrip() + "..."
    return {"lines": lines, "code": clean(code).replace("HMS_", "")}


def status(e):
    """Alle Werte mit einer einzigen Template-Abfrage holen."""
    def q(name):
        return "'%s'" % e.get(name, "sensor.gibt_es_nicht")
    text = """
{%% set slots = namespace(l=[]) %%}
{%% for t in %s %%}
{%% set slots.l = slots.l + [dict(t=state_attr(t,'type') or '?', c=(state_attr(t,'color') or '#808080')[:7],
   r=state_attr(t,'remain') | int(-1), a=state_attr(t,'active') | default(false, true),
   e=state_attr(t,'empty') | default(false, true))] %%}
{%% endfor %%}
{%% set rest = states(%s) | float(0) %%}
{%% set end = as_timestamp(states(%s), 0) %%}
{{ dict(state=states(%s) | lower, attributes=dict(
  prog=states(%s) | float(0),
  rest=rest * 60 if state_attr(%s,'unit_of_measurement') == 'h' else rest,
  eta=end | timestamp_custom('%%H:%%M') if end > 0 else '',
  layer=states(%s) | int(0), layers=states(%s) | int(0),
  task=states(%s), nozzle=states(%s) | float(0), bed=states(%s) | float(0),
  tl=is_state(%s,'on'), light=is_state(%s,'on'), has_light=has_value(%s), slots=slots.l,
  stage=states(%s), online=not is_state(%s,'off'),
  perror={'code': state_attr(%s,'code'), 'error': state_attr(%s,'error')} if is_state(%s,'on') else {},
  hms=dict(states[%s].attributes) if is_state(%s,'on') else {}, custom=device_attr(%s,'name_by_user') or '',
  model=device_attr(%s,'model') or '',
  since=(as_timestamp(now()) - as_timestamp(states[%s].last_changed)) if states[%s] else 0)) | to_json }}
""" % (json.dumps(e["trays"]), q("rest"), q("end"), q("status"), q("prog"), q("rest"),
       q("layer"), q("layers"), q("task"), q("nozzle"), q("bed"), q("tl"),
       q("light"), q("light"),
       q("stage"), q("online"), q("perror"), q("perror"), q("perror"), q("hms"), q("hms"),
       q("status"), q("status"),
       q("status"), q("status"))
    data = json.loads(template(text))
    a = data["attributes"]
    if not a.pop("has_light"):
        del a["light"]
    # Eine Stunde nach Druckende zurück auf "bereit"
    if a.pop("since") > 3600 and data["state"] == "finish":
        data["state"] = "idle"
    error = error_info(a.pop("perror"), a.pop("hms"))
    if not a.pop("online") or data["state"] in ("offline", "unavailable"):
        data["state"] = "offline"
    elif error:
        a["err"] = error
    a["task"] = clean(a["task"])
    a["printer"] = clean(printer_name(a.pop("custom"), a.pop("model")))
    step = step_text(a.pop("stage"))
    if step:
        a["step"] = step
    if not a["eta"]:
        del a["eta"]
    return data


def toggle_light(e):
    if "light" not in e:
        return 423, None
    a = status(e)["attributes"]
    if "light" not in a or a["tl"]:
        return 423, None
    target = not a["light"]
    call("/services/light/turn_%s" % ("on" if target else "off"), {"entity_id": e["light"]})
    return 200, {"light": target}


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, data=None):
        body = json.dumps(data or {}).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        try:
            if self.path not in ("/status", "/licht"):
                return self.reply(404)
            e = discover()
            if "status" not in e:
                return self.reply(503)
            if self.path == "/status":
                return self.reply(200, status(e))
            return self.reply(*toggle_light(e))
        except Exception as error:  # Home Assistant nicht erreichbar o. Ä.
            print("Fehler:", error)
            return self.reply(502)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    try:
        for name, entity in discover().items():
            print("Gefunden:", name, entity)
    except Exception as error:
        print("Suche noch nicht möglich:", error)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
