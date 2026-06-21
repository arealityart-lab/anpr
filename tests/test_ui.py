"""Web console tests.

ConfigStore is pure stdlib (runs in the sandbox). The route tests need
fastapi + jinja2 and run in a real env.
"""

import os
import tempfile


# --- pure: ConfigStore ---
def test_config_store_roundtrip():
    from anpr.store import ConfigStore

    path = os.path.join(tempfile.mkdtemp(), "config.json")
    store = ConfigStore(path)
    assert store.list_cameras() == []  # empty when file absent

    store.upsert_camera({"id": "cam1", "rtsp_url": "rtsp://x", "roi": []})
    store.upsert_camera({"id": "cam1", "rtsp_url": "rtsp://y", "roi": []})  # update, not dup
    cams = store.list_cameras()
    assert len(cams) == 1 and cams[0]["rtsp_url"] == "rtsp://y"

    store.upsert_controller({"id": "g1", "url": "http://gate/open"})
    assert len(store.list_controllers()) == 1

    store.set_token("secret-123")
    assert store.get_token() == "secret-123"

    assert store.set_camera_roi("cam1", [[1, 2], [3, 4], [5, 6]]) is True
    assert store.set_camera_roi("nope", [[1, 2]]) is False
    assert store.list_cameras()[0]["roi"] == [[1, 2], [3, 4], [5, 6]]

    store.remove_camera("cam1")
    assert store.list_cameras() == []


# --- real env (fastapi + jinja2) ---
def _client():
    from fastapi.testclient import TestClient
    from anpr.api.app import create_app

    return TestClient(create_app(create_all=True, run_scheduler=False))


def test_console_base_renders(temp_db):
    c = _client()
    r = c.get("/ui/cameras")
    assert r.status_code == 200 and "Cameras" in r.text


def test_config_pages_persist(temp_db):
    c = _client()
    c.post("/ui/cameras", data={"id": "cam1", "rtsp_url": "rtsp://x", "debounce_seconds": "5"})
    assert "cam1" in c.get("/ui/cameras").text
    # bad controller URL rejected
    assert c.post("/ui/controllers", data={"id": "g", "url": "ftp://nope"}).status_code in (400, 422)


def test_snapshot_traversal_guarded(temp_db):
    c = _client()
    # unknown event -> 404 (no snapshot / no traversal)
    assert c.get("/ui/snapshot/999999").status_code == 404


# --- pure: ROI polygon validation ---
def test_validate_polygon():
    from anpr.capture.roi import validate_polygon

    assert validate_polygon([[0, 0], [10, 0], [10, 10]]) is True
    assert validate_polygon([[0, 0], [10, 0]]) is False          # <3 points
    assert validate_polygon([[0, 0], [10, 0], [-1, 10]]) is False  # negative coord
    assert validate_polygon([[0, 0], [10, 0], [5, 10]], max_w=8, max_h=20) is False  # x>max_w
    assert validate_polygon("nope") is False


# --- real env: ROI save round-trip ---
def test_save_roi_route(temp_db):
    from anpr.config import get_settings
    from anpr.store import ConfigStore

    ConfigStore(get_settings().config_store_path).upsert_camera(
        {"id": "cam1", "rtsp_url": "rtsp://x", "roi": []}
    )
    c = _client()
    ok = c.post("/ui/roi/cam1", json={"points": [[1, 1], [20, 1], [20, 20]]})
    assert ok.status_code == 200 and ok.json()["saved"] is True
    # persisted shape is the (x,y) list crop() expects
    assert ConfigStore(get_settings().config_store_path).list_cameras()[0]["roi"] == [[1, 1], [20, 1], [20, 20]]
    assert c.post("/ui/roi/cam1", json={"points": [[1, 1]]}).status_code == 400  # <3
    assert c.post("/ui/roi/none", json={"points": [[1, 1], [2, 2], [3, 3]]}).status_code == 404
