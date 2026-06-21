"""Typed application configuration, sourced from environment / .env.

All tunables live here so cameras, controllers, the API token, recognition
thresholds, and retention are configured without code changes.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Optional

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class CameraConfig(BaseModel):
    """A single RTSP camera and its per-camera processing settings."""

    id: str
    rtsp_url: str
    # ROI as a polygon of (x, y) points in pixel coords; empty = full frame.
    roi: list[tuple[int, int]] = Field(default_factory=list)
    direction: Optional[str] = None  # e.g. "entry" / "exit"
    # debounce window (seconds) for repeated reads of the same plate on this camera
    debounce_seconds: float = 5.0


class ControllerConfig(BaseModel):
    """An access-point controller driven via HTTP webhook on an authorized match."""

    id: str
    url: str
    # payload template; {plate}, {camera}, {decision} are substituted at fire time
    payload_template: str = '{{"plate": "{plate}", "camera": "{camera}", "decision": "{decision}"}}'
    timeout_seconds: float = 2.0
    max_retries: int = 2


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ANPR_",
        env_file=".env",
        env_nested_delimiter="__",
        extra="ignore",
    )

    # --- API ---
    api_token: str = Field(default="change-me", description="Bearer token for the API")
    host: str = "0.0.0.0"
    port: int = 8000

    # --- Storage ---
    db_path: str = "/data/anpr.db"
    frame_dir: str = "/data/frames"

    # --- Recognition ---
    accept_threshold: float = 0.80  # min confidence to treat a read as a confident match
    detector_model_path: Optional[str] = None  # ONNX plate detector (set in real env)
    ocr_model_path: Optional[str] = None  # ONNX OCR recognizer (set in real env)
    onnx_intra_op_threads: int = 1  # pin to 1; parallelism comes from worker count (Phase 2)

    # --- Retention ---
    retention_days: int = 30

    # --- Cameras / controllers ---
    cameras: list[CameraConfig] = Field(default_factory=list)
    controllers: list[ControllerConfig] = Field(default_factory=list)
    # Allowlist of controller URL hosts (SSRF guard); empty disables the check.
    controller_allowlist: list[str] = Field(default_factory=list)

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.db_path}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
