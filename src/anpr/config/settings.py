"""Typed application configuration, sourced from environment / .env.

All tunables live here so cameras, controllers, the API token, recognition
thresholds, and retention are configured without code changes.
"""

from __future__ import annotations

import os
from enum import Enum
from functools import lru_cache
from typing import Optional

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_workers() -> int:
    """Shared recognition pool size: ~(cores-1), at least 1 (ARCHITECTURE.md)."""
    return max(1, (os.cpu_count() or 2) - 1)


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


class CombinationStrategy(str, Enum):
    """How multiple recognizer outputs are merged into one (RECOG-03)."""

    confidence_weighted_voting = "confidence_weighted_voting"
    highest_confidence = "highest_confidence"
    unanimous = "unanimous"
    majority = "majority"


class EnsembleConfig(BaseModel):
    """Configurable 1..N model ensemble (RECOG-02/03)."""

    # ONNX OCR model paths; one entry = single-model (Phase 1 parity), N = ensemble.
    model_paths: list[str] = Field(default_factory=list)
    strategy: CombinationStrategy = CombinationStrategy.highest_confidence


class ExposureConfig(BaseModel):
    """Dynamic exposure control for headlight overexposure (INGEST-04)."""

    enabled: bool = False
    # target mean luminance (0-255) for the recognition ROI
    target_brightness: float = 110.0
    # dead-band around target where no change is made (anti-oscillation)
    hysteresis: float = 15.0
    # max exposure change per adjustment step (rate-limit, anti-oscillation)
    max_step: float = 0.1
    # how often (frames) to sample/adjust, to stay off the decode hot path
    adjust_every_n_frames: int = 15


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
    config_store_path: str = "/data/config.json"  # operator-editable config (web console)

    # --- Recognition ---
    accept_threshold: float = 0.80  # min confidence to treat a read as a confident match
    # ONNX model selection (open-image-models detector + fast-plate-ocr OCR). These
    # are hub model names auto-downloaded on first use; the *_path overrides below
    # point at a local ONNX file instead. The v2 "global" OCR model covers Russian
    # plates (Global License Plate Dataset). See PROJECT.md Key Decisions.
    detector_model: str = "yolo-v9-t-384-license-plate-end2end"
    ocr_model: str = "cct-xs-v2-global-model"
    detector_model_path: Optional[str] = None  # local ONNX override (optional)
    ocr_model_path: Optional[str] = None        # local ONNX override (optional)
    onnx_intra_op_threads: int = 1  # pin to 1; parallelism comes from worker count (Phase 2)

    # --- Concurrency (Phase 2 / INGEST-01) ---
    recognition_workers: int = Field(default_factory=_default_workers)
    queue_maxsize: int = 2  # bounded, drop-oldest per camera
    max_cameras: int = 4

    # --- Ensemble (Phase 2 / RECOG-02/03) ---
    ensemble: EnsembleConfig = Field(default_factory=EnsembleConfig)

    # --- Exposure (Phase 2 / INGEST-04) ---
    exposure: ExposureConfig = Field(default_factory=ExposureConfig)

    # --- Retention & external log upload (Phase 3 / EVENT-03, INTEG-01) ---
    retention_days: int = 30
    retention_check_interval_seconds: int = 3600  # how often the purge job runs
    log_upload_url: Optional[str] = None          # external log server; None disables upload
    log_upload_interval_seconds: int = 300        # how often the upload job runs
    log_upload_batch_size: int = 200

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
