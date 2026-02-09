# NoVa

**Home surveillance system powered by ESP32-CAM and FastAPI.**

NoVa streams live video from ESP32-CAM modules to a sleek web dashboard accessible from any device on your local network — laptop, phone, or tablet.

---

## Features

- **Live MJPEG streaming** from ESP32-CAM boards
- **Multi-device viewing** — one camera connection shared across unlimited clients
- **Auto-reconnect** — recovers gracefully from dropped streams
- **Online/Offline status** — real-time camera health monitoring
- **Multi-camera support** — add as many ESP32-CAMs as you need
- **Responsive UI** — works on desktop and mobile browsers
- **Lightweight** — minimal dependencies, runs on a Raspberry Pi or any SBC

## Architecture

```
ESP32-CAM (port 81)          Server (FastAPI)              Clients
 +-----------+          +---------------------+       +----------+
 |  MJPEG    | -------> |  CameraBroadcaster  | ----> | Browser  |
 |  Stream   |  single  |  (shared stream)    | ----> | Phone    |
 +-----------+  conn    +---------------------+ multi | Tablet   |
                                                      +----------+
```

The server maintains a **single connection** per camera and broadcasts frames to all connected clients, working around the ESP32-CAM's single-connection limitation.

## Quick Start

### 1. Install dependencies

```bash
pip install -r server/requirements.txt
```

### 2. Configure your cameras

Edit `server/config.py`:

```python
CAMERAS = [
    {"id": "cam1", "name": "Front Door",  "ip": "192.168.0.207"},
    {"id": "cam2", "name": "Backyard",    "ip": "192.168.0.208"},
]
```

### 3. Run the server

```bash
uvicorn server.app:app --host 0.0.0.0 --port 8000
```

### 4. Open the dashboard

- **Local:** http://localhost:8000
- **Network:** http://YOUR_IP:8000 (accessible from any device on the same Wi-Fi)

## Project Structure

```
NoVa/
├── server/
│   ├── app.py              # FastAPI server with stream broadcaster
│   ├── config.py           # Camera configuration
│   ├── requirements.txt    # Python dependencies
│   └── templates/
│       └── index.html      # Dashboard UI
└── README.md
```

## Deployment Options

| Platform | Notes |
|----------|-------|
| **PC / Mac / Laptop** | Standard setup, great for development |
| **Raspberry Pi** | Low-power, always-on server |
| **Arduino UNO Q** | Quad-core Qualcomm SoC with Linux — runs this server natively as a compact, dedicated surveillance hub |

## Requirements

- Python 3.10+
- ESP32-CAM module(s) running MJPEG firmware
- All devices on the same local network

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend   | FastAPI + Uvicorn |
| HTTP Client | httpx (async) |
| Frontend  | Vanilla HTML/CSS/JS |
| Camera    | ESP32-CAM (AI-Thinker) |

## License

MIT