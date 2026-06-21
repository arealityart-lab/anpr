# Recognition test fixtures

Place reference Russian license-plate images here (e.g. `A123BC77.jpg`) for the
recognition regression test (`tests/test_recognition.py::test_recognize_on_fixtures`).

The filename (normalized plate) is the expected `recognize()` output. Add a mix
of clean, angled, night/headlight-glare, and partial plates to exercise the
detector + OCR + grammar gate. These were not committed in the sandbox (no model
or sample images available); add them in the real environment.
