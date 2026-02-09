from fastapi import FastAPI
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from starlette.requests import Request
import asyncio
import httpx

from server.config import CAMERAS

app = FastAPI(title="Home Surveillance")
templates = Jinja2Templates(directory="server/templates")

STREAM_TIMEOUT = 10.0
STATUS_TIMEOUT = 3.0
BOUNDARY = "123456789000000000000987654321"


class CameraBroadcaster:
    """Maintains one connection to the ESP32-CAM and broadcasts frames to all clients."""

    def __init__(self, cam_ip: str):
        self.cam_ip = cam_ip
        self.clients: list[asyncio.Queue] = []
        self._task: asyncio.Task | None = None
        self._lock = asyncio.Lock()

    async def _read_stream(self):
        """Read MJPEG frames from the camera and push to all client queues."""
        while True:
            try:
                async with httpx.AsyncClient(timeout=httpx.Timeout(STREAM_TIMEOUT, read=None)) as client:
                    async with client.stream("GET", f"http://{self.cam_ip}:81/stream") as resp:
                        buffer = b""
                        async for chunk in resp.aiter_bytes(chunk_size=4096):
                            buffer += chunk
                            # Split on MJPEG boundary to get complete frames
                            while True:
                                start = buffer.find(b"\r\n--" + BOUNDARY.encode())
                                if start == -1:
                                    break
                                # Find the next boundary after this one
                                next_start = buffer.find(b"\r\n--" + BOUNDARY.encode(), start + 1)
                                if next_start == -1:
                                    break
                                frame_data = buffer[start:next_start]
                                buffer = buffer[next_start:]
                                # Push frame to all connected clients
                                for q in list(self.clients):
                                    try:
                                        # Drop old frames if client is slow
                                        if q.qsize() > 2:
                                            try:
                                                q.get_nowait()
                                            except asyncio.QueueEmpty:
                                                pass
                                        q.put_nowait(frame_data)
                                    except asyncio.QueueFull:
                                        pass
            except Exception:
                await asyncio.sleep(1)  # Reconnect after a short delay
                if not self.clients:
                    break

    async def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=5)
        self.clients.append(q)
        async with self._lock:
            if self._task is None or self._task.done():
                self._task = asyncio.create_task(self._read_stream())
        return q

    def unsubscribe(self, q: asyncio.Queue):
        if q in self.clients:
            self.clients.remove(q)
        if not self.clients and self._task and not self._task.done():
            self._task.cancel()
            self._task = None


# Create a broadcaster per camera
broadcasters: dict[str, CameraBroadcaster] = {}
for cam in CAMERAS:
    broadcasters[cam["id"]] = CameraBroadcaster(cam["ip"])


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/cameras")
async def list_cameras():
    async def check(client, cam):
        online = False
        try:
            r = await client.get(f"http://{cam['ip']}/status")
            online = r.status_code == 200
        except (httpx.HTTPError, httpx.TimeoutException):
            pass
        return {"id": cam["id"], "name": cam["name"], "online": online}

    async with httpx.AsyncClient(timeout=STATUS_TIMEOUT) as client:
        results = await asyncio.gather(*(check(client, cam) for cam in CAMERAS))
    return JSONResponse(list(results))


@app.get("/stream/{camera_id}")
async def stream_proxy(camera_id: str):
    if camera_id not in broadcasters:
        return JSONResponse({"error": "Camera not found"}, status_code=404)

    broadcaster = broadcasters[camera_id]
    q = await broadcaster.subscribe()

    async def generate():
        try:
            while True:
                frame_data = await q.get()
                yield frame_data
        except asyncio.CancelledError:
            pass
        finally:
            broadcaster.unsubscribe(q)

    return StreamingResponse(
        generate(),
        media_type=f"multipart/x-mixed-replace;boundary={BOUNDARY}",
    )
