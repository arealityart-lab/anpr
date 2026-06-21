"""Dynamic exposure control for headlight overexposure (INGEST-04).

Two concerns, kept separate so the control law is unit-testable without a camera:

- `ExposureController.next_exposure()` is PURE arithmetic: given an ROI brightness
  metric and the current exposure level it returns the next level, with a
  hysteresis dead-band and a per-step rate limit so it cannot oscillate
  (PITFALLS.md #7).
- Metrics (`mean_luminance`, `saturated_fraction`) and `tonemap()` operate on
  frames (numpy/opencv) and provide the software fallback for cameras without
  ONVIF exposure control.

`ExposureManager` ties them together: prefer driving the camera via an injected
ONVIF setter; otherwise mark frames for the software tonemap. ONVIF errors are
swallowed so capture never stalls.
"""

from __future__ import annotations

from typing import Any, Callable, Optional


class ExposureController:
    def __init__(self, target_brightness: float, hysteresis: float, max_step: float) -> None:
        self.target = target_brightness
        self.hysteresis = hysteresis
        self.max_step = max_step

    def next_exposure(self, brightness: float, current_exposure: float) -> float:
        """Return the next exposure level in [0, 1].

        Within the dead-band (|brightness-target| <= hysteresis) nothing changes.
        Outside it, move ONE bounded step toward target: too bright -> reduce
        exposure; too dark -> increase. Monotonic, rate-limited, non-oscillating.
        """
        error = brightness - self.target
        if abs(error) <= self.hysteresis:
            return current_exposure  # dead-band: no change
        if error > 0:  # too bright -> less exposure
            new = current_exposure - self.max_step
        else:  # too dark -> more exposure
            new = current_exposure + self.max_step
        return max(0.0, min(1.0, new))


def mean_luminance(frame: Any) -> float:
    import cv2  # lazy
    import numpy as np

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return float(np.mean(gray))


def saturated_fraction(frame: Any, threshold: int = 250) -> float:
    """Fraction of near-saturated (blown-out) pixels — headlight glare signal."""
    import cv2  # lazy
    import numpy as np

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return float(np.mean(gray >= threshold))


def tonemap(frame: Any, gamma: float = 0.6) -> Any:
    """Software fallback: darken/compress highlights via gamma + CLAHE."""
    import cv2  # lazy
    import numpy as np

    lut = np.array([((i / 255.0) ** gamma) * 255 for i in range(256)], dtype="uint8")
    out = cv2.LUT(frame, lut)
    lab = cv2.cvtColor(out, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    l = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(l)
    return cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)


class ExposureManager:
    """Decides per-camera whether to drive ONVIF exposure or apply software tonemap."""

    def __init__(
        self,
        controller: ExposureController,
        *,
        onvif_setter: Optional[Callable[[float], None]] = None,
        initial_exposure: float = 0.5,
    ) -> None:
        self.controller = controller
        self.onvif_setter = onvif_setter
        self.exposure = initial_exposure

    @property
    def uses_software_fallback(self) -> bool:
        return self.onvif_setter is None

    def adjust(self, brightness: float) -> float:
        """Compute and (if ONVIF available) apply the next exposure. Returns it."""
        self.exposure = self.controller.next_exposure(brightness, self.exposure)
        if self.onvif_setter is not None:
            try:
                self.onvif_setter(self.exposure)
            except Exception:
                pass  # ONVIF error must never stall capture
        return self.exposure

    def correct(self, frame: Any, brightness: float) -> Any:
        """Apply correction. With ONVIF, adjust the camera and pass the frame
        through; without ONVIF, software-tonemap the frame."""
        self.adjust(brightness)
        if self.uses_software_fallback:
            return tonemap(frame)
        return frame
