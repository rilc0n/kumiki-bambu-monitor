"""Brücke zwischen Home Assistant und dem Kumiki-Widget "Bambu Monitor"."""
import json
import os
import re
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
    "external": ("sensor", ["externe_spule", "external_spool"]),
    "pause": ("button", ["pause_printing", "pause", "druck_pausieren", "pausieren"]),
    "resume": ("button", ["resume_printing", "resume", "druck_fortsetzen", "fortsetzen"]),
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
  tl=is_state(%s,'on'), light=is_state(%s,'on'), has_light=has_value(%s),
  pause=states(%s) != 'unavailable' and %s, slots=slots.l)) | to_json }}
""" % (json.dumps(e["trays"]), q("rest"), q("end"), q("status"), q("prog"), q("rest"),
       q("layer"), q("layers"), q("task"), q("nozzle"), q("bed"), q("tl"),
       q("light"), q("light"), q("pause"), "true" if "pause" in e and "resume" in e else "false")
    data = json.loads(template(text))
    a = data["attributes"]
    if not a.pop("has_light"):
        del a["light"]
    if not a["eta"]:
        del a["eta"]
    return data


def toggle_light(e):
    if "light" not in e or status(e)["attributes"]["tl"]:
        return 423
    call("/services/light/toggle", {"entity_id": e["light"]})
    return 200


def pause_resume(e):
    state = status(e)["state"]
    key = {"running": "pause", "pause": "resume"}.get(state)
    if not key or key not in e:
        return 409
    call("/services/button/press", {"entity_id": e[key]})
    return 200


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
            if self.path not in ("/status", "/licht", "/pause"):
                return self.reply(404)
            e = discover()
            if "status" not in e:
                return self.reply(503)
            if self.path == "/status":
                return self.reply(200, status(e))
            action = toggle_light if self.path == "/licht" else pause_resume
            return self.reply(action(e))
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
