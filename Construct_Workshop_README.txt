CONSTRUCT SANDBOX 1.6 — MOD WORKSHOP

Open the HTML directly or serve it as before for solo play, AI, local browser mode or manual WebRTC.
For short room codes, put Construct_Sandbox_Workshop.html and construct_server.py in one directory.
Stop your previous Python HTTP server (Ctrl+C), then run:
    python3 construct_server.py
Open http://127.0.0.1:8000/ in both windows.
F3: host clicks Create room, guest types the ten letters and clicks Join room. No manual SDP exchange.
Room expires after five minutes, gameplay is still direct WebRTC. Keep STUN blank for local/LAN.
For a trusted LAN: python3 construct_server.py --bind 0.0.0.0
Both players must open the same server (http://HOST_LAN_IP:8000/ on guest). For internet play,
you need a mutually reachable signaling server and possibly STUN/TURN. The bundled plain HTTP
server is for local/trusted LAN use, not a hardened public internet service.

F4: choose your AI provider as before. Load example (no AI) or offline Custom items demo to test
custom item creation. Apply addon, then Q > Entities to spawn registered types. E activates items.
Generated mods are validated; no unrestricted AI-generated JavaScript. Custom items are limited to
primitive geometry, decorative parts and the supported behaviors. Custom item definitions are synced
from host to guest. Use the existing manual editor to copy addon code for reuse. Normal sandbox
saves omit custom addon entities (session-only). Stop/undo restores tracked settings and removes
custom items; one-shot effects such as damage, pickups and launches cannot be reversed.

Testing: JS syntax, simulated AI requests, custom item definition/validation, timer/blast logic,
replica definition sync, pickup, and actual local HTTP signaling request exchange. Full browser
WebRTC and live cloud inference have not been verified in the test environment.
