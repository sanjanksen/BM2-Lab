from mcp.server.fastmcp import FastMCP
import socket, json
from gpt4all import GPT4All

# ----------------------------
# Initialize MCP server
# ----------------------------
mcp = FastMCP("slicer-controller")

# ----------------------------
# Load local LLM
# ----------------------------
model = GPT4All("Meta-Llama-3-8B-Instruct.Q4_0.gguf")

def parse_instruction_local(instruction: str):
    """
    Convert a natural language instruction into a dictionary with keys: point, x, y, z
    """
    prompt = f"""
    You are a helpful assistant for controlling 3D Slicer.
    Convert the instruction into JSON with keys: point, x, y, z.
    Instruction: "{instruction}"
    JSON:
    """
    response = model.generate(prompt, n_predict=200)
    
    try:
        # Grab the JSON part from the model output
        json_text = response.split("JSON:")[-1].strip()
        return json.loads(json_text)
    except json.JSONDecodeError:
        raise ValueError(f"Could not parse JSON from LLM output:\n{response}")

# ----------------------------
# MCP tools
# ----------------------------
@mcp.tool()
def move_markup_point(point: int, x: float, y: float, z: float):
    """
    Move a markup point in 3D Slicer to the given coordinates.
    """
    command = {
        "action": "move",
        "point": 0,
        "position": [x, y, z]
    }
    send_to_slicer(command)
    return {"status": "sent", "command": command}

@mcp.tool()
def move_from_instruction(instruction: str):
    """
    Take a natural language instruction, parse it via LLM, and move the markup point.
    """
    args = parse_instruction_local(instruction)
    return move_markup_point(**args)

# ----------------------------
# Slicer communication
# ----------------------------
def send_to_slicer(command):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect(("127.0.0.1", 18944))
    s.send(json.dumps(command).encode())
    s.close()

    

# ----------------------------
# Run MCP server
# ----------------------------
if __name__ == "__main__":
    print("MCP server running. You can call move_from_instruction() via a client.")
    mcp.run()
