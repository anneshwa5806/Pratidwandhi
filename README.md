---
title: FitVision AI API
emoji: 🏋️
colorFrom: blue
colorTo: pink
sdk: docker
app_port: 7860
pinned: false
license: mit
---

# FitVision AI - Exercise Analysis API

Real-time exercise analysis API with AI-powered pose detection.

## Endpoints

- `GET /` - API info
- `GET /health` - Health check
- `GET /exercises` - List available exercises
- `POST /session/create?exercise=squat&height_cm=170` - Create session
- `WS /ws/{session_id}` - WebSocket for video streaming
- `GET /session/{session_id}/metrics` - Get session metrics

## Usage

1. Create a session
2. Connect to WebSocket
3. Stream video frames
4. Receive real-time pose detection and metrics
