# Game screen: the 9x9 board (left) + controls and log (right).
#   Mode 1: random puzzle, the AI solves it (animated arc consistency)
#   Mode 2: the user types a board (checked after every number), then the AI solves it
import queue
import threading
import tkinter as tk
from view import theme
from view.widgets import Btn

SPEEDS = [800, 400, 200, 100, 50, 25, 10, 5, 2, 1]    # delay (ms) per step, slider 1..10
LEVELS = ["easy", "medium", "hard"]


class GameScreen(tk.Frame):
    def __init__(self, parent, mode, controller, on_back):
        super().__init__(parent, bg=theme.BG)
        self.win = parent.winfo_toplevel()
        self.mode = mode
        self.ctrl = controller
        self.on_back = on_back

        # ---- state of what is drawn ----
        self.givens = None          # set of given cells (None = use board.fixed)
        self.domains = None         # dict cell -> set, while the AC-3 replay is running
        self.solved_board = None    # Board shown after a solve finished
        self.conflicts = set()      # cells painted red (mode 2)
        self.sel = None             # selected cell (mode 2)
        self.hl_i = None            # animation highlight: Xi (lost values)
        self.hl_j = None            # animation highlight: Xj (caused it)
        self.locked = False         # True after a solve starts (no more typing)
        self.show_cand = True       # draw the candidates of unsolved cells
        self.level = "medium"
        self.times = {}             # {"AC-3": seconds, "Backtracking": seconds}

        # ---- state of the background worker (keeps the window from freezing) ----
        self.busy = False           # a worker thread is running
        self.job = 0                # id of the current job (old results are ignored)
        self.poll_id = None

        # ---- state of the animation ----
        self.trace = []
        self.stack = []             # snapshots, to undo failed guesses
        self.i = 0                  # next trace step to show
        self.playing = False
        self.after_id = None
        self.final = None           # board found by the solver
        self.kind = None            # which replay is running: "ac3" or "bt"
        self.bt_board = None        # board being filled during the backtracking replay
        self.hl_bad = False         # True when the highlighted step is a backtrack (undo)

        # board size follows the screen height
        self.size = int(self.win.winfo_screenheight() * 0.78) // 9 * 9
        self.cell = self.size // 9
        self.pad = 3

        self.build_ui()
        if mode == 1:
            self.new_puzzle()
        else:
            self.clear_board()
        self.canvas.focus_set()

    # =====================================================================
    # building the UI
    # =====================================================================

    def build_ui(self):
        s = lambda n: theme.scaled(self.win, n)

        # ---- left: the board ----
        left = tk.Frame(self, bg=theme.BG)
        left.pack(side="left", fill="both", expand=True)
        total = self.size + 2 * self.pad
        self.canvas = tk.Canvas(left, width=total, height=total, bg=theme.BG,
                                highlightthickness=0)
        self.canvas.place(relx=0.5, rely=0.5, anchor="center")
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Key>", self.on_key)
        self.draw_grid_lines()

        # ---- right: controls ----
        right = tk.Frame(self, bg=theme.BG, width=s(560))
        right.pack(side="right", fill="y", padx=(0, 30), pady=25)
        right.pack_propagate(False)

        top = tk.Frame(right, bg=theme.BG)
        top.pack(fill="x")
        Btn(top, "< Back", self.go_back, bg=theme.PANEL_HOV, fg=theme.TEXT, size=13).pack(side="left")
        title = "Mode 1 - Watch the AI" if self.mode == 1 else "Mode 2 - Enter your board"
        tk.Label(top, text=title, bg=theme.BG, fg=theme.ACCENT if self.mode == 1 else theme.ACCENT_2,
                 font=(theme.FONT, s(20), "bold")).pack(side="left", padx=18)

        # mode specific row
        row = tk.Frame(right, bg=theme.BG)
        row.pack(fill="x", pady=(18, 0))
        if self.mode == 1:
            self.level_btns = {}
            for lv in LEVELS:
                b = Btn(row, lv.capitalize(), lambda lv=lv: self.set_level(lv), size=12)
                b.pack(side="left", padx=(0, 8))
                self.level_btns[lv] = b
            self.update_level_buttons()
            Btn(row, "New puzzle", self.new_puzzle, bg=theme.GREEN, size=12).pack(side="left", padx=(8, 0))
        else:
            Btn(row, "Check input", self.check_input, bg=theme.GREEN, size=12).pack(side="left", padx=(0, 8))
            Btn(row, "Clear board", self.clear_board, bg=theme.PANEL_HOV, fg=theme.TEXT,
                size=12).pack(side="left")

        # solve buttons
        row = tk.Frame(right, bg=theme.BG)
        row.pack(fill="x", pady=(14, 0))
        Btn(row, "Solve with AC-3", self.start_ac3, size=13).pack(side="left", padx=(0, 8))
        Btn(row, "Solve with Backtracking", self.solve_bt, bg=theme.ACCENT_2, size=13).pack(side="left")

        # playback controls
        row = tk.Frame(right, bg=theme.BG)
        row.pack(fill="x", pady=(14, 0))
        self.pause_btn = Btn(row, "Pause", self.toggle_pause, bg=theme.PANEL_HOV, fg=theme.TEXT, size=12)
        self.pause_btn.pack(side="left", padx=(0, 8))
        Btn(row, "Step", self.step_button, bg=theme.PANEL_HOV, fg=theme.TEXT, size=12).pack(side="left", padx=(0, 8))
        Btn(row, "Skip to end", self.skip_to_end, bg=theme.PANEL_HOV, fg=theme.TEXT,
            size=12).pack(side="left", padx=(0, 8))
        Btn(row, "Reset", self.reset_board, bg=theme.PANEL_HOV, fg=theme.TEXT, size=12).pack(side="left")

        # speed + candidates toggle
        row = tk.Frame(right, bg=theme.BG)
        row.pack(fill="x", pady=(14, 0))
        tk.Label(row, text="Speed", bg=theme.BG, fg=theme.MUTED,
                 font=(theme.FONT, s(13))).pack(side="left")
        self.speed = tk.Scale(row, from_=1, to=10, orient="horizontal", showvalue=False,
                              bg=theme.BG, troughcolor=theme.PANEL_HOV, highlightthickness=0,
                              length=s(200))
        self.speed.set(6)
        self.speed.pack(side="left", padx=10)
        self.cand_btn = Btn(row, "Candidates: ON", self.toggle_candidates, bg=theme.PANEL_HOV,
                            fg=theme.TEXT, size=12)
        self.cand_btn.pack(side="right")

        # status line
        self.status = tk.Label(right, text="", bg=theme.BG, fg=theme.MUTED, anchor="w",
                               justify="left", wraplength=s(540), font=(theme.FONT, s(14)))
        self.status.pack(fill="x", pady=(16, 8))

        # log (the arc consistency trace)
        tk.Label(right, text="Log", bg=theme.BG, fg=theme.TEXT, anchor="w",
                 font=(theme.FONT, s(14), "bold")).pack(fill="x")
        box = tk.Frame(right, bg=theme.PANEL)
        box.pack(fill="both", expand=True, pady=(6, 0))
        self.log = tk.Text(box, bg=theme.PANEL, fg=theme.MUTED, bd=0, highlightthickness=0,
                           font=("Consolas", s(11)), wrap="none", state="disabled")
        scroll = tk.Scrollbar(box, command=self.log.yview)
        self.log.config(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True, padx=8, pady=6)
        self.log.tag_config("guess", foreground=theme.ACCENT_2)
        self.log.tag_config("back", foreground=theme.DANGER)
        self.log.tag_config("ac", foreground=theme.MUTED)

    def draw_grid_lines(self):
        """Thick lines between the 3x3 boxes (drawn once, kept on top of the cells)."""
        p, c, n = self.pad, self.cell, self.size
        for k in range(4):
            pos = p + k * 3 * c
            self.canvas.create_line(p, pos, p + n, pos, width=3, fill=theme.GRID_LINE, tags="lines")
            self.canvas.create_line(pos, p, pos, p + n, width=3, fill=theme.GRID_LINE, tags="lines")

    # =====================================================================
    # drawing the board
    # =====================================================================

    def cell_content(self, r, c):
        """What to show in a cell: (value, candidates). value 0 = no value."""
        if self.bt_board is not None:               # backtracking replay
            return self.bt_board.get(r, c), None
        if self.domains is not None:
            d = self.domains[(r, c)]
            if len(d) == 1:
                return next(iter(d)), None
            return 0, sorted(d)
        if self.solved_board is not None:
            return self.solved_board.get(r, c), None
        return self.ctrl.board.get(r, c), None

    def is_given(self, r, c):
        if self.givens is None:
            return (r, c) in self.ctrl.board.fixed
        return (r, c) in self.givens

    def draw_cell(self, r, c):
        cv, size = self.canvas, self.cell
        tag = f"cell{r}{c}"
        cv.delete(tag)
        x0 = self.pad + c * size
        y0 = self.pad + r * size

        # background color: highlight > conflict > selected > box shade
        if (r, c) == self.hl_i:
            bg = theme.CONFLICT if self.hl_bad else theme.HL_I
        elif (r, c) == self.hl_j:
            bg = theme.HL_J
        elif (r, c) in self.conflicts:
            bg = theme.CONFLICT
        elif (r, c) == self.sel:
            bg = theme.SEL
        else:
            bg = theme.CELL_A if (r // 3 + c // 3) % 2 == 0 else theme.CELL_B
        cv.create_rectangle(x0, y0, x0 + size, y0 + size, fill=bg, outline="#2c3446", tags=tag)

        value, cands = self.cell_content(r, c)
        if value != 0:
            given = self.is_given(r, c)
            if given:
                color = theme.TEXT
            elif (self.domains is not None or self.solved_board is not None
                  or self.bt_board is not None):
                color = theme.GREEN          # found by the agent
            else:
                color = theme.ACCENT         # typed by the user
            font = (theme.FONT, int(size * 0.5), "bold" if given else "normal")
            cv.create_text(x0 + size / 2, y0 + size / 2, text=str(value), fill=color,
                           font=font, tags=tag)
        elif cands and self.show_cand:
            # small 3x3 layout: digit v goes to row (v-1)//3, column (v-1)%3
            third = size / 3
            font = (theme.FONT, max(7, int(size * 0.2)))
            for v in cands:
                cx = x0 + ((v - 1) % 3 + 0.5) * third
                cy = y0 + ((v - 1) // 3 + 0.5) * third
                cv.create_text(cx, cy, text=str(v), fill=theme.MUTED, font=font, tags=tag)
        cv.tag_raise("lines")

    def redraw_all(self):
        for r in range(9):
            for c in range(9):
                self.draw_cell(r, c)

    def set_highlight(self, xi, xj):
        old = [self.hl_i, self.hl_j]
        self.hl_i, self.hl_j = xi, xj
        for cell in old + [xi, xj]:
            if cell is not None:
                self.draw_cell(*cell)

    # =====================================================================
    # small helpers
    # =====================================================================

    def set_status(self, text, color=theme.MUTED):
        self.status.config(text=text, fg=color)

    def log_clear(self):
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")

    def log_add(self, lines):
        """lines = list of (text, tag). Added in one go (fast for 'skip to end')."""
        self.log.config(state="normal")
        for text, tag in lines:
            self.log.insert("end", text + "\n", tag)
        self.log.config(state="disabled")
        self.log.see("end")

    def step_line(self, index, step):
        tag = {"guess": "guess", "backtrack": "back", "try": "guess",
               "undo": "back"}.get(step["phase"], "ac")
        return (f"{index + 1:4d}. {self.ctrl.step_text(step)}", tag)

    def times_text(self):
        parts = [f"{name}: {t * 1000:.1f} ms" for name, t in self.times.items()]
        return "   |   ".join(parts)

    # ---------- background work (threading) ----------
    # Heavy work (generating, validating, solving) runs in a worker thread.
    # tkinter is NOT thread safe, so the thread only computes and puts the result
    # in a queue; the GUI thread polls the queue with after() and updates the screen.

    def run_job(self, work, done, message):
        """Run work() in a thread, then call done(result) in the GUI thread."""
        self.busy = True
        self.job += 1
        job = self.job
        self.set_status(message)
        results = queue.Queue()

        def target():
            try:
                results.put(("ok", work()))
            except Exception as error:          # show errors instead of dying silently
                results.put(("error", error))

        threading.Thread(target=target, daemon=True).start()
        self.poll(job, results, done)

    def poll(self, job, results, done):
        self.poll_id = None
        if job != self.job:
            return                              # cancelled (Back / Reset / new job)
        try:
            kind, value = results.get_nowait()
        except queue.Empty:
            self.poll_id = self.after(30, lambda: self.poll(job, results, done))
            return
        self.busy = False
        if kind == "error":
            self.set_status(f"Error: {value}", theme.DANGER)
        else:
            done(value)

    def cancel_work(self):
        """Forget the running job: its result will be ignored when it arrives."""
        self.job += 1
        self.busy = False
        if self.poll_id is not None:
            self.after_cancel(self.poll_id)
            self.poll_id = None

    def reset_view(self):
        """Forget everything about the last solve (the board itself is kept)."""
        self.cancel_work()
        self.cancel_animation()
        self.domains = None
        self.solved_board = None
        self.bt_board = None
        self.kind = None
        self.trace = []
        self.final = None
        self.hl_i = self.hl_j = None
        self.hl_bad = False
        self.log_clear()

    def cancel_animation(self):
        self.playing = False
        if self.after_id is not None:
            self.after_cancel(self.after_id)
            self.after_id = None

    def destroy(self):
        self.cancel_work()               # no timer may run after the screen is gone
        self.cancel_animation()
        super().destroy()

    def go_back(self):
        self.cancel_work()
        self.cancel_animation()
        self.on_back()

    # =====================================================================
    # buttons: puzzle management
    # =====================================================================

    def set_level(self, level):
        self.level = level
        self.update_level_buttons()

    def update_level_buttons(self):
        for lv, b in self.level_btns.items():
            if lv == self.level:
                b.set_style(theme.ACCENT)
            else:
                b.set_style(theme.PANEL_HOV, theme.TEXT)

    def new_puzzle(self):
        """Mode 1: generate a solvable puzzle with backtracking (in a thread)."""
        if self.busy:
            return
        self.reset_view()
        self.times = {}

        def done(board):
            self.ctrl.board = board
            self.givens = set(board.fixed)
            self.conflicts = set()
            self.set_status(f"New {self.level} puzzle with {len(self.givens)} given numbers.")
            self.redraw_all()

        level = self.level
        self.run_job(lambda: self.ctrl.generate(level), done, "Generating a puzzle...")

    def clear_board(self):
        """Mode 2: empty board, the user types the numbers."""
        self.reset_view()
        self.ctrl.load_grid([[0] * 9 for _ in range(9)])
        self.givens = None
        self.locked = False
        self.conflicts = set()
        self.sel = (4, 4)
        self.times = {}
        self.set_status("Click a cell and type 1-9 (Backspace clears). "
                        "Cells that break a rule turn red.")
        self.redraw_all()

    def reset_board(self):
        """Go back to the unsolved board (the numbers are kept)."""
        self.reset_view()
        if self.mode == 2:
            self.givens = None
            self.locked = False
        self.times = {}
        self.set_status("Board reset.")
        self.redraw_all()

    def check_input(self):
        """Mode 2: validate the whole board with backtracking (in a thread)."""
        if self.busy:
            return
        board = self.ctrl.board.copy()          # the thread works on its own copy

        def done(result):
            ok, msg = result
            self.set_status(msg, theme.GREEN if ok else theme.DANGER)

        self.run_job(lambda: self.ctrl.validate(board), done, "Checking the board...")

    # =====================================================================
    # mode 2: typing numbers
    # =====================================================================

    @property
    def editing(self):
        return self.mode == 2 and not self.locked and not self.busy

    def on_click(self, event):
        self.canvas.focus_set()
        if not self.editing:
            return
        c = (event.x - self.pad) // self.cell
        r = (event.y - self.pad) // self.cell
        if 0 <= r < 9 and 0 <= c < 9:
            old = self.sel
            self.sel = (r, c)
            for cell in (old, self.sel):
                if cell is not None:
                    self.draw_cell(*cell)

    def on_key(self, event):
        if not self.editing:
            return
        if self.sel is None:
            self.sel = (0, 0)
        r, c = self.sel
        moves = {"Up": (-1, 0), "Down": (1, 0), "Left": (0, -1), "Right": (0, 1)}
        if event.keysym in moves:
            dr, dc = moves[event.keysym]
            old = self.sel
            self.sel = ((r + dr) % 9, (c + dc) % 9)
            self.draw_cell(*old)
            self.draw_cell(*self.sel)
        elif event.char and event.char.isdigit() and event.char != "0":
            self.put_number(r, c, int(event.char))
        elif event.keysym in ("BackSpace", "Delete") or event.char == "0":
            self.put_number(r, c, 0)

    def put_number(self, r, c, v):
        """Write the number, then repaint the cells that break the rules."""
        self.conflicts = self.ctrl.set_cell(r, c, v)
        self.redraw_all()
        if self.conflicts:
            self.set_status(f"{len(self.conflicts)} cells break the rules (shown in red).",
                            theme.DANGER)
        else:
            self.set_status("No conflicts.", theme.MUTED)

    # =====================================================================
    # solving
    # =====================================================================

    def freeze_givens(self):
        """The numbers on the board when the solve starts are the given ones."""
        if self.mode == 2:
            self.givens = {(r, c) for r in range(9) for c in range(9)
                           if self.ctrl.board.get(r, c) != 0}
            self.locked = True
            self.sel = None

    def solve_bt(self):
        """Backtracking: validate + solve in a thread, then replay the try/undo steps."""
        if self.busy:
            return
        self.reset_view()
        board = self.ctrl.board.copy()

        def work():
            ok, msg = self.ctrl.validate(board)
            if not ok:
                return ok, msg, None, [], 0
            solved, t = self.ctrl.solve_backtracking(board)        # timed run (no trace)
            _, trace = self.ctrl.solve_backtracking_traced(board)  # same search, recorded
            return ok, msg, solved, trace, t

        def done(res):
            ok, msg, solved, trace, t = res
            if not ok:
                self.set_status(msg, theme.DANGER)
                return
            self.freeze_givens()
            self.times["Backtracking"] = t
            self.final = solved
            self.trace = trace
            self.kind = "bt"
            self.bt_board = self.ctrl.board.copy()          # the replay fills this board
            self.stack = []
            self.i = 0
            self.redraw_all()
            self.playing = True
            self.pause_btn.set_text("Pause")
            self.set_status(f"Replaying {len(trace)} backtracking steps...")
            self.tick()

        self.run_job(work, done, "Solving with Backtracking...")

    def start_ac3(self):
        """AC-3: validate + solve in a thread (to get the trace), then replay it."""
        if self.busy:
            return
        self.reset_view()
        board = self.ctrl.board.copy()

        def work():
            ok, msg = self.ctrl.validate(board)
            if not ok:
                return ok, msg, None, [], 0
            result, trace, t = self.ctrl.solve_ac3(board)
            return ok, msg, result, trace, t

        def done(res):
            ok, msg, result, trace, t = res
            if not ok:
                self.set_status(msg, theme.DANGER)
                return
            self.freeze_givens()
            self.times["AC-3"] = t
            self.final = result
            self.trace = trace
            self.kind = "ac3"
            self.domains = self.ctrl.initial_domains()      # start of the replay
            self.stack = []
            self.i = 0
            self.redraw_all()
            self.playing = True
            self.pause_btn.set_text("Pause")
            self.set_status(f"Replaying {len(trace)} arc consistency steps...")
            self.tick()

        self.run_job(work, done, "Solving with AC-3...")

    def tick(self):
        """One animation tick; schedules the next one."""
        self.after_id = None
        if not self.playing:
            return
        if not self.step_once():
            return                                       # finished
        self.after_id = self.after(SPEEDS[self.speed.get() - 1], self.tick)

    def step_once(self):
        """Show the next trace step. Returns False when the trace is finished."""
        if self.i >= len(self.trace):
            self.finish()
            return False
        step = self.trace[self.i]
        if self.kind == "bt":
            r, c = step["cell"]
            undo = step["phase"] == "undo"
            self.bt_board.write(r, c, 0 if undo else step["value"])
            self.hl_bad = undo
            self.set_highlight((r, c), None)
        else:
            xi = self.ctrl.apply_step(self.domains, step, self.stack)
            xj = step["xj"] if step["phase"] not in ("guess", "backtrack") else None
            self.set_highlight(xi, xj)
            if step["phase"] == "backtrack":
                self.redraw_all()                        # many domains were restored
        self.log_add([self.step_line(self.i, step)])
        self.i += 1
        self.set_status(f"Step {self.i} / {len(self.trace)}")
        if self.i >= len(self.trace):
            self.finish()
            return False
        return True

    def finish(self):
        """The replay is over: show the final board."""
        self.cancel_animation()
        self.domains = None
        self.bt_board = None
        self.solved_board = self.final
        self.hl_i = self.hl_j = None
        self.hl_bad = False
        self.redraw_all()
        if self.kind == "bt":
            undos = sum(1 for s in self.trace if s["phase"] == "undo")
            name = f"Backtracking ({len(self.trace) - undos} tries, {undos} backtracks)"
        else:
            name = f"AC-3 ({len(self.trace)} steps)"
        self.set_status(f"Solved with {name}.   " + self.times_text(), theme.GREEN)

    # ---- playback buttons ----

    @property
    def animating(self):
        return ((self.domains is not None or self.bt_board is not None)
                and self.i < len(self.trace))

    def toggle_pause(self):
        if not self.animating:
            return
        if self.playing:
            self.cancel_animation()
            self.pause_btn.set_text("Resume")
        else:
            self.playing = True
            self.pause_btn.set_text("Pause")
            self.tick()

    def step_button(self):
        if self.animating and not self.playing:
            self.step_once()

    def skip_to_end(self):
        if not self.animating:
            return
        self.cancel_animation()
        lines = []
        while self.i < len(self.trace):
            step = self.trace[self.i]
            if self.kind == "bt":
                r, c = step["cell"]
                self.bt_board.write(r, c, 0 if step["phase"] == "undo" else step["value"])
            else:
                self.ctrl.apply_step(self.domains, step, self.stack)
            lines.append(self.step_line(self.i, step))
            self.i += 1
        self.log_add(lines)
        self.finish()

    def toggle_candidates(self):
        self.show_cand = not self.show_cand
        self.cand_btn.set_text("Candidates: ON" if self.show_cand else "Candidates: OFF")
        self.redraw_all()
