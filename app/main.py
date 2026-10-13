"""Automation Flow Studio — serveur Flask (add-on HA + conteneur Docker)."""
from __future__ import annotations

import hmac
import json
import logging
import os
import sys

import yaml
from flask import Flask, jsonify, request, send_from_directory

from . import storage
from .compiler import Compiler, FlowError, dump_yaml
from .ha import HomeAssistant
from .parser import ParseError, yaml_to_flow

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# web/ vit sous app/ (en conteneur : /app/app/main.py -> /app/app/web)
WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
VERSION = "1.0.5"


def load_options():
    options = {
        "log_level": os.environ.get("AFS_LOG_LEVEL", "info"),
        "syntax": os.environ.get("AFS_SYNTAX", "modern"),
        "head_conditions": os.environ.get("AFS_HEAD_CONDITIONS", "false") == "true",
        "deploy_mode": os.environ.get("AFS_DEPLOY_MODE", "api"),
        "output_file": os.environ.get("AFS_OUTPUT_FILE", "automations_flow_studio.yaml"),
        "output_dir": os.environ.get("AFS_OUTPUT_DIR", "/config"),
        "auto_reload": os.environ.get("AFS_AUTO_RELOAD", "true") == "true",
        "auth_user": os.environ.get("AFS_AUTH_USER", ""),
        "auth_password": os.environ.get("AFS_AUTH_PASSWORD", ""),
    }
    path = "/data/options.json"
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as handle:
                options.update(json.load(handle))
        except Exception:
            logging.warning("options.json illisible, valeurs par défaut utilisées")
    return options


OPTIONS = load_options()
logging.basicConfig(
    level=getattr(logging, str(OPTIONS.get("log_level", "info")).upper(), logging.INFO),
    format="[%(asctime)s] %(levelname)s %(message)s",
)

app = Flask(__name__, static_folder=None)
ha = HomeAssistant()

AUTH_USER = str(OPTIONS.get("auth_user") or "")
AUTH_PASSWORD = str(OPTIONS.get("auth_password") or "")
AUTH_ENABLED = bool(AUTH_USER and AUTH_PASSWORD)


@app.before_request
def _require_auth():
    """Protection HTTP Basic.

    Inactive tant que AFS_AUTH_USER et AFS_AUTH_PASSWORD ne sont pas posés
    (le mode boucle locale reste utilisable sans rien configurer). /api/health
    reste ouvert pour le watchdog et les sondes locales.
    """
    if not AUTH_ENABLED:
        return None
    if request.path == "/api/health":
        return None
    auth = request.authorization
    if auth and auth.username == AUTH_USER and hmac.compare_digest(
        auth.password or "", AUTH_PASSWORD
    ):
        return None
    return (
        jsonify({"ok": False, "error": "Authentification requise"}),
        401,
        {"WWW-Authenticate": 'Basic realm="Automation Flow Studio"'},
    )


def fail(message, code=400, **extra):
    payload = {"ok": False, "error": str(message)}
    payload.update(extra)
    return jsonify(payload), code


# --------------------------------------------------------------------------
# Statique
# --------------------------------------------------------------------------
@app.get("/")
@app.get("/index.html")
def index():
    return send_from_directory(WEB_DIR, "index.html")


@app.get("/<path:filename>")
def static_files(filename):
    return send_from_directory(WEB_DIR, filename)


# --------------------------------------------------------------------------
# API
# --------------------------------------------------------------------------
@app.get("/api/health")
def health():
    return jsonify({"ok": True, "version": VERSION})


@app.get("/api/config")
def config():
    return jsonify({
        "ok": True,
        "version": VERSION,
        "options": {k: v for k, v in OPTIONS.items() if k != "auth_password"},
        "auth_required": AUTH_ENABLED,
        "ha_available": ha.available,
        "data_dir": str(storage.DATA_DIR),
    })


@app.get("/api/entities")
def entities():
    try:
        states = ha.states()
    except Exception as exc:
        return fail(f"Entités indisponibles : {exc}", 502)
    items = []
    for state in states:
        entity_id = state.get("entity_id", "")
        attrs = state.get("attributes") or {}
        items.append({
            "entity_id": entity_id,
            "name": attrs.get("friendly_name") or entity_id,
            "state": state.get("state"),
        })
    items.sort(key=lambda e: e["entity_id"])
    return jsonify({"ok": True, "entities": items})


@app.get("/api/services")
def services():
    try:
        domains = ha.services()
    except Exception as exc:
        return fail(f"Services indisponibles : {exc}", 502)
    items = []
    for domain in domains:
        name = domain.get("domain")
        for service in (domain.get("services") or {}):
            items.append(f"{name}.{service}")
    items.sort()
    return jsonify({"ok": True, "services": items})


# --- lecture des automatisations de HA -------------------------------------
@app.get("/api/ha/automations")
def ha_automations():
    if not ha.available:
        return fail("API Home Assistant indisponible : renseignez AFS_HA_TOKEN "
                    "(ou SUPERVISOR_TOKEN).", 502)
    try:
        items = ha.automations()
    except Exception as exc:
        return fail(f"Lecture des automatisations impossible : {exc}", 502)
    return jsonify({"ok": True, "count": len(items), "automations": items})


@app.get("/api/ha/automations/<automation_id>")
def ha_automation_get(automation_id):
    if not ha.available:
        return fail("API Home Assistant indisponible : renseignez AFS_HA_TOKEN "
                    "(ou SUPERVISOR_TOKEN).", 502)
    try:
        config = ha.automation_config(automation_id)
    except Exception as exc:
        return fail(f"Automatisation « {automation_id} » illisible via l'API : {exc}", 502)
    if not isinstance(config, dict):
        return fail(f"Automatisation « {automation_id} » : configuration vide "
                    "ou illisible (entité orpheline ?)", 404)

    text = dump_yaml(config)
    payload = {"ok": True, "id": automation_id, "yaml": text, "flow": None,
               "count": 0, "warning": None}
    try:
        flow, count = yaml_to_flow(text, 0)
    except (ParseError, FlowError) as exc:
        payload["warning"] = (f"Graphe non reconstruit ({exc}). Le YAML est "
                              "disponible dans l'onglet YAML.")
        return jsonify(payload)

    payload["flow"] = flow
    payload["count"] = count
    return jsonify(payload)


# --- schémas ---------------------------------------------------------------
@app.get("/api/flows")
def flows_list():
    return jsonify({"ok": True, "flows": storage.list_flows()})


@app.get("/api/flows/<flow_id>")
def flows_get(flow_id):
    flow = storage.get_flow(flow_id)
    if not flow:
        return fail("Schéma introuvable", 404)
    return jsonify({"ok": True, "flow": flow})


@app.post("/api/flows")
def flows_save():
    body = request.get_json(silent=True) or {}
    flow = body.get("flow")
    if not flow:
        return fail("Aucun schéma fourni")
    try:
        saved = storage.save_flow(flow)
    except Exception as exc:
        return fail(f"Enregistrement impossible : {exc}", 500)
    return jsonify({"ok": True, "flow": saved})


@app.delete("/api/flows/<flow_id>")
def flows_delete(flow_id):
    return jsonify({"ok": storage.delete_flow(flow_id)})


# --- compilation -----------------------------------------------------------
@app.post("/api/compile")
def compile_route():
    body = request.get_json(silent=True) or {}
    flow = body.get("flow")
    if not flow:
        return fail("Aucun schéma fourni")
    options = dict(OPTIONS)
    options.update(body.get("options") or {})
    try:
        compiler = Compiler(flow, options)
        automation = compiler.compile()
        text = dump_yaml(automation)
    except FlowError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 200
    return jsonify({
        "ok": True,
        "yaml": text,
        "automation": automation,
        "warnings": compiler.warnings,
    })


@app.post("/api/parse")
def parse_route():
    body = request.get_json(silent=True) or {}
    text = body.get("yaml") or ""
    try:
        flow, count = yaml_to_flow(text, int(body.get("index") or 0))
    except (ParseError, FlowError) as exc:
        return jsonify({"ok": False, "error": str(exc)}), 200
    return jsonify({"ok": True, "flow": flow, "count": count})


# --- déploiement -----------------------------------------------------------
def _write_file_mode(automation):
    output_dir = str(OPTIONS.get("output_dir") or "/config")
    target = os.path.join(output_dir, OPTIONS["output_file"])
    existing = []
    created = False
    if os.path.exists(target):
        try:
            with open(target, encoding="utf-8") as handle:
                loaded = yaml.safe_load(handle) or []
            if isinstance(loaded, dict):
                loaded = [loaded]
            existing = [a for a in loaded if isinstance(a, dict)]
        except Exception:
            existing = []
    else:
        created = True

    replaced = False
    for index, item in enumerate(existing):
        if item.get("id") == automation.get("id"):
            existing[index] = automation
            replaced = True
            break
    if not replaced:
        existing.append(automation)

    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as handle:
        handle.write(dump_yaml(existing))
        handle.write("\n")
    return target, created


@app.post("/api/deploy")
def deploy():
    body = request.get_json(silent=True) or {}
    flow = body.get("flow")
    if not flow:
        return fail("Aucun schéma fourni")

    options = dict(OPTIONS)
    options.update(body.get("options") or {})
    mode = body.get("mode") or options.get("deploy_mode", "api")

    try:
        compiler = Compiler(flow, options)
        automation = compiler.compile()
        text = dump_yaml(automation)
    except FlowError as exc:
        return fail(str(exc))

    if mode == "api":
        if not ha.available:
            return fail("Mode API impossible : jeton Supervisor indisponible. "
                        "Basculez en mode « fichier ».")
        try:
            ha.save_automation(automation["id"], automation)
            if options.get("auto_reload"):
                ha.reload_automations()
        except Exception as exc:
            return fail(f"Échec du déploiement via l'API : {exc}", 502)
        return jsonify({
            "ok": True,
            "mode": "api",
            "yaml": text,
            "warnings": compiler.warnings,
            "message": f"Automatisation « {automation['alias']} » enregistrée "
                       f"via l'API (id : {automation['id']}).",
        })

    try:
        target, created = _write_file_mode(automation)
    except Exception as exc:
        return fail(f"Écriture impossible dans {OPTIONS['output_file']} : {exc}", 500)

    reloaded = False
    if options.get("auto_reload") and ha.available:
        try:
            ha.reload_automations()
            reloaded = True
        except Exception:
            reloaded = False

    message = f"Automatisation écrite dans {target}."
    if created:
        message += (f"\nAjoutez cette ligne dans configuration.yaml :\n"
                    f"automation manual: !include {OPTIONS['output_file']}")
    if not reloaded:
        message += "\nRechargez les automatisations depuis HA (Outils de développement → YAML)."

    return jsonify({
        "ok": True,
        "mode": "file",
        "yaml": text,
        "warnings": compiler.warnings,
        "target": target,
        "message": message,
    })


if __name__ == "__main__":
    port = int(os.environ.get("AFS_PORT", "8099"))
    logging.info("Automation Flow Studio v%s — port %s", VERSION, port)
    app.run(host="0.0.0.0", port=port, threaded=True)
