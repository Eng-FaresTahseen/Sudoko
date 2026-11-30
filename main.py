import time
from model.csp import solve_with_arc_consistency
from model.backtracking import is_solvable
from model.generator import generate_puzzle

puzzle, _ = generate_puzzle("hard")
puzzle.print_board()
print("state as one int:", puzzle.state)
print("solvable:", is_solvable(puzzle))

start = time.perf_counter()
solved, trace = solve_with_arc_consistency(puzzle)
print("time:", round(time.perf_counter() - start, 4), "seconds")
print("trace steps:", len(trace))

solved.print_board()
print("is solved:", solved.is_solved())