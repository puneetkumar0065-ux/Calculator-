"""
Project 2: Building a Basic Calculator (Advanced Edition)
NextHikes IT Solutions

A GUI calculator built with Python's Tkinter library. Started as a simple
four-function calculator and extended with the "log and advanced features"
professional apps usually have:

Advanced features
------------------
- Calculation history panel (right-hand side): every "=" result is added
  to a scrollable, timestamped list. Double-click an entry to reload it.
- Application logging: every button press, calculation, memory operation
  and error is written to calculator.log next to this file, using
  Python's standard `logging` module with automatic log rotation.
- Memory functions: MC (clear), MR (recall), M+ (add), M- (subtract),
  with an "M" indicator that lights up whenever memory is non-zero.
- Scientific operators: 1/x (reciprocal), x^2 (square), sqrt (square
  root), % (percentage), +/- (sign toggle).
- Separate Clear Entry (CE) and Clear All (C), plus a dedicated
  backspace (Back) button, in addition to the keyboard shortcuts.

Core features (from the original brief)
----------------------------------------
- An equation display area (screen) to show the expression and result.
- Clickable buttons for digits and the four basic operators.
- Addition, subtraction, multiplication, division.
- "=" to evaluate, "C" to clear.

Author: (your name here)
"""

import logging
import math
import os
import re
import tkinter as tk
from datetime import datetime
from logging.handlers import RotatingFileHandler

# =============================================================================
# Logging setup
# -----------------------------------------------------------------------------
# A real application logs what it does — both for debugging and as an audit
# trail. calculator.log lives next to this script and rotates automatically
# so it never grows without bound (3 backups of ~200 KB each).
# =============================================================================
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calculator.log")


def _setup_logger():
    logger = logging.getLogger("calculator")
    logger.setLevel(logging.DEBUG)

    if not logger.handlers:  # avoid duplicate handlers if the module reloads
        formatter = logging.Formatter(
            fmt="%(asctime)s [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler = RotatingFileHandler(
            LOG_FILE, maxBytes=200_000, backupCount=3, encoding="utf-8"
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


logger = _setup_logger()

# =============================================================================
# Look & feel constants
# =============================================================================
WINDOW_TITLE = "Python Calculator - Advanced"
WINDOW_BG = "#f0f0f0"

SCREEN_FONT = ("Segoe UI", 22)
SCREEN_BG = "white"
SCREEN_FG = "black"

BUTTON_FONT = ("Segoe UI", 13)
BUTTON_ACTIVE_BG = "#d4d4d4"

# Colour-coded button groups make the extra functions easy to scan at a
# glance instead of all 28 buttons looking the same.
COLORS = {
    "digit": ("#e6e6e6", "#1a1a1a"),
    "operator": ("#f2a365", "#1a1a1a"),
    "equals": ("#4caf50", "white"),
    "clear": ("#e57373", "white"),
    "science": ("#4fc3f7", "#1a1a1a"),
    "memory": ("#9575cd", "white"),
}

HISTORY_BG = "#1e2761"
HISTORY_FG = "#e4e9f7"

# Characters that are safe to hand to eval(). This keeps evaluation
# restricted to arithmetic only.
ALLOWED_CHARACTERS = set("0123456789.+-*/() ")

# (label, row, col, kind) - kind selects both the button's colour and
# which handler it's routed to.
BUTTON_LAYOUT = [
    ("MC", 0, 0, "memory"), ("MR", 0, 1, "memory"), ("M+", 0, 2, "memory"), ("M-", 0, 3, "memory"),
    ("%", 1, 0, "science"), ("CE", 1, 1, "clear"), ("C", 1, 2, "clear"), ("Back", 1, 3, "clear"),
    ("1/x", 2, 0, "science"), ("x²", 2, 1, "science"), ("√", 2, 2, "science"), ("/", 2, 3, "operator"),
    ("7", 3, 0, "digit"), ("8", 3, 1, "digit"), ("9", 3, 2, "digit"), ("*", 3, 3, "operator"),
    ("4", 4, 0, "digit"), ("5", 4, 1, "digit"), ("6", 4, 2, "digit"), ("-", 4, 3, "operator"),
    ("1", 5, 0, "digit"), ("2", 5, 1, "digit"), ("3", 5, 2, "digit"), ("+", 5, 3, "operator"),
    ("±", 6, 0, "digit"), ("0", 6, 1, "digit"), (".", 6, 2, "digit"), ("=", 6, 3, "equals"),
]

NUM_ROWS = 7
NUM_COLS = 4


def format_number(value):
    """Formats a float for display: whole numbers show without '.0'."""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return f"{value:.10g}"


class Calculator(tk.Tk):
    """A calculator with core four-function math plus memory, scientific
    operators, a calculation history panel, and file-based logging."""

    def __init__(self):
        super().__init__()

        self.title(WINDOW_TITLE)
        self.configure(bg=WINDOW_BG)
        self.resizable(False, False)

        # Holds the expression currently shown on the screen, e.g. "12+7".
        self.expression = ""
        self.memory = 0.0
        self.history = []  # list of formatted "HH:MM:SS  expr = result" strings
        # True right after "=" succeeds. The next digit typed then starts a
        # fresh number instead of appending onto the previous result (e.g.
        # "7+3=" -> "10", then "6" should become "6", not "106"). Pressing
        # an operator right after "=" still continues from the result, so
        # "7+3=" then "+2=" correctly gives 12.
        self.just_calculated = False

        self._build_screen()
        self._build_buttons()
        self._build_history_panel()

        # Keyboard support mirrors the button grid.
        self.bind("<Key>", self._on_key_press)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        logger.info("Calculator application started (log file: %s)", LOG_FILE)

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _build_screen(self):
        """Creates the entry widget that displays the equation/result,
        plus the small memory indicator shown to its left."""
        calc_frame = tk.Frame(self, bg=WINDOW_BG)
        calc_frame.grid(row=0, column=0, sticky="nsew")
        self.calc_frame = calc_frame

        self.memory_indicator = tk.Label(
            calc_frame, text="", font=("Segoe UI", 10, "bold"),
            bg=WINDOW_BG, fg="#9575cd", width=2,
        )
        self.memory_indicator.grid(row=0, column=0, padx=(8, 0), pady=(10, 8), sticky="w")

        self.display_var = tk.StringVar(value="")
        self.screen = tk.Entry(
            calc_frame,
            textvariable=self.display_var,
            font=SCREEN_FONT,
            bg=SCREEN_BG,
            fg=SCREEN_FG,
            justify="right",
            bd=2,
            relief="sunken",
            insertwidth=1,
        )
        self.screen.grid(
            row=0, column=1, columnspan=NUM_COLS - 1,
            padx=(0, 8), pady=(10, 8), ipady=10, sticky="nsew",
        )
        self.screen.focus_set()

    def _build_buttons(self):
        """Creates the colour-coded grid of buttons."""
        for label, row, col, kind in BUTTON_LAYOUT:
            bg, fg = COLORS[kind]
            button = tk.Button(
                self.calc_frame,
                text=label,
                font=BUTTON_FONT,
                bg=bg,
                fg=fg,
                activebackground=BUTTON_ACTIVE_BG,
                bd=1,
                relief="raised",
                width=5,
                height=2,
                command=lambda ch=label: self._on_button_click(ch),
            )
            button.grid(row=row + 1, column=col, padx=1, pady=1, sticky="nsew")

        for col in range(NUM_COLS):
            self.calc_frame.grid_columnconfigure(col, weight=1)
        for row in range(NUM_ROWS + 1):
            self.calc_frame.grid_rowconfigure(row, weight=1)

    def _build_history_panel(self):
        """Creates the scrollable calculation-history panel."""
        panel = tk.Frame(self, bg=HISTORY_BG, width=270)
        panel.grid(row=0, column=1, sticky="nsew")
        panel.grid_propagate(False)

        tk.Label(
            panel, text="History", font=("Segoe UI", 13, "bold"),
            bg=HISTORY_BG, fg="white", anchor="w",
        ).pack(fill="x", padx=10, pady=(10, 4))

        list_frame = tk.Frame(panel, bg=HISTORY_BG)
        list_frame.pack(fill="both", expand=True, padx=10)

        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")

        self.history_listbox = tk.Listbox(
            list_frame,
            font=("Consolas", 10),
            bg="#141b49",
            fg=HISTORY_FG,
            selectbackground="#4fc3f7",
            bd=0,
            highlightthickness=0,
            yscrollcommand=scrollbar.set,
        )
        self.history_listbox.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.history_listbox.yview)
        self.history_listbox.bind("<Double-Button-1>", self._on_history_double_click)

        tk.Button(
            panel, text="Clear History", font=("Segoe UI", 10),
            command=self.clear_history,
        ).pack(fill="x", padx=10, pady=10)

        self.calc_frame.update_idletasks()
        panel.config(height=self.calc_frame.winfo_reqheight())

    # ------------------------------------------------------------------
    # Event routing
    # ------------------------------------------------------------------
    def _on_button_click(self, label):
        """Dispatches a button press to the right handler, and logs it."""
        logger.debug("Button pressed: %s", label)

        actions = {
            "C": self.clear,
            "CE": self.clear_entry,
            "Back": self.backspace,
            "=": self.calculate,
            "%": lambda: self._apply_unary(lambda v: v / 100, "%"),
            "1/x": lambda: self._apply_unary(self._reciprocal, "1/x"),
            "x²": lambda: self._apply_unary(lambda v: v ** 2, "x²"),
            "√": lambda: self._apply_unary(self._sqrt, "√"),
            "±": lambda: self._apply_unary(lambda v: -v, "±"),
            "MC": self.memory_clear,
            "MR": self.memory_recall,
            "M+": self.memory_add,
            "M-": self.memory_subtract,
        }

        action = actions.get(label)
        if action:
            action()
        else:
            self.append_character(label)

    def _on_key_press(self, event):
        """Allows the physical keyboard to be used like the button grid."""
        char = event.char

        if event.keysym == "Return":
            self.calculate()
        elif event.keysym == "BackSpace":
            self.backspace()
        elif event.keysym == "Delete":
            self.clear_entry()
        elif event.keysym == "Escape":
            self.clear()
        elif char in ALLOWED_CHARACTERS and char != "":
            self.append_character(char)

    def _on_history_double_click(self, _event):
        """Reloads a past calculation's expression back onto the screen."""
        selection = self.history_listbox.curselection()
        if not selection:
            return
        entry = self.history_listbox.get(selection[0])
        # Entry format: "HH:MM:SS  expr = result" -> pull out the expression.
        try:
            expr_part = entry.split("  ", 1)[1].split(" = ")[0]
        except IndexError:
            return
        self.expression = expr_part
        self.display_var.set(self.expression)
        logger.debug("Reloaded history entry into screen: %s", expr_part)

    def _on_close(self):
        logger.info("Calculator application closed")
        self.destroy()

    # ------------------------------------------------------------------
    # Core calculator actions
    # ------------------------------------------------------------------
    def append_character(self, char):
        """Adds a character (digit or operator) to the expression.

        If this is called right after a successful "=", a new digit/decimal
        point starts a fresh number, while an operator continues the sum
        from the previous result.
        """
        if self.just_calculated:
            self.just_calculated = False
            if char[:1].isdigit() or char[:1] == ".":
                self.expression = ""

        self.expression += char
        self.display_var.set(self.expression)

    def clear(self):
        """Clears the screen and resets the stored expression entirely."""
        self.expression = ""
        self.just_calculated = False
        self.display_var.set("")
        logger.debug("Cleared (C): expression reset")

    def clear_entry(self):
        """Clears only the number currently being typed (CE), leaving any
        earlier part of the expression (e.g. '12+') intact."""
        span = self._trailing_number_span()
        if span is None:
            self.clear()
            return
        start, _end = span
        self.expression = self.expression[:start]
        self.just_calculated = False
        self.display_var.set(self.expression)
        logger.debug("Cleared entry (CE): expression now '%s'", self.expression)

    def backspace(self):
        """Removes the last character."""
        self.just_calculated = False
        self.expression = self.expression[:-1]
        self.display_var.set(self.expression)

    def _safe_eval(self, expr):
        """Evaluates an arithmetic-only string. Returns (result, error)."""
        if not set(expr) <= ALLOWED_CHARACTERS:
            return None, "Error"
        try:
            result = eval(expr, {"__builtins__": {}}, {})  # noqa: S307
        except ZeroDivisionError:
            return None, "Error: Div by 0"
        except Exception:
            return None, "Error"
        return result, None

    def calculate(self):
        """Evaluates the current expression, shows the result, records it
        in the history panel, and logs the outcome."""
        if not self.expression:
            return

        result, err = self._safe_eval(self.expression)
        if err:
            logger.warning("Calculation error for '%s': %s", self.expression, err)
            self.display_var.set(err)
            self.expression = ""
            self.just_calculated = False
            return

        logger.info("Calculated: %s = %s", self.expression, result)
        self._add_history(self.expression, result)
        self.expression = format_number(result)
        self.display_var.set(self.expression)
        self.just_calculated = True

    # ------------------------------------------------------------------
    # History panel
    # ------------------------------------------------------------------
    def _add_history(self, expr, result):
        timestamp = datetime.now().strftime("%H:%M:%S")
        entry = f"{timestamp}  {expr} = {format_number(result)}"
        self.history.append(entry)
        self.history_listbox.insert("end", entry)
        self.history_listbox.see("end")

    def clear_history(self):
        """Clears the on-screen history panel (the calculator.log file on
        disk is left untouched, since it's meant to be an audit trail)."""
        self.history.clear()
        self.history_listbox.delete(0, "end")
        logger.info("History panel cleared by user")

    # ------------------------------------------------------------------
    # Memory functions
    # ------------------------------------------------------------------
    def _current_value(self):
        """Evaluates the current expression for use by memory operations."""
        if not self.expression:
            return None
        result, err = self._safe_eval(self.expression)
        if err:
            self.display_var.set(err)
            return None
        return result

    def _update_memory_indicator(self):
        self.memory_indicator.config(text="M" if self.memory else "")

    def memory_clear(self):
        self.memory = 0.0
        self._update_memory_indicator()
        logger.info("Memory cleared (MC)")

    def memory_recall(self):
        self.append_character(format_number(self.memory))
        logger.debug("Memory recalled (MR): %s", self.memory)

    def memory_add(self):
        value = self._current_value()
        if value is None:
            return
        self.memory += value
        self._update_memory_indicator()
        logger.info("Memory += %s -> %s (M+)", value, self.memory)

    def memory_subtract(self):
        value = self._current_value()
        if value is None:
            return
        self.memory -= value
        self._update_memory_indicator()
        logger.info("Memory -= %s -> %s (M-)", value, self.memory)

    # ------------------------------------------------------------------
    # Scientific / unary operators (%, 1/x, x^2, sqrt, +/-)
    # ------------------------------------------------------------------
    @staticmethod
    def _reciprocal(value):
        return 1 / value  # raises ZeroDivisionError for 0, handled by caller

    @staticmethod
    def _sqrt(value):
        if value < 0:
            raise ValueError("sqrt of a negative number")
        return math.sqrt(value)

    def _trailing_number_span(self):
        """Finds the (start, end) indices of the number at the end of the
        current expression, including a leading unary minus sign if one is
        present (e.g. the '-3' in '5*-3')."""
        match = re.search(r"\d+\.?\d*$", self.expression)
        if not match:
            return None
        start, end = match.start(), match.end()
        if start > 0 and self.expression[start - 1] == "-":
            if start == 1 or self.expression[start - 2] in "+-*/(":
                start -= 1
        return start, end

    def _apply_unary(self, func, label):
        """Applies a one-argument function (sqrt, square, ...) to the
        trailing number in the expression and replaces it in place."""
        span = self._trailing_number_span()
        if span is None:
            return
        start, end = span
        try:
            value = float(self.expression[start:end])
            result = func(value)
        except (ValueError, ZeroDivisionError) as exc:
            logger.warning("%s failed: %s", label, exc)
            self.display_var.set("Error")
            self.expression = ""
            self.just_calculated = False
            return

        self.expression = self.expression[:start] + format_number(result) + self.expression[end:]
        self.display_var.set(self.expression)
        self.just_calculated = True
        logger.debug("%s applied -> expression now '%s'", label, self.expression)


def main():
    app = Calculator()
    app.mainloop()


if __name__ == "__main__":
    main()
