# The Board class holds the state of the game.
# The whole 9x9 grid is stored in ONE integer (bit manipulation):
#   every cell uses 4 bits (a value 0..9 fits in 4 bits)
#   cell (r, c) starts at bit position (r * 9 + c) * 4

BITS = 4               # bits per cell
MASK = 0b1111          # four 1-bits, used to cut out one cell


class Board:
    def __init__(self, grid=None):
        # grid is an optional 9x9 list of lists, 0 means an empty cell
        self.state = 0              # the whole board in one int
        self.fixed = set()          # cells given in the puzzle (user can't change)

        if grid is not None:
            for r in range(9):
                for c in range(9):
                    if grid[r][c] != 0:
                        self.write(r, c, grid[r][c])
                        self.fixed.add((r, c))

    # ---------- bit manipulation ----------

    def shift_of(self, r, c):
        """Bit position where the cell starts."""
        return (r * 9 + c) * BITS

    def get(self, r, c):
        """Read a cell: move it to the right end and keep 4 bits."""
        return (self.state >> self.shift_of(r, c)) & MASK

    def write(self, r, c, v):
        """Write a cell: clear its 4 bits, then put the new value."""
        shift = self.shift_of(r, c)
        self.state = self.state & ~(MASK << shift)   # clear
        self.state = self.state | (v << shift)       # set

    # ---------- game functions ----------

    def set(self, r, c, v):
        """Put v in the cell. Returns False if the cell is fixed."""
        if (r, c) in self.fixed:
            return False
        self.write(r, c, v)
        return True

    def clear(self, r, c):
        return self.set(r, c, 0)

    def is_valid_move(self, r, c, v):
        """True if v in cell (r, c) does not break a row/column/box rule."""
        for k in range(9):
            if k != c and self.get(r, k) == v:       # same row
                return False
            if k != r and self.get(k, c) == v:       # same column
                return False

        box_r = 3 * (r // 3)
        box_c = 3 * (c // 3)
        for i in range(box_r, box_r + 3):
            for j in range(box_c, box_c + 3):
                if (i, j) != (r, c) and self.get(i, j) == v:   # same box
                    return False
        return True

    def find_conflicts(self):
        """Set of (r, c) cells that clash with another cell."""
        bad = set()
        for r in range(9):
            for c in range(9):
                v = self.get(r, c)
                if v != 0 and not self.is_valid_move(r, c, v):
                    bad.add((r, c))
        return bad

    def is_full(self):
        for r in range(9):
            for c in range(9):
                if self.get(r, c) == 0:
                    return False
        return True

    def is_solved(self):
        return self.is_full() and len(self.find_conflicts()) == 0

    def copy(self):
        new_board = Board()
        new_board.state = self.state        # ints can't be changed, so this is a real copy
        new_board.fixed = set(self.fixed)
        return new_board

    def to_grid(self):
        """Convert to a 9x9 list of lists (useful for printing or the GUI)."""
        return [[self.get(r, c) for c in range(9)] for r in range(9)]

    def print_board(self):
        for row in self.to_grid():
            print(row)