# _Chess OOP Engine_

This is part of my Coding Cafe course @ Plaksha. I am building a chess engine in Python with a clean OOP design, plus a pygame window to play it in. The long-term goal is a modular engine where you can change what pieces can do, add new pieces and try out different chess bot strategies. Refer to the [proposal](PROPOSAL.md) to know more about it.

## Features

- Full board setup with all six pieces and their movement rules
- Legal move checking: you can't make a move that leaves your own king in check (pins included)
- Check, checkmate and stalemate detection
- Draws by insufficient material, the 50-move rule and threefold repetition
- Castling on both sides, with all its conditions (king and rook unmoved, empty squares between them, king not in check or passing through an attacked square)
- En passant
- Pawn double move on its first move, and promotion to a queen, rook, bishop or knight (you choose)
- Undo and resign (undo after resigning takes back the resignation)
- Clear error messages for illegal moves (e.g. "That move would leave your king in check.")
- Two-player mode and a computer opponent that plays random legal moves
- A pygame GUI with piece images: click a piece to see its legal moves, click a square to move there
- Finished games are saved automatically to `saved_games/` as JSON files
- Game review: Stockfish scores every move, and you get advice per phase, e.g. "Your opening is strong, however you struggle in the middlegame."
- Playing-style profile: what share of your moves were attacking, defensive or positional (e.g. "60% attacking, 25% defensive, 15% positional"), shown as bars, plus how accurate each kind of move was

## Getting started (from a fresh clone)

You need **Python 3.10 or newer** and **git**. Then:

```
git clone https://github.com/arshitdev/explorer-track.git
cd explorer-track
python -m venv .venv                 # optional, keeps pygame inside this project
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt      # installs pygame
python main.py                       # opens the game window
```

On some systems the command is `python3` instead of `python`. Everything except the game review works straight away; the review also needs Stockfish (see [Game review](#game-review-needs-stockfish) below).

## How to play (GUI)

1. Start the game from the `explorer-track` folder: `python main.py` (or `python -m chess.main`).
2. Click one of your pieces (dots show where it can go, rings show captures), then click the square to move to. When a pawn reaches the last row, pick the piece it becomes (queen, knight, rook or bishop) from the four shown on the board; click anywhere else to cancel.
3. Use the buttons on the right to start a 2-player game or a game against the computer, undo a move, or resign.
4. Press **Review game** at any point to get feedback on the moves so far (click the board to close it).

## Game review (needs Stockfish)

The review uses the free [Stockfish](https://stockfishchess.org/) engine, which runs on your own computer (no internet needed). Install it once:

```
yay -S stockfish              # Arch Linux (from the AUR)
sudo apt install stockfish    # Ubuntu / Debian
brew install stockfish        # macOS (Homebrew)
```

On Windows, download it from the [Stockfish website](https://stockfishchess.org/download/) and put the folder containing `stockfish.exe` on your `PATH` (rename the file to `stockfish.exe` if it has a longer name). The game finds Stockfish by looking for a program called `stockfish`.

For every move, Stockfish scores the position before and after it. The drop in score is the move's "loss" (100 = one pawn). Losses of 0.5, 1 and 3 pawns count as an inaccuracy, a mistake and a blunder. The moves are split into opening (first 10 moves), endgame (queens traded or few pieces left) and middlegame, and the average loss in each phase becomes the advice.

You can also review a saved game from the terminal:

```
python -m chess.analysis saved_games/game_2026-11-27_12-30-00.json
```

## Using the engine as a library

The engine itself (`board.py`, `pieces.py`, `game.py`, `player.py`) has no dependencies, so you can use it without pygame:

```python
from chess.game import Game

g = Game()
g.make_move("e2", "e4")
g.make_move("e7", "e5")
print(g.board.display())        # text picture of the board
print(g.history)                # ['e2-e4', 'e7-e5']
print(g.game_over, g.result)    # False ''

try:
    g.make_move("e1", "e3")
except ValueError as error:
    print(error)                # A king cannot move from e1 to e3.
```

Other useful methods: `g.get_legal_moves(row, col)`, `g.all_legal_moves(color)`, `g.is_in_check()`, `g.undo()`, `g.resign()`. To promote to something other than a queen, pass the piece's letter: `g.make_move("e7", "e8", "N")` (it is recorded as `e7-e8=N`). Squares are written like `"e2"` in `make_move`, and as `(row, col)` pairs inside the engine (row 0 is rank 8, col 0 is file a).

## Running the tests

The tests check the rules (including the standard move counts called perft), saving and loading, and the game review logic. They don't need pygame or Stockfish. From the project folder:

```
python -m unittest discover tests
```

## Project structure

| File | What it does |
|---|---|
| `chess/pieces.py` | `Piece` parent class and the six piece classes (`Pawn`, `Rook`, `Knight`, `Bishop`, `Queen`, `King`). Each piece knows its colour and how it moves. |
| `chess/board.py` | `Board`: the 8x8 grid, starting setup, moving pieces (including castling, en passant and promotion), finding attacked squares and check, insufficient material. |
| `chess/game.py` | `Game`: turns, legal moves, castling rules, checkmate/stalemate/draws, move history, undo and resign. |
| `chess/storage.py` | `save_game` / `load_game`: games as JSON files in `saved_games/`. |
| `chess/stockfish.py` | `Stockfish`: starts the Stockfish program and asks it to score positions. |
| `chess/analysis.py` | `GameAnalyzer` scores every move, `Report` turns the scores into advice. |
| `chess/style.py` | Labels every move attacking / defensive / positional and builds the `StyleProfile` percentages. |
| `chess/player.py` | `Player` (a person) and `ComputerPlayer` (picks a random legal move; it always promotes to a queen). |
| `chess/gui.py` | `ChessGUI`: the pygame window. The only file that knows about drawing and the mouse. |
| `chess/main.py` | Starts the GUI. |
| `main.py` | Shortcut that starts the GUI, so `python main.py` works. |
| `tests/test_rules.py` | Automatic tests for the engine, saving/loading and the review. |
| `assets/` | Piece images (`white_K.png`, `black_N.png`, ...) used by the GUI, plus the original SVGs in `assets/svg/`. |

## Known limitations

- Draws are declared automatically (no "claim a draw" or "offer a draw" button).
- The computer opponent always plays Black, and the board doesn't flip in 2-player mode.
- The material-counting (greedy) bot is not written yet.
- The game review needs Stockfish installed, and judges moves only by score (it doesn't explain *why* a move was bad).
- Legal moves are checked by copying the board for every candidate move, which is fine for playing but slow for bots that look several moves ahead.

## Credits

The piece images are the "Cburnett" set by Colin M.L. Burnett (from [Wikimedia Commons](https://commons.wikimedia.org/wiki/Category:SVG_chess_pieces), as packaged by [Lichess](https://github.com/lichess-org/lila)), licensed under GPLv2+. They were converted from SVG to PNG for pygame.
