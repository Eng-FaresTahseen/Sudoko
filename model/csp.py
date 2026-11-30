# Sudoku as a CSP, solved with AC-3 (arc consistency).
#   Variables  : the 81 cells (r, c)
#   Domains    : dict  cell -> set of possible values (1..9)
#   Constraints: two cells in the same row/column/box must be different

# ---------- neighbors and arcs ----------

def build_neighbors():
    """For each cell, find all cells that share a row, column or box with it."""
    neighbors = {}
    for r in range(9):
        for c in range(9):
            cells = set()
            for k in range(9):
                cells.add((r, k))   # row
                cells.add((k, c))   # column
            box_r = 3 * (r // 3)
            box_c = 3 * (c // 3)
            for i in range(box_r, box_r + 3):
                for j in range(box_c, box_c + 3):
                    cells.add((i, j))   # box
            cells.discard((r, c))       # a cell is not its own neighbor
            neighbors[(r, c)] = cells
    return neighbors

NEIGHBORS = build_neighbors()

# every arc (xi, xj) = 81 cells * 20 neighbors = 1620 arcs
ALL_ARCS = []
for xi in NEIGHBORS:
    for xj in NEIGHBORS[xi]:
        ALL_ARCS.append((xi, xj))


# ---------- domains ----------

def make_domains(board):
    """Initial domain reduction: given cell -> {value}, empty cell -> {1..9}."""
    domains = {}
    for r in range(9):
        for c in range(9):
            if board.get(r, c) != 0:
                domains[(r, c)] = {board.get(r, c)}
            else:
                domains[(r, c)] = set(range(1, 10))
    return domains


def copy_domains(domains):
    return {cell: set(values) for cell, values in domains.items()}


def domains_to_board(domains, original):
    """Cells with one value are written into a new Board."""
    board = original.copy()                  # keeps the fixed cells
    for (r, c), values in domains.items():
        if len(values) == 1:
            board.set(r, c, list(values)[0]) # fixed cells are skipped, they already have it
    return board


# ---------- AC-3 ----------

def revise(domains, xi, xj):
    """Remove values from Xi that have no consistent value in Xj.
    Constraint is Xi != Xj, so value v of Xi is supported if Xj has any value != v.
    Returns the list of removed values."""
    removed = []
    for v in list(domains[xi]):
        supported = False
        for w in domains[xj]:
            if w != v:
                supported = True
                break
        if not supported:
            domains[xi].remove(v)
            removed.append(v)
    return removed


def ac3(domains, arcs, trace, phase="AC-3"):
    """Enforce arc consistency on the given arcs.
    Every effective revise is saved in `trace` (this is the arc consistency tree).
    Returns False if some domain becomes empty (no solution)."""
    queue = list(arcs)
    while len(queue) > 0:
        xi, xj = queue.pop(0)
        removed = revise(domains, xi, xj)
        if len(removed) > 0:
            trace.append({
                "xi": xi,                              # cell that lost values
                "xj": xj,                              # cell that caused it
                "removed": sorted(removed),
                "new_domain": sorted(domains[xi]),
                "phase": phase,
            })
            if len(domains[xi]) == 0:
                return False
            # Xi changed, so re-check every arc (Xk, Xi)
            for xk in NEIGHBORS[xi]:
                if xk != xj:
                    queue.append((xk, xi))
    return True


# ---------- search (only if AC-3 alone is not enough) ----------

def search(domains, trace):
    """Guess a value, run AC-3 again, and go back if it fails."""
    unsolved = [cell for cell in domains if len(domains[cell]) > 1]
    if len(unsolved) == 0:
        return domains                      # all cells have one value

    # pick the cell with the smallest domain
    cell = min(unsolved, key=lambda c: len(domains[c]))

    for v in sorted(domains[cell]):
        new_domains = copy_domains(domains)
        new_domains[cell] = {v}
        trace.append({"xi": cell, "xj": cell, "removed": [],
                      "new_domain": [v], "phase": "guess"})
        arcs = [(nb, cell) for nb in NEIGHBORS[cell]]
        if ac3(new_domains, arcs, trace, "AC-3 (after guess)"):
            result = search(new_domains, trace)
            if result is not None:
                return result
        # this guess failed: record a backtrack so the GUI can undo the branch
        trace.append({"xi": cell, "xj": cell, "removed": [],
                      "new_domain": [], "phase": "backtrack"})
    return None


# ---------- main function used by the controller ----------

def solve_with_arc_consistency(board):
    """Return (solved_board, trace). solved_board is None if there is no solution."""
    trace = []
    domains = make_domains(board)

    if not ac3(domains, ALL_ARCS, trace):
        return None, trace

    all_single = all(len(v) == 1 for v in domains.values())
    if not all_single:                      # AC-3 stalled, we need guessing
        domains = search(domains, trace)
        if domains is None:
            return None, trace

    return domains_to_board(domains, board), trace