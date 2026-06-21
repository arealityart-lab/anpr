"""JSON-file config store for operator-editable settings (cameras, controllers,
API token, per-camera ROI).

Phase-1 config comes from env/Settings (immutable at runtime). The web console
(Phase 3) needs to persist edits, so those live here in a small JSON file under
the data dir. Pure stdlib (json/os) so it's unit-testable without a DB.

Live-apply note (v1 boundary): camera/controller/token edits are persisted here;
the running supervisor reads them at startup. Hot-reload of a live supervisor is
a future enhancement — see PROJECT.md.
"""

from __future__ import annotations

import json
import os
import threading
from typing import Any, Optional


class ConfigStore:
    def __init__(self, path: str) -> None:
        self.path = path
        self._lock = threading.Lock()

    def _load(self) -> dict:
        if not os.path.exists(self.path):
            return {"cameras": [], "controllers": [], "token": None}
        with open(self.path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        data.setdefault("cameras", [])
        data.setdefault("controllers", [])
        data.setdefault("token", None)
        return data

    def _save(self, data: dict) -> None:
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
        os.replace(tmp, self.path)  # atomic write

    # --- cameras ---
    def list_cameras(self) -> list[dict]:
        return self._load()["cameras"]

    def upsert_camera(self, camera: dict) -> None:
        with self._lock:
            data = self._load()
            cams = [c for c in data["cameras"] if c.get("id") != camera["id"]]
            cams.append(camera)
            data["cameras"] = cams
            self._save(data)

    def remove_camera(self, camera_id: str) -> None:
        with self._lock:
            data = self._load()
            data["cameras"] = [c for c in data["cameras"] if c.get("id") != camera_id]
            self._save(data)

    def set_camera_roi(self, camera_id: str, points: list[list[int]]) -> bool:
        """Persist a camera's ROI polygon. Returns False if the camera is unknown."""
        with self._lock:
            data = self._load()
            for c in data["cameras"]:
                if c.get("id") == camera_id:
                    c["roi"] = points
                    self._save(data)
                    return True
            return False

    # --- controllers ---
    def list_controllers(self) -> list[dict]:
        return self._load()["controllers"]

    def upsert_controller(self, controller: dict) -> None:
        with self._lock:
            data = self._load()
            ctrls = [c for c in data["controllers"] if c.get("id") != controller["id"]]
            ctrls.append(controller)
            data["controllers"] = ctrls
            self._save(data)

    def remove_controller(self, controller_id: str) -> None:
        with self._lock:
            data = self._load()
            data["controllers"] = [c for c in data["controllers"] if c.get("id") != controller_id]
            self._save(data)

    # --- token ---
    def get_token(self) -> Optional[str]:
        return self._load().get("token")

    def set_token(self, token: str) -> None:
        with self._lock:
            data = self._load()
            data["token"] = token
            self._save(data)
