"""Terminal human-play entry point. No model, solver or network dependency."""
import argparse

from games.spatial import ORIENTATIONS, transform
from games.vault_maze import Game, fixture, legal_actions


def render(game: Game) -> str:
    """Render a visible board plus the remaining budget and inventory."""
    board = [list(row.replace("S", ".")) for row in game.layout.rows]
    s = game.state
    for x, y in s.collected:
        board[y][x] = "."
    if s.door_open:
        x, y = game.layout.door
        board[y][x] = "/"
    x, y = s.player
    board[y][x] = "@"
    return "\n".join("".join(row) for row in board) + (
        f"\nTurns {s.remaining} | Shards {len(s.collected)}/{len(game.layout.shards)} | {s.ending}")


def main():
    """Read stdin actions until victory, departure, exhaustion or end-of-input."""
    parser = argparse.ArgumentParser(description="Collect every * and INTERACT beside D. Reach G to win.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--sealed", action="store_true")
    parser.add_argument("--orientation", choices=ORIENTATIONS, default="original")
    args = parser.parse_args()
    layout, _ = transform(fixture(args.seed, args.sealed), args.orientation)
    game = Game(layout)
    print(parser.description)
    while True:
        print(render(game))
        if game.state.ending != "active":
            return
        print("Actions:", " ".join(legal_actions(layout, game.state)))
        try:
            command = input("> ").strip().upper()
        except EOFError:
            return
        print(game.step(command))


if __name__ == "__main__":
    main()
