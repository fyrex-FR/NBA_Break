"""Les écritures partagées exigent le token admin ; tout le reste reste ouvert.

La liste complète des routes est figée ici : une nouvelle route POST/PUT/DELETE
fait échouer le test tant qu'on n'a pas décidé de quel côté elle tombe."""

import unittest
from unittest.mock import patch

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from backend.main import app
from backend.services.admin_guard import require_admin

PROTECTED = {
    ("POST", "/api/upload"),
    ("POST", "/api/upload/smart/confirm"),
    ("POST", "/api/overrides/save"),
    ("POST", "/api/odds/mapping/save"),
    ("POST", "/api/marvel/attributions/save"),
    ("PUT", "/api/box-prices"),
}
# Vérifie le token elle-même, avant ce garde.
SELF_CHECKED = {("DELETE", "/api/upload/{sport_key}/{checklist_id}")}
# Lectures et calculs (autres apps comprises), presets et sondage de la communauté.
OPEN = {
    ("POST", "/api/analyze"),
    ("POST", "/api/simulate/break"),
    ("POST", "/api/simulate/break/players"),
    ("POST", "/api/simulation/presets/{sport_key}"),
    ("DELETE", "/api/simulation/presets/{sport_key}/{name}"),
    ("POST", "/api/presets/{sport_key}"),
    ("DELETE", "/api/presets/{sport_key}/{name}"),
    ("POST", "/api/export/xlsx"),
    ("POST", "/api/overrides/detect"),
    ("POST", "/api/upload/smart/preview"),
    ("POST", "/api/chat"),
    ("POST", "/api/compare"),
    ("POST", "/api/marvel/attributions/detect"),
    ("POST", "/api/odds/badges"),
    ("POST", "/api/odds/mapping/detect"),
    ("POST", "/api/polls/dbtk/votes"),
}


def _routes():
    """(méthode, chemin) -> la route attend-elle l'en-tête X-Admin-Token ?"""
    return {
        (method.upper(), path): any(p["name"].lower() == "x-admin-token" for p in op.get("parameters", []))
        for path, ops in app.openapi()["paths"].items()
        for method, op in ops.items()
    }


class AdminGuardTests(unittest.TestCase):
    def test_only_shared_writes_are_guarded(self):
        self.assertEqual({key for key, guarded in _routes().items() if guarded}, PROTECTED | SELF_CHECKED)

    def test_every_write_route_is_classified(self):
        writes = {key for key in _routes() if key[0] != "GET"}
        self.assertEqual(writes, PROTECTED | SELF_CHECKED | OPEN)

    def test_writes_refused_without_token(self):
        client = TestClient(app)
        with patch.dict("os.environ", {"ADMIN_DELETE_TOKEN": "secret"}):
            for method, path in PROTECTED:
                for headers in ({}, {"X-Admin-Token": "faux"}, {"X-Admin-Token": "é".encode()}):
                    self.assertEqual(client.request(method, path, headers=headers).status_code, 401, path)

    def test_token_accepted_and_missing_config_refused(self):
        probe = FastAPI()
        probe.post("/w", dependencies=[Depends(require_admin)])(lambda: {"ok": True})
        client = TestClient(probe)
        with patch.dict("os.environ", {"ADMIN_DELETE_TOKEN": "secret"}):
            self.assertEqual(client.post("/w", headers={"X-Admin-Token": "secret"}).status_code, 200)
        with patch.dict("os.environ", {"ADMIN_DELETE_TOKEN": ""}):
            self.assertEqual(client.post("/w", headers={"X-Admin-Token": ""}).status_code, 401)


if __name__ == "__main__":
    unittest.main()
