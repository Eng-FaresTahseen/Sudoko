# Random puzzle generator. Backtracking makes sure the puzzle is solvable.
import random
from model.board import Board
from model.backtracking import solve, count_solutions

# how many numbers are given in the puzzle
CLUES = {"easy": 40, "medium": 32, "hard": 26}


def generate_puzzle(difficulty="medium"):
    """Return (puzzle, solution), both are Board objects."""
    # 1) make a random full valid board
    solution = Board()
    solve(solution, randomize=True)

    # 2) remove numbers one by one, keeping exactly one solution
    puzzle = solution.copy()
    cells = [(r, c) for r in range(9) for c in range(9)]
    random.shuffle(cells)

    clues = 81
    for r, c in cells:
        if clues <= CLUES[difficulty]:
            break
        old = puzzle.get(r, c)
        puzzle.set(r, c, 0)
        if count_solutions(puzzle.copy()) == 1:
            clues -= 1                       # removal is fine
        else:
            puzzle.set(r, c, old)            # puzzle became ambiguous, put it back

    # building a new Board marks the remaining numbers as fixed
    puzzle = Board(puzzle.to_grid())
    return puzzle, solution