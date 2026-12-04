# Chess Vision: open-source integration decision

## Selected upstream

Primary reference: [Let-It-Chessify](https://github.com/shivanshbtr/Let-It-Chessify), MIT.
Its digital screenshot path separates board/grid segmentation from a 13-class
ONNX square classifier. Its physical-board path uses YOLO corner and piece
detectors plus a separate 12-class ONNX classifier. It also provides a board
editor and FEN/Stockfish flow.

Android reference: [Let-It-Chessify-apk](https://github.com/shivanshbtr/Let-It-Chessify-apk).
This is a native Kotlin/ONNX/OpenCV port, not a Python package. Keep it as a
reference for the eventual native Android phase; do not import its whole app
into the Termux Python runtime.

Secondary reference: [ChessTal](https://github.com/tuliovianna-lab/chesstal), MIT.
It uses TensorFlow/Keras and has a more compact screenshot/diagram pipeline,
but TensorFlow is a poor first dependency to introduce on this ARM64 Android
Termux device. It remains a possible comparison/reference, not a runtime
dependency.

## Pad SE AI integration strategy

1. Keep `skills/chess_vision.py` as the stable capture, calibration and
   manual-fallback interface.
2. Add an optional ONNX digital-square classifier in
   `skills/chess_vision_backend.py`. It lazy-loads OpenCV, NumPy and
   ONNX Runtime, so existing Pad SE AI commands still work if any optional
   package/model is missing.
3. Start with digital screenshots. This avoids adding YOLO/Ultralytics to a
   4 GB RAM device before we have a measured need.
4. Add the upstream grid detector only after validating its dependency and
   image-memory footprint in Termux. Preserve manual board-box calibration
   as a fallback.
5. Add physical-board detection as a separate optional pipeline later; never
   reuse the digital classifier preprocessing for the physical model.
6. Feed reviewed FEN to the existing local Stockfish engine. Do not infer
   whose turn it is, castling history or en-passant history from a still image.
7. Always surface low-confidence squares for review. Never silently claim a
   fully recognized position.

## Model and dependency policy

- The upstream README advertises 0.08 MB ONNX square classifiers, but the
  backend documentation lists model files as runtime assets. Verify the
  actual downloadable assets and checksums before shipping them.
- Do not install TensorFlow, Ultralytics, FastAPI, React, or the entire upstream
  app into Pad SE AI merely to get digital screenshot recognition.
- Test ONNX Runtime availability on Termux/Python 3.14 before installing or
  downloading models. If no compatible wheel exists, evaluate the upstream
  native Android ONNX Runtime route during the APK phase.
- No cloud inference, paid API, automatic online-game moves, or background
  deployment is introduced by this integration.

## Attribution and license

The adapter is a Pad SE AI integration written against the documented
interface and model contract. The upstream project is MIT-licensed; if
upstream source files or model weights are copied into this repository,
include the upstream copyright/license notices and track model provenance
separately. This document is not a claim that upstream binaries have already
been bundled or tested on the tablet.
