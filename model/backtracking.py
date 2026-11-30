# Simple backtracking: used to check the input and to generate puzzles.
import random


def find_best_cell(board):
    """Pick the empty cell with the fewest possible values.
    Returns (cell, candidates), or (None, []) if the board is full."""
    best_cell = None
    best_candidates = []
    for r in range(9):
        for c in range(9):
            if board.get(r, c) == 0:
                candidates = []
                for v in range(1, 10):
                    if board.is_valid_move(r, c, v):
                        candidates.append(v)
                if best_cell is None or len(candidates) < len(best_candidates):
                    best_cell = (r, c)
                    best_candidates = candidates
    return best_cell, best_candidates


def solve(board, randomize=False):
    """Solve the board in place. Returns True if solved."""
    cell, candidates = find_best_cell(board)
    if cell is None:
        return True                          # no empty cells left

    if randomize:
        random.shuffle(candidates)

    r, c = cell
    for v in candidates:
        board.set(r, c, v)                   # try a value
        if solve(board, randomize):
            return True
        board.set(r, c, 0)                   # it failed, undo (backtrack)
    return False


def is_solvable(board):
    """Check user input: no conflicts and at least one solution."""
    if len(board.find_conflicts()) > 0:
        return False
    return solve(board.copy())               # solve a copy, keep the original


def count_solutions(board, limit=2):
    """Count solutions but stop at `limit` (we only need 0, 1 or 2+)."""
    cell, candidates = find_best_cell(board)
    if cell is None:
        return 1

    r, c = cell
    total = 0
    for v in candidates:
        board.set(r, c, v)
        total += count_solutions(board, limit - total)
        board.set(r, c, 0)
        if total >= limit:
            break
    return total


def solve_with_trace(board):
    """Same algorithm as solve(), but it also records every step (for the animation).
    Works on a copy. Returns (solved_board or None, trace).
    trace entries: {"phase": "try",  "cell": (r, c), "value": v}   a value was placed
                   {"phase": "undo", "cell": (r, c), "value": v}   it failed, removed (backtrack)"""
    b = board.copy()
    trace = []

    def rec():
        cell, candidates = find_best_cell(b)
        if cell is None:
            return True
        r, c = cell
        for v in candidates:
            b.set(r, c, v)
            trace.append({"phase": "try", "cell": cell, "value": v})
            if rec():
                return True
            b.set(r, c, 0)
            trace.append({"phase": "undo", "cell": cell, "value": v})
        return False

    ok = rec()
    return (b if ok else None), trace
