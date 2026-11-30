# Start screen: title + choose the game mode.
import tkinter as tk
from view import theme


class ModeCard(tk.Frame):
    """A big clickable card (title + description) with a hover effect."""

    def __init__(self, parent, title, description, color, command):
        super().__init__(parent, bg=theme.PANEL, cursor="hand2",
                         highlightthickness=2, highlightbackground=theme.PANEL)
        root = parent.winfo_toplevel()
        self.command = command
        self.color = color

        self.number = tk.Label(self, text=title[0], bg=theme.PANEL, fg=color,
                               font=(theme.FONT, theme.scaled(root, 64), "bold"))
        self.title = tk.Label(self, text=title[1], bg=theme.PANEL, fg=theme.TEXT,
                              font=(theme.FONT, theme.scaled(root, 26), "bold"))
        self.desc = tk.Label(self, text=description, bg=theme.PANEL, fg=theme.MUTED,
                             font=(theme.FONT, theme.scaled(root, 16)),
                             wraplength=theme.scaled(root, 380), justify="center")
        self.number.pack(pady=(40, 0), padx=50)
        self.title.pack(pady=(5, 10), padx=50)
        self.desc.pack(pady=(0, 40), padx=50)

        # the frame AND its labels must react to the mouse
        for w in (self, self.number, self.title, self.desc):
            w.bind("<Enter>", self.on_enter)
            w.bind("<Leave>", self.on_leave)
            w.bind("<Button-1>", lambda e: self.command())

    def paint(self, bg, border):
        self.config(bg=bg, highlightbackground=border)
        for w in (self.number, self.title, self.desc):
            w.config(bg=bg)

    def on_enter(self, _event):
        self.paint(theme.PANEL_HOV, self.color)

    def on_leave(self, _event):
        self.paint(theme.PANEL, theme.PANEL)


class StartScreen(tk.Frame):
    def __init__(self, parent, on_mode_selected, on_exit):
        """on_mode_selected(mode) is called with 1 or 2; on_exit() closes the game."""
        super().__init__(parent, bg=theme.BG)
        root = parent.winfo_toplevel()

        # everything is centered inside this frame
        center = tk.Frame(self, bg=theme.BG)
        center.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(center, text="SUDOKU", bg=theme.BG, fg=theme.TEXT,
                 font=(theme.FONT, theme.scaled(root, 88), "bold")).pack()
        tk.Label(center, text="Solved as a Constraint Satisfaction Problem",
                 bg=theme.BG, fg=theme.ACCENT,
                 font=(theme.FONT, theme.scaled(root, 22))).pack(pady=(0, 6))
        tk.Label(center, text="Backtracking  •  AC-3 Arc Consistency",
                 bg=theme.BG, fg=theme.MUTED,
                 font=(theme.FONT, theme.scaled(root, 14))).pack(pady=(0, 50))

        tk.Label(center, text="Choose a mode", bg=theme.BG, fg=theme.TEXT,
                 font=(theme.FONT, theme.scaled(root, 18))).pack(pady=(0, 20))

        cards = tk.Frame(center, bg=theme.BG)
        cards.pack()
        ModeCard(cards, ("1", "Watch the AI"),
                 "A random puzzle is generated and the agent solves it "
                 "step by step, showing arc consistency.",
                 theme.ACCENT, lambda: on_mode_selected(1)).pack(side="left", padx=25)
        ModeCard(cards, ("2", "Enter your board"),
                 "Type your own puzzle (each number is checked as you type), "
                 "then let the agent solve it.",
                 theme.ACCENT_2, lambda: on_mode_selected(2)).pack(side="left", padx=25)

        exit_btn = tk.Label(center, text="Exit", bg=theme.BG, fg=theme.MUTED,
                            cursor="hand2", font=(theme.FONT, theme.scaled(root, 16)))
        exit_btn.pack(pady=(50, 0))
        exit_btn.bind("<Button-1>", lambda e: on_exit())
        exit_btn.bind("<Enter>", lambda e: exit_btn.config(fg=theme.DANGER))
        exit_btn.bind("<Leave>", lambda e: exit_btn.config(fg=theme.MUTED))

        tk.Label(self, text="Esc / F11: toggle full screen", bg=theme.BG, fg=theme.MUTED,
                 font=(theme.FONT, theme.scaled(root, 11))).place(relx=0.5, rely=0.97,
                                                                  anchor="s")
