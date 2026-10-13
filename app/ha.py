"""Client minimal pour l'API Home Assistant (proxy Supervisor)."""
from __future__ import annotations

import os

import requests


class HomeAssistant:
    """N'expose jamais le jeton : il reste côté serveur."""

    def __init__(self):
        self.base = os.environ.get("AFS_HA_URL", "http://supervisor/core/api")
        self._token = (
            os.environ.get("SUPERVISOR_TOKEN")
            or os.environ.get("HASSIO_TOKEN")
            or os.environ.get("AFS_HA_TOKEN")
            or ""
        )

    @property
    def available(self):
        return bool(self._token)

    def _request(self, method, path, **kwargs):
        if not self.available:
            raise RuntimeError(
                "API Home Assistant indisponible : SUPERVISOR_TOKEN absent."
            )
        response = requests.request(
            method,
            f"{self.base}{path}",
            headers={"Authorization": f"Bearer {self._token}"},
            timeout=25,
            **kwargs,
        )
        response.raise_for_status()
        if not response.content:
            return None
        try:
            return response.json()
        except ValueError:
            return response.text

    # ------------------------------------------------------------------
    def states(self):
        return self._request("GET", "/states") or []

    def services(self):
        return self._request("GET", "/services") or []

    def save_automation(self, automation_id, config):
        return self._request("POST", f"/config/automation/config/{automation_id}",
                             json=config)

    def automation_config(self, automation_id):
        return self._request("GET", f"/config/automation/config/{automation_id}")

    def automations(self):
        """Liste les automatisations telles que HA les connaît (lecture seule).

        Les attributs `id` (identifiant de config) et `friendly_name` (alias)
        viennent de l'état de l'entité automation.* : aucune écriture ici.
        """
        items = []
        for state in self.states():
            entity_id = str(state.get("entity_id") or "")
            if not entity_id.startswith("automation."):
                continue
            attrs = state.get("attributes") or {}
            config_id = attrs.get("id")
            items.append({
                "id": str(config_id or entity_id.split(".", 1)[1]),
                "config_id": str(config_id) if config_id else None,
                "entity_id": entity_id,
                "alias": attrs.get("friendly_name") or entity_id,
                "state": state.get("state"),
                "last_triggered": attrs.get("last_triggered"),
                # Une entité automation.* sans attribut `id` n'a pas de config
                # lisible via /api/config/automation/config/<id> : elle est
                # conservée dans la liste (on voit ce qui existe) mais signalée
                # comme non chargeable par l'interface.
                "loadable": bool(config_id),
            })
        items.sort(key=lambda item: str(item["alias"]).lower())
        return items

    def reload_automations(self):
        return self._request("POST", "/services/automation/reload", json={})
