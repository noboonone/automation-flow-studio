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

    def reload_automations(self):
        return self._request("POST", "/services/automation/reload", json={})
