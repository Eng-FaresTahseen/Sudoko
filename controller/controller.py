# Controller: sits between the GUI (view) and the model.
# The view never touches the algorithms directly, it only calls these methods.
import time
from model.board import Board
from model.generator import generate_puzzle
from model.backtracking import solve, is_solvable, solve_with_trace
from model.csp import solve_with_arc_consistency, make_domains, copy_domains


class SudokuController:
    def __init__(self):
        self.board = Board()        # current board shown in the GUI
        self.trace = []             # last AC-3 trace (for animation / report)
        self.solve_time = 0.0       # seconds taken by the last solve

    # ---------- Mode 1: random puzzle ----------

    def generate(self, difficulty="medium"):
        """Generate a solvable puzzle and RETURN it (does not touch self.board,
        so it is safe to run in a worker thread)."""
        puzzle, _ = generate_puzzle(difficulty)
        return puzzle

    def new_puzzle(self, difficulty="medium"):
        """Generate a solvable puzzle (backtracking) and make it the current board."""
        self.board = self.generate(difficulty)
        self.trace = []
        return self.board

    # ---------- Mode 2: user input ----------

    def load_grid(self, grid):
        """Load a 9x9 list of lists (0 = empty). Given numbers become fixed."""
        self.board = Board(grid)
        self.trace = []
        return self.board

    def set_cell(self, r, c, v):
        """Interactive input (bonus). Returns the set of cells that violate the rules,
        so the view can paint them red after every number."""
        self.board.write(r, c, v)           # user cells are not 'fixed'
        return self.board.find_conflicts()

    def validate(self, board=None):
        """Check the input with backtracking. Returns (ok, message).
        A board can be passed in (a copy) so this can run in a worker thread."""
        board = board if board is not None else self.board
        if board.find_conflicts():
            return False, "The board has conflicting numbers."
        if not is_solvable(board):
            return False, "The board has no solution."
        return True, "The board is valid and solvable."

    # ---------- solving ----------

    def solve_backtracking(self, board=None):
        """Solve with plain backtracking. Returns (board or None, seconds)."""
        b = (board if board is not None else self.board).copy()
        t = time.perf_counter()
        ok = solve(b)
        self.solve_time = time.perf_counter() - t
        return (b if ok else None), self.solve_time

    def solve_backtracking_traced(self, board=None):
        """Backtracking again, but recording every try/undo step for the animation.
        Returns (board or None, trace). (The time is measured by solve_backtracking.)"""
        return solve_with_trace(board if board is not None else self.board)

    def solve_ac3(self, board=None):
        """Solve with AC-3 (+ search if needed). Returns (board or None, trace, seconds)."""
        board = board if board is not None else self.board
        t = time.perf_counter()
        result, trace = solve_with_arc_consistency(board)
        self.solve_time = time.perf_counter() - t
        self.trace = trace
        return result, trace, self.solve_time

    # ---------- helpers for the animation / report ----------

    def initial_domains(self):
        """Domains before AC-3 starts: the view replays the trace on top of these."""
        return make_domains(self.board)

    @staticmethod
    def apply_step(domains, step, stack):
        """Apply ONE trace entry to `domains` (modifies it in place).
        `stack` keeps snapshots so a 'backtrack' step can undo a failed guess.
        Returns the cell that changed."""
        phase = step["phase"]
        if phase == "guess":
            stack.append(copy_domains(domains))         # save state before the guess
            domains[step["xi"]] = set(step["new_domain"])
        elif phase == "backtrack":
            domains.clear()
            domains.update(stack.pop())                 # go back to before the guess
        else:
            domains[step["xi"]] = set(step["new_domain"])
        return step["xi"]

    @staticmethod
    def step_text(step):
        """One readable line per step (log panel + report arc consistency tree)."""
        if step["phase"] == "try":
            return f"TRY       {step['cell']} = {step['value']}"
        if step["phase"] == "undo":
            return f"BACKTRACK {step['cell']} = {step['value']} failed, undo"
        xi, xj = step["xi"], step["xj"]
        if step["phase"] == "guess":
            return f"GUESS   {xi} = {step['new_domain'][0]}"
        if step["phase"] == "backtrack":
            return f"BACKTRACK  undo guess at {xi}"
        return (f"{step['phase']}: revise({xi}, {xj})  "
                f"removed {step['removed']}  ->  domain {step['new_domain']}")

    def trace_to_text(self):
        return "\n".join(f"{i + 1:4d}. {self.step_text(s)}" for i, s in enumerate(self.trace))

    # ---------- report: time comparison ----------

    def benchmark(self, runs=5):
        """Average solve time for easy / medium / hard (backtracking vs AC-3)."""
        rows = []
        for level in ("easy", "medium", "hard"):
            bt_total = ac_total = steps = 0
            for _ in range(runs):
                self.new_puzzle(level)
                _, t1 = self.solve_backtracking()
                _, trace, t2 = self.solve_ac3()
                bt_total += t1
                ac_total += t2
                steps += len(trace)
            rows.append((level, bt_total / runs, ac_total / runs, steps // runs))
        return rows
