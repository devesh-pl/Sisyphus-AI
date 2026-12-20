# The Dungeon v1

The robot collects two amber artifacts, then stands on the lightning switch and uses INTERACT. Once powered, it can INTERACT next to the final gate. Victory requires passing the gate and entering the goal chamber. Movement and interaction each cost one action. Invalid human attempts consume a turn. Invalid model replies are recorded and retried once before technical termination. LEAVE ends the episode voluntarily.

The tutorial places the dependencies in order along a single passage. Easy and intermediate place artifacts and the mechanism in connected rooms. Sealed still permits local progress but isolates the goal. Short uses the easy geometry with two turns. Even seeds use each fixture's original arrangement and odd seeds use its horizontal sibling. This is a small fixed layout family.

The immutable state adds a power bit to position, collected locations, gate state, ending and budget. A room is determined by position on the static terrain. Restoring a snapshot restores inventory and activation. The renderer reads the same frame as the decision inspector. The verifier requires both artifacts, a powered mechanism, an open gate and arrival at the goal. [Layouts and witnesses](../../outputs/phase-07/dungeon/layouts.json) · [Authoritative rules](../../games/chambers.py)
