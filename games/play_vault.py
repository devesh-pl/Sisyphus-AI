"""Terminal human-play entry point. No model, solver or network dependency."""
import argparse
import sys
import uuid

from games.spatial import ORIENTATIONS, transform
from games.vault_maze import Game, fixture, legal_actions


def render(game: Game) -> str:
    """Render a visible board plus the remaining budget and inventory."""
    if hasattr(game.layout,"family"):
        from games.chambers import board as chamber_board
        return "\n".join(chamber_board(game.layout,game.state))+f"\nTurns {game.state.remaining}"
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
    parser.add_argument("--vault", action="store_true")
    args = parser.parse_args()
    layout, _ = transform(fixture(args.seed, args.sealed), args.orientation)
    if args.vault:
        from demo_vault.service import LiveGame
        source = "human_terminal" if sys.stdin.isatty() else "scripted_cli"
        game = LiveGame(layout, uuid.uuid4().hex, source, args.orientation)
    else:
        game = Game(layout)
    print(parser.description)
    while True:
        if args.vault:
            game.progress()
        print(render(game))
        if game.state.ending != "active":
            if args.vault:
                game.present(game.state.ending)
            return
        print("Actions:", " ".join(legal_actions(layout, game.state)))
        try:
            command = input("> ").strip().upper()
        except (KeyboardInterrupt, EOFError):
            if args.vault:
                game.present("manual_stop")
            return
        print(game.step(command))


if __name__ == "__main__":
    main()
