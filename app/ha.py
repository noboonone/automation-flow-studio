"""Client minimal pour l'API Home Assistant (proxy Supervisor)."""
from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor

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

    def _request(self, method, path, timeout=25, **kwargs):
        if not self.available:
            raise RuntimeError(
                "API Home Assistant indisponible : SUPERVISOR_TOKEN absent."
            )
        response = requests.request(
            method,
            f"{self.base}{path}",
            headers={"Authorization": f"Bearer {self._token}"},
            timeout=timeout,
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

    def automation_config(self, automation_id, timeout=25):
        return self._request("GET", f"/config/automation/config/{automation_id}",
                             timeout=timeout)

    def _config_readable(self, automation_id):
        """La configuration est-elle réellement lisible pour cet identifiant ?"""
        try:
            config = self.automation_config(automation_id, timeout=8)
        except Exception:
            return False
        return isinstance(config, dict) and bool(config)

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
        self._verify_uncertain(items)
        items.sort(key=lambda item: str(item["alias"]).lower())
        return items

    def _verify_uncertain(self, items):
        """Vérifie la lisibilité réelle des entités à l'état incertain.

        Une entité `automation.*` en état `on`/`off` a forcément été chargée
        depuis une configuration existante. En revanche une entité
        `unavailable` peut n'avoir plus de configuration du tout (automatisation
        supprimée dont l'entité reste dans le registre) : on interroge l'API
        pour ne pas annoncer un chargement impossible. Lecture seule.
        """
        suspects = [item for item in items
                    if item["loadable"] and item["state"] not in ("on", "off")]
        if not suspects:
            return
        try:
            with ThreadPoolExecutor(max_workers=6) as pool:
                results = list(pool.map(
                    lambda item: self._config_readable(item["id"]), suspects))
        except Exception:
            return  # HA injoignable : on laisse l'erreur remonter au clic
        for item, readable in zip(suspects, results):
            item["loadable"] = bool(readable)

    def reload_automations(self):
        return self._request("POST", "/services/automation/reload", json={})
