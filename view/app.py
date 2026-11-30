# Main window: full screen, and switches between screens (frames).
import tkinter as tk
from view import theme
from view.start_screen import StartScreen
from view.game_screen import GameScreen
from controller.controller import SudokuController


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sudoku CSP")
        self.configure(bg=theme.BG)
        self.minsize(900, 600)

        # full screen at start; Esc or F11 toggles it (so the window can be closed/moved)
        self.fullscreen = True
        self.attributes("-fullscreen", True)
        self.bind("<Escape>", self.toggle_fullscreen)
        self.bind("<F11>", self.toggle_fullscreen)

        self.controller = SudokuController()   # one controller for the whole game
        self.current = None            # the screen (frame) being shown
        self.show_start()

    def toggle_fullscreen(self, _event=None):
        self.fullscreen = not self.fullscreen
        self.attributes("-fullscreen", self.fullscreen)

    # ---------- screen switching ----------

    def show(self, frame):
        """Remove the old screen and show the new one."""
        if self.current is not None:
            self.current.destroy()
        self.current = frame
        frame.pack(fill="both", expand=True)

    def show_start(self):
        self.show(StartScreen(self, on_mode_selected=self.show_game,
                              on_exit=self.destroy))

    def show_game(self, mode):
        self.show(GameScreen(self, mode, self.controller, on_back=self.show_start))
