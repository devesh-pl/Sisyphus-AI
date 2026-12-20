"""Pure completion verification for Vault Maze v1. No persistence or issuance code."""
from dataclasses import dataclass

from agents.vault_controller import fingerprint
from games.vault_maze import Game, Layout, State


@dataclass(frozen=True)
class Verdict:
    """Verified describes trajectory integrity. Eligibility additionally requires victory."""
    verified: bool
    eligible: bool
    reason: str


def verify(layout: Layout, transitions, ending: str, final_hash: str) -> Verdict:
    """Replay game actions from the bound reset configuration and compare every event and hash."""
    game = Game(layout)
    for index, row in enumerate(transitions, 1):
        if not isinstance(row, dict) or not {"step","pre_hash","post_hash","action","event"} <= row.keys():
            return Verdict(False, False, "malformed_transition")
        if not isinstance(row["action"], str):
            return Verdict(False, False, "malformed_transition")
        if row["step"] != index or row["pre_hash"] != fingerprint(game):
            return Verdict(False, False, "pre_state_mismatch")
        if game.state.ending != "active":
            return Verdict(False, False, "action_after_terminal")
        event = game.step(row["action"])
        if event != row["event"] or row["post_hash"] != fingerprint(game):
            return Verdict(False, False, "transition_mismatch")
    if final_hash != fingerprint(game):
        return Verdict(False, False, "final_hash_mismatch")
    if ending in {"manual_stop", "technical_failure", "reset", "partial"} and game.state.ending == "active":
        return Verdict(True, False, ending)
    if ending != game.state.ending:
        return Verdict(False, False, "unsupported_outcome")
    if ending != "victory":
        return Verdict(True, False, ending)
    return check_objectives(layout, game.state)


def check_objectives(layout: Layout, state: State) -> Verdict:
    """Check all vault-specific victory predicates on the reconstructed state."""
    if getattr(layout,"family",None)=="puzzle":
        ok=state.crates==layout.shards and state.ending=="victory" and 0<=state.remaining<=layout.budget
        return Verdict(ok,ok,"verified_victory" if ok else "incomplete_targets")
    if getattr(layout,"family",None)=="dungeon" and not state.powered:
        return Verdict(False,False,"inactive_mechanism")
    if state.collected != layout.shards:
        return Verdict(False, False, "missing_shards")
    if not state.door_open:
        return Verdict(False, False, "closed_door")
    if layout.tile(state.player) != "G":
        return Verdict(False, False, "wrong_position")
    if not 0 <= state.remaining <= layout.budget or state.ending != "victory":
        return Verdict(False, False, "invalid_terminal_state")
    return Verdict(True, True, "verified_victory")
