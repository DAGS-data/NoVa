# Add, remove, or edit camera entries as needed.
# Each camera needs a unique "id", a display "name", and its local "ip".
# Copy this file to config.py and update with your camera IPs:
#   cp server/config.example.py server/config.py
CAMERAS = [
    {"id": "cam1", "name": "Front Door",   "ip": "192.168.1.100"},
    {"id": "cam2", "name": "Living Room",  "ip": "192.168.1.101"},
    # {"id": "cam3", "name": "Backyard",   "ip": "192.168.1.102"},
]
