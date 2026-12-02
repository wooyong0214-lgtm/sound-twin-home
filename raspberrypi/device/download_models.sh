#!/usr/bin/env bash
# MediaPipe 모델 두 개를 device/models/ 에 내려받는다.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p models
curl -fL -o models/yamnet.tflite \
  https://storage.googleapis.com/mediapipe-models/audio_classifier/yamnet/float32/1/yamnet.tflite
curl -fL -o models/gesture_recognizer.task \
  https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task
ls -l models
