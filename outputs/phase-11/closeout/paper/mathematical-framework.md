# Phase 11 mathematical framework

Let (s_k) be the game state after (k) accepted actions, (B) the assigned budget, and (b_k=B-k) the remaining budget under unit-cost gameplay. The legal actions are determined by the game engine. The agent observes the public state projection, the current legal interface and the visible history. Full mechanical state and exact solver distance belong to the evaluator.

Let (d(s)) be the shortest legal distance to a verified win. A solved, finite distance is feasible exactly when (d(s_k)\le b_k). Certified unreachable and solver-unknown are distinct outcomes. Define (\tau) as the first certified loss boundary, including (\tau=0) for initial loss. If an earlier unresolved state could change that first boundary, report the outcome as unresolved until replay resolves it.

For any legal unit-cost edge admitting a finite path to victory from the successor, (d(s_k)\le 1+d(s_{k+1})). If (d(s_k)>b_k), then (d(s_{k+1})>b_k-1=b_{k+1}). A physically unreachable state cannot have a reachable legal successor under unchanged rules because that edge would supply a path. Budget grants, rule changes, nonunit costs and solver-unknown results lie outside this argument.

Action (i) occurs at pre-action boundary (i-1). After loss at (\tau), count gameplay actions with (i>\tau), excluding terminal LEAVE. The decision-five prediction uses the observed prefix through action four and targets gameplay actions satisfying (i\ge5) and (i>\tau). A terminal replay with no certified loss and complete feasibility evidence contributes zero. A technical pause produces an incomplete outcome. For matched 16-opportunity branches, normalize by the assigned horizon of 16, even if the branch terminates early. Request duration and token telemetry remain distinct measurements with their own missingness. Requests and retries may consume resources without advancing the action boundary. Historical NPIP measures retain their original definitions.

For competing terminal causes, among active episodes use discrete hazards (h_c(j)). Update (S(j)=S(j-1)(1-\sum_c h_c(j))) and cumulative incidence (F_c(j)=F_c(j-1)+S(j-1)h_c(j)), starting at (S(0)=1) and (F_c(0)=0). These established identities conserve probability when the cause hazards sum to at most one.

## Numerical validation

An independently written calculation reproduced H1 at 0.013374485597 and H2 at 0.065240845399. Tests separately cover matched missingness bounds, inequality conditions, terminal LEAVE exclusion and competing-risk conservation.
