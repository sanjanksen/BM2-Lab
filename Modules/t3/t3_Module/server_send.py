import socket
import json

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.connect(("127.0.0.1", 18944))
command = {"action": "move", "point": 0, "position": [10, 20, 30]}
s.send(json.dumps(command).encode())
s.close()