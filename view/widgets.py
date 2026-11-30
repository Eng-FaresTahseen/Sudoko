# Small reusable widgets.
import tkinter as tk
from view import theme


def lighten(color, amount=28):
    """Make a '#rrggbb' color a bit lighter (used for the hover effect)."""
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (min(255, r + amount), min(255, g + amount), min(255, b + amount))


class Btn(tk.Label):
    """A flat button made from a Label (looks the same on Windows/Linux/macOS)."""

    def __init__(self, parent, text, command, bg=theme.ACCENT, fg="#0b0f16", size=14):
        root = parent.winfo_toplevel()
        super().__init__(parent, text=text, bg=bg, fg=fg, cursor="hand2",
                         font=(theme.FONT, theme.scaled(root, size), "bold"),
                         padx=14, pady=8)
        self.command = command
        self.base_bg = bg
        self.enabled = True
        self.bind("<Enter>", lambda e: self.enabled and self.config(bg=lighten(self.base_bg)))
        self.bind("<Leave>", lambda e: self.config(bg=self.base_bg))
        self.bind("<Button-1>", self.on_click)

    def on_click(self, _event):
        if self.enabled:
            self.command()

    def set_style(self, bg, fg="#0b0f16"):
        """Change the colors (used to show which difficulty is selected)."""
        self.base_bg = bg
        self.config(bg=bg, fg=fg)

    def set_text(self, text):
        self.config(text=text)
