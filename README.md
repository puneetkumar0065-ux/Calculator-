# Project 2: Building a Basic Calculator

**NextHikes IT Solutions — Python Programming Track**

A simple, four-function GUI calculator built with Python's built-in `tkinter`
library. This project takes a console-based calculator idea and gives it a
real Graphical User Interface (GUI), matching the brief's reference design.

![Calculator screenshot](calculator_screenshot.png)

## Features

- **Equation display (screen):** shows the expression as you type it and the
  final result after evaluation.
- **Clickable buttons:** digits `0`–`9` and operators `+ - * /`.
- **Core math operations:** addition, subtraction, multiplication, division.
- **`=` (equals):** evaluates the current expression.
- **`c` (clear):** clears the screen and resets the calculator.
- **Bonus:** the keyboard also works — type numbers/operators, press
  `Enter` for `=`, `Backspace` to delete the last character, and `Escape`
  to clear.
- **Safe evaluation:** input is restricted to digits, `. + - * / ( )` and
  spaces before it's evaluated, so the calculator can't be tricked into
  running arbitrary code.
- **Divide-by-zero handling:** shows `Error: Div by 0` instead of crashing.

## Project structure

```
Project2_BasicCalculator/
├── calculator.py          # The GUI application (run this file)
├── test_calculator.py     # Unit tests for the calculator logic
├── calculator_screenshot.png   # Screenshot of the running app
└── README.md              # This file
```

## Requirements

- Python 3.8+
- `tkinter` (included with most standard Python installations; on Debian/
  Ubuntu, if it's missing, install with `sudo apt-get install python3-tk`)

No third-party packages are required — everything used here is from the
Python standard library.

## How to run

```bash
python3 calculator.py
```

A window titled **"Python Calculator"** will open with an entry box at the
top and a 4×4 grid of buttons below it, exactly like the layout described
in the project brief:

```
 7  8  9  +
 4  5  6  -
 1  2  3  *
 c  0  =  /
```

## How to use

1. Click number buttons to build up an expression (e.g. `7`, then `+`, then
   `3`).
2. Click `=` to evaluate it — the result replaces the expression on screen.
3. Click `c` at any time to clear the screen and start over.
4. Continue chaining calculations by typing on top of the last result.

## How it works (code walkthrough)

- `Calculator` is a subclass of `tkinter.Tk`, so the calculator window
  *is* the app.
- `_build_screen()` creates a `tkinter.Entry` bound to a `StringVar`
  (`display_var`) that always mirrors the `expression` string.
- `_build_buttons()` lays out 16 `tkinter.Button` widgets on a `grid`,
  using the `BUTTON_LAYOUT` table at the top of the file so the grid
  positions are easy to read and modify.
- Every button's `command` calls `_on_button_click(char)`, which either:
  - clears the calculator (`c`),
  - evaluates the expression (`=`), or
  - appends the character to the expression (any digit/operator).
- `calculate()` validates that the expression contains only safe
  characters, then evaluates it with Python's `eval()` and displays the
  result (or a friendly error message).

## Running the tests

Unit tests cover the calculator's logic (not the visuals) using Python's
built-in `unittest` module:

```bash
python3 -m unittest test_calculator.py -v
```

All 10 tests should pass, covering addition, subtraction, multiplication,
division, clear, backspace, divide-by-zero, and rejection of unsafe input.

## Learning outcomes covered

1. Core Python (functions, classes, string handling, `eval`)
2. The `tkinter` GUI library (windows, widgets, grid layout, event
   binding)
3. Using an IDE (Visual Studio Code) for application development
4. Version control and publishing with GitHub
5. End-to-end application development using Python

## Publishing to GitHub

```bash
git init
git add calculator.py test_calculator.py README.md calculator_screenshot.png
git commit -m "Project 2: Basic Calculator (Tkinter GUI)"
git branch -M main
git remote add origin <your-repo-url>
git push -u origin main
```

## Possible extensions

- Add keyboard shortcuts help text on-screen.
- Support parentheses-aware, multi-step expression history.
- Add percentage (`%`) and square-root (`√`) buttons.
- Package as a standalone executable with `pyinstaller`.
