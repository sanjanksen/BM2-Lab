# mcp_slicer_server.py
from mcp.server.fastmcp import FastMCP
import socket
import json

server = FastMCP("slicer-control")

@server.tool()
def move_markup_point(x: float, y: float, z: float, pointIndex: int = 0):
    """Move a specific markup point in 3D Slicer to the specified coordinates.
    
    Args:
        x: X coordinate
        y: Y coordinate  
        z: Z coordinate
        pointIndex: Index of the point to move (0-based)
    """
    cmd = {"action": "move", "point": pointIndex, "position": [x, y, z]}
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(5.0)  # 5 second timeout
            s.connect(("127.0.0.1", 18944))
            s.sendall(json.dumps(cmd).encode("utf-8"))
        return {"status": "ok", "pointIndex": pointIndex, "position": [x, y, z]}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@server.tool()
def add_markup_point(x: float, y: float, z: float, label: str = None):
    """Add a new markup point to 3D Slicer at the specified coordinates.
    
    Args:
        x: X coordinate
        y: Y coordinate
        z: Z coordinate
        label: Optional label for the point
    """
    cmd = {"action": "add", "position": [x, y, z], "label": label}
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(5.0)
            s.connect(("127.0.0.1", 18944))
            s.sendall(json.dumps(cmd).encode("utf-8"))
            # Receive response with the point index
            response = s.recv(1024).decode("utf-8")
            result = json.loads(response)
        return result
    except Exception as e:
        return {"status": "error", "message": str(e)}

@server.tool()
def list_markup_points():
    """Get a list of all markup points currently in 3D Slicer."""
    cmd = {"action": "list"}
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(5.0)
            s.connect(("127.0.0.1", 18944))
            s.sendall(json.dumps(cmd).encode("utf-8"))
            response = s.recv(4096).decode("utf-8")
            result = json.loads(response)
        return result
    except Exception as e:
        return {"status": "error", "message": str(e)}

@server.tool()
def delete_markup_point(pointIndex: int):
    """Delete a specific markup point from 3D Slicer.
    
    Args:
        pointIndex: Index of the point to delete (0-based)
    """
    cmd = {"action": "delete", "point": pointIndex}
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(5.0)
            s.connect(("127.0.0.1", 18944))
            s.sendall(json.dumps(cmd).encode("utf-8"))
        return {"status": "ok", "deleted": pointIndex}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@server.tool()
def clear_all_markup_points():
    """Remove all markup points from 3D Slicer."""
    cmd = {"action": "clear"}
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(5.0)
            s.connect(("127.0.0.1", 18944))
            s.sendall(json.dumps(cmd).encode("utf-8"))
        return {"status": "ok", "message": "All points cleared"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    server.run(transport="stdio")