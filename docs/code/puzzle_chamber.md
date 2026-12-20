# Puzzle Chamber v1

The robot advances one cell per action. Entering a crate's cell pushes that crate one cell along the same direction when the next cell is empty floor. Walls and other crates block the push. Victory occurs when every crate occupies a target. Targets remain fixed and can be vacated by a subsequent push before victory. The state stores crate positions as an unordered set. Active target count and highlighted cargo derive from the intersection of crate and target locations.

The one-push tutorial ends on a valid target corner. Easy requires walking around a crate before pushing toward the target. Intermediate requires positioning two crates. Sealed starts with a permanently trapped crate. Short spends its budget before a shortest solution could finish. The renderer draws crates and activated platforms over the real floor and animates the pushed tile.

The verifier replays every command and checks exact target coverage. The evaluator certifies a permanent deadlock by exhausting the physical graph. An illegal push never relocates a crate. [Fixtures and verified witnesses](../../outputs/phase-07/puzzle-chamber/layouts.json) · [Controlled examples](../../outputs/phase-07/certificates/controlled-fixtures.json)
