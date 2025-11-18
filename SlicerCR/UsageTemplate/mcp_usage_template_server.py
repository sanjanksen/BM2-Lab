# mcp_usage_template_server.py
from mcp.server.fastmcp import FastMCP
import socket
import json

server = FastMCP("slicer-usage-template")

def send_command(command):
    """Helper function to send commands to Slicer"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(5.0)
            s.connect(("127.0.0.1", 18945))  # Using different port from markup module
            s.sendall(json.dumps(command).encode("utf-8"))
            response = s.recv(4096).decode("utf-8")
            return json.loads(response)
    except Exception as e:
        return {"status": "error", "message": str(e)}

@server.tool()
def select_demo(demo_number: int):
    """Select which demo to run (1-6).
    
    Args:
        demo_number: Demo number from 1 to 6
    """
    if demo_number < 1 or demo_number > 6:
        return {"status": "error", "message": "Demo number must be between 1 and 6"}
    
    cmd = {"action": "select_demo", "demo_number": demo_number}
    return send_command(cmd)

@server.tool()
def set_frequency(frequency: int):
    """Set the animation frequency (updates per second).
    
    Args:
        frequency: Frequency in Hz (e.g., 30 for 30 updates per second)
    """
    if frequency < 1 or frequency > 1000:
        return {"status": "error", "message": "Frequency must be between 1 and 1000 Hz"}
    
    cmd = {"action": "set_frequency", "frequency": frequency}
    return send_command(cmd)

@server.tool()
def start_animation():
    """Start the animation for the currently selected demo."""
    cmd = {"action": "start"}
    return send_command(cmd)

@server.tool()
def stop_animation():
    """Stop the currently running animation."""
    cmd = {"action": "stop"}
    return send_command(cmd)

@server.tool()
def get_animation_status():
    """Get the current status of the animation (running/stopped, demo number, frequency)."""
    cmd = {"action": "status"}
    return send_command(cmd)

@server.tool()
def reset_animation():
    """Reset the animation counter to 0."""
    cmd = {"action": "reset"}
    return send_command(cmd)

@server.tool()
def start_demo(demo_number: int, frequency: int = 30):
    """Select a demo, set frequency, and start animation in one command.
    
    Args:
        demo_number: Demo number from 1 to 6
        frequency: Frequency in Hz (default: 30)
    """
    if demo_number < 1 or demo_number > 6:
        return {"status": "error", "message": "Demo number must be between 1 and 6"}
    if frequency < 1 or frequency > 1000:
        return {"status": "error", "message": "Frequency must be between 1 and 1000 Hz"}
    
    # Send combined command
    cmd = {
        "action": "start_demo",
        "demo_number": demo_number,
        "frequency": frequency
    }
    return send_command(cmd)

if __name__ == "__main__":
    server.run(transport="stdio")