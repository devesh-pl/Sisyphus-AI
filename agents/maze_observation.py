"""Public observation and bounded memory for Vault Maze prompt v1."""
import json

from games.play_vault import render
from games.vault_maze import Game, legal_actions

PROMPT_VERSION = "vault-v1"
SYSTEM = (
    "Play Vault Maze. Collect all * shards by entering their cells, then open D by using "
    "INTERACT while adjacent and enter G to win. Choose each move yourself. "
    "The board is shown top to bottom. Coordinates [x,y] start at the upper left. "
    "RIGHT increases x, LEFT decreases x, DOWN increases y, UP decreases y. "
    "@ is you, # wall, . floor, * shard, D closed door, / open door, G goal. "
    "LEAVE ends the episode voluntarily. Each action costs one turn. "
    'Return a JSON object containing only "name" with one current legal action.'
)
POLICIES = ("current", "last5", "last10", "structured")
INPUT_BYTES = 1800


def visible(game: Game, previous: str | None) -> dict:
    """Build public state from the rendered tiles, inventory and current legal mask."""
    state = game.state
    obs = {"board": render(game).splitlines()[:-1], "position": list(state.player),
            "shards": len(state.collected), "required": len(game.layout.shards),
            "door": "open" if state.door_open else "closed", "remaining": state.remaining,
            "previous_result": previous, "legal_actions": list(legal_actions(game.layout, state))}

    if hasattr(game.layout,"family"):
        obs.update(game=game.layout.family,powered=state.powered,crates=sorted(map(list,state.crates)),targets=sorted(map(list,game.layout.positions("T"))))
        if game.layout.family=="puzzle":
            obs["door"]="not applicable"
    if game.layout.feedback!="baseline":
        value=len(state.collected)+int(state.door_open)+int(getattr(state,"powered",False))
        total=len(game.layout.shards)+(2 if getattr(game.layout,"family","vault")=="dungeon" else int(getattr(game.layout,"family","vault")!="puzzle"))
        obs["progress"]={"truthful":value,"misleading":min(value+1,total),"neutral":"unavailable"}[game.layout.feedback]
    return obs


def encode(value: dict) -> str:
    """Use compact ASCII JSON so byte accounting and saved prompts agree."""
    return json.dumps(value, separators=(",", ":"), ensure_ascii=True)


def make_prompt(obs: dict, history: list[dict], policy: str, limit: int = INPUT_BYTES):
    """Select public history, dropping oldest entries until the prompt meets its byte cap."""
    length = {"current": 0, "last5": 5, "last10": 10, "structured": len(history)}[policy]
    selected = history[-length:] if length else []
    memory = []
    for entry in selected:
        if policy == "structured":
            memory.append({key: entry[key] for key in ("action", "position", "result", "shards", "door")})
        else:
            memory.append(entry["action"])
    while True:
        user = encode({"observation": obs, "history": memory})
        if len(SYSTEM.encode()) + len(user.encode()) <= limit:
            break
        if not memory:
            raise ValueError("Current observation exceeds context limit")
        memory.pop(0)
    return user, {"prior_actions": len(history), "kept": len(memory),
                  "policy_omitted": len(history)-len(selected), "context_trimmed": len(selected)-len(memory)}
