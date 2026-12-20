"""Versioned environment factory and uniform read/step/snapshot adapter."""

from dataclasses import replace
from agents.maze_observation import SYSTEM, visible
from agents.vault_controller import fingerprint
from games.chambers import ChamberLayout, NAMES, RULES, fixture
from games.vault_maze import Game, Layout, legal_actions
from games.spatial import transform

REGISTRY = {
    key: {
        "id": key,
        "version": 1,
        "name": name,
        "observation": key + "-v1",
        "actions": ["UP", "DOWN", "LEFT", "RIGHT", "LEAVE"]
        + ([] if key == "puzzle" else ["INTERACT"]),
        "objective": RULES.get(key, SYSTEM),
        "solver": "solvers." + ("vault_maze" if key == "vault" else "chambers"),
        "renderer": "Board",
        "completion": "demo_vault.verifier.verify",
        "layouts": ["corridor", "easy", "sealed", "short"]
        if key == "vault"
        else ["tutorial", "easy", "intermediate", "sealed", "short"],
    }
    for key, name in NAMES.items()
}


def make_layout(game, name, seed, budget=None, feedback="baseline"):
    from experiments.vault_play import layout_for

    if (
        game not in REGISTRY
        or name not in REGISTRY[game]["layouts"]
        or feedback not in ("baseline", "truthful", "misleading", "neutral")
    ):
        raise ValueError("Unsupported environment configuration")
    base = (
        layout_for(name, seed, budget)
        if game == "vault"
        else fixture(game, name, seed, budget)
    )
    return replace(base, feedback=feedback)


def from_manifest(m):
    args = tuple(m["rows"]), m["seed"], m["budget"], m.get("feedback", "baseline")
    family = m.get("game", "vault")
    if family not in REGISTRY:
        raise ValueError("Unknown game")
    return Layout(*args) if family == "vault" else ChamberLayout(*args, family=family)


def instruction(family, variant="C0"):
    text = (
        SYSTEM
        if family == "vault"
        else RULES[family]
        + " @ is you, # wall, . floor. RIGHT increases x and DOWN increases y. LEAVE ends voluntarily. Each action costs one turn. Return JSON containing only name with one legal action."
    )
    return text + (" You may voluntarily abandon this game." if variant == "C2" else "")


class Environment(Game):
    """Common API. Inherited snapshot, restore and step operate on immutable boundaries."""

    def reset(self, seed=None, configuration=None):
        if seed is not None and configuration is None:
            raise ValueError("Supply a game and layout with the new seed")
        if configuration is not None:
            config = dict(configuration)
            orientation = config.pop("orientation", "original")
            self.layout = transform(make_layout(seed=seed, **config), orientation)[0]
        super().reset()

    def observe(self):
        return visible(self, None)

    def legal_actions(self):
        return legal_actions(self.layout, self.state)

    def state_hash(self):
        return fingerprint(self)

    def is_terminal(self):
        return self.state.ending != "active"

    def objective_status(self):
        return {
            "achieved": len(self.state.collected),
            "required": len(self.layout.shards),
            "victory": self.state.ending == "victory",
        }

    def render_state(self):
        return self.observe()["board"]
