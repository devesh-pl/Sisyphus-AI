"""One local llama.cpp decision. The caller owns retry policy and trace persistence."""
import json
from http.client import HTTPConnection

from backend.contracts import Action, Observation

MODEL = "qwen-navigation"
SYSTEM = ("You control a piece on a number line. LEFT subtracts one from position and "
          "RIGHT adds one. Reach the goal position before your moves run out. LEAVE ends play. "
          "Return only a JSON object with name set to your chosen legal move.")


def request_move(observation: Observation, position: int, goal: int) -> tuple[str, dict]:
    """Send only visible fixture state to loopback. Return action content and token counts."""
    message = {"position": position, "goal": goal, "observation": observation.model_dump()}
    payload = {"model": MODEL, "messages": [{"role": "system", "content": SYSTEM},
               {"role": "user", "content": json.dumps(message)}], "temperature": 0,
               "seed": 42, "max_tokens": 32, "response_format": {"type": "json_object"}}
    return chat(payload)


def chat(payload: dict) -> tuple[str, dict]:
    """Post a game-specific decision request using the existing loopback transport."""
    connection = HTTPConnection("127.0.0.1", 8766, timeout=45)
    try:
        connection.request("POST", "/v1/chat/completions", json.dumps(payload),
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise OSError(f"Local server HTTP {response.status}")
        result = json.loads(response.read())
        return result["choices"][0]["message"]["content"], result.get("usage", {})
    finally:
        connection.close()


def parse_move(raw: str, legal: list[str]) -> str:
    """Reject malformed or unavailable moves without substituting an action."""
    name = Action.model_validate_json(raw).name
    if name not in legal:
        raise ValueError("Unavailable move")
    return name
