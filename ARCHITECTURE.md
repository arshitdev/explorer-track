# Architecture

This document describes how the code is organised right now. The code is split into five layers, and each file only uses files in its own layer or the layers below it:

```
gui.py      ChessGUI, Button      window, mouse, drawing
  |
analysis.py GameAnalyzer, Report  game review
style.py    StyleProfile          attacking / defensive / positional labels (used by analysis.py)
stockfish.py Stockfish            talks to the Stockfish program (used by analysis.py)
storage.py  save_game, load_game  games as JSON files
  |
game.py     Game                  turns, legal moves, castling, checkmate, draws, history, undo
  |
player.py   Player, ComputerPlayer
board.py    Board                 the 8x8 grid, moving pieces, attacked squares, check
  |
pieces.py   Piece + 6 subclasses  how each piece moves
```

The rules of chess live only in `pieces.py`, `board.py` and `game.py`. `gui.py` is the only file that imports pygame, so the engine can be used on its own (or with a different interface) without any dependencies.

## Key design decisions

- **A piece does not know where it is.** The board stores positions. Whenever a piece needs to work out its moves, the board passes in its `(row, col)`. This keeps a piece's state small (colour and whether it has moved) and avoids two copies of the position getting out of sync.
- **Positions are `(row, col)` pairs.** Row 0 is rank 8 (Black's side, top of the screen), row 7 is rank 1 (White's side). Col 0 is file a, col 7 is file h. Text squares like `"e2"` are only used at the edges (in `Game.make_move` and in move history), and are converted with `square_to_position` / `position_to_square` in `board.py`.
- **The board is a plain 8x8 list.** `grid[row][col]` holds a `Piece` object or `None`. There is no separate Cell class; a square's label can be calculated from its row and column whenever it's needed.
- **Movement is shared through two helpers.** `Piece.slide` (rook, bishop, queen) and `Piece.jump` (knight, king) take a list of directions. Each subclass just picks its directions, so the movement logic isn't repeated.
- **Moves and attacks are separate.** `get_attacks` returns the squares a piece threatens. For most pieces this is the same as `get_moves`, but a pawn moves forward and attacks diagonally, so it overrides `get_attacks`. Check detection uses attacks, never legal moves, which avoids an infinite loop (checking legality needs check detection, which would otherwise need legality).
- **Legal moves are tested on a copy of the board.** A candidate move is legal if, after playing it on a `deepcopy` of the board, your own king is not in check. This automatically handles pins, moving into check and escaping check. It's simple and correct, but slow for bots that search several moves ahead.
- **Rules that need the whole position live in Game.** Castling needs to know which squares are attacked, so `Game.get_castling_moves` adds the castling squares to the king's moves instead of `King.get_moves`.
- **Errors are exceptions with useful messages.** `Game.make_move` raises `ValueError` explaining why a move was rejected (empty square, wrong turn, impossible move, would leave king in check). The GUI just shows the message.
- **Undo saves whole boards.** Before each move, `Game` stores a copy of the board. Undo pops the last copy back.
- **Move-by-move state lives on the Board.** The en passant square and the 50-move counter are stored on `Board` and updated in `move_piece`. Because of that, the board copies used for legality testing and undo carry them automatically, and a pawn can see the en passant square in `get_moves` without knowing about `Game`.

## Classes

### 1. Piece (`pieces.py`)

Parent class for all pieces.

**Class variables** (set by each subclass)
- **letter:** one-letter symbol, e.g. `"R"` for rook, `"N"` for knight (`"K"` is the king).
- **name:** readable name, e.g. `"rook"`, used in messages.

**Instance variables**
- **color:** `WHITE` or `BLACK` (the strings `"white"` / `"black"`).
- **has_moved:** `False` until the piece moves. Used for the pawn's double move and for castling.

**Functions**
- **`__init__(color)`:** stores the colour and sets `has_moved` to `False`.
- **`symbol()`:** the letter in upper case for White, lower case for Black (used by the text display).
- **`get_moves(board, row, col)`:** the squares this piece can move to, following its movement rule. Does not check whether the move leaves the king in check. Every subclass must define it.
- **`get_attacks(board, row, col)`:** the squares this piece attacks. Same as `get_moves` unless overridden.
- **`slide(board, row, col, directions)`:** walks in each direction until it reaches the edge, an own piece (stops before it) or an enemy piece (includes it, then stops).
- **`jump(board, row, col, offsets)`:** tries each fixed offset and keeps squares that are on the board and not occupied by an own piece.

Module-level helpers: the direction lists `STRAIGHT`, `DIAGONAL`, `KNIGHT_JUMPS`, and `other_color(color)`.

### 2. The six pieces (`pieces.py`)

Each subclass sets `letter` and `name` and defines `get_moves`. None of them store extra variables.

| Class | Movement |
|---|---|
| `Rook` | `slide` along `STRAIGHT` |
| `Bishop` | `slide` along `DIAGONAL` |
| `Queen` | `slide` along `STRAIGHT + DIAGONAL` |
| `Knight` | `jump` to `KNIGHT_JUMPS` |
| `King` | `jump` one square in all 8 directions (castling is added by `Game`) |
| `Pawn` | One square forward if empty; two squares on its first move if both are empty; diagonal captures; en passant onto `board.en_passant`. `direction()` gives -1 for White (up the screen) and +1 for Black. Overrides `get_attacks` to return the two forward diagonals. |

### 3. Board (`board.py`)

Stores which piece is on which square and answers questions about the position.

**Instance variables**
- **grid:** 8 lists of 8 entries, each a `Piece` or `None`.
- **en_passant:** the square a pawn just skipped with a two-square move, or `None`. It is set by that move and cleared by the next one, so en passant is only possible straight away.
- **halfmove_clock:** moves (by either side) since the last capture or pawn move, for the 50-move rule.

**Functions**
- **`__init__()`:** creates an empty grid.
- **`setup()`:** places the 32 pieces on their starting squares.
- **`is_inside(row, col)`:** whether a square is on the board.
- **`get_piece(row, col)` / `place_piece(piece, row, col)`:** read or set a square.
- **`move_piece(start, end, promotion="Q")`:** moves a piece without checking legality and returns any captured piece. Sets `has_moved`, updates `en_passant` and `halfmove_clock`. Also handles the side effects of special moves: removes the captured pawn in an en passant capture, moves the rook when the king moves two squares (castling), and replaces a pawn reaching the last row with the piece named by `promotion` (`"Q"`, `"R"`, `"B"` or `"N"`, looked up in `PROMOTION_PIECES`).
- **`find_king(color)`:** the `(row, col)` of that colour's king.
- **`is_square_attacked(row, col, by_color)`:** whether any piece of `by_color` attacks the square, using `get_attacks`.
- **`is_in_check(color)`:** whether that colour's king is attacked.
- **`has_insufficient_material()`:** whether neither side can checkmate (king vs king, king + one bishop or knight vs king, or only bishops all on the same square colour).
- **`can_capture_en_passant()`:** whether an en passant capture is actually possible right now (a pawn stands beside the one that just moved two squares).
- **`position_key()`:** a summary of the position (pieces, castling rights, a usable en passant square), used to detect repetitions.
- **`display()`:** the board as text, with ranks and files labelled.

Module-level helpers: `square_to_position("e2")` gives `(6, 4)` (raises `ValueError` for bad input), and `position_to_square(6, 4)` gives `"e2"`.

### 4. Game (`game.py`)

Coordinates one game: whose turn it is, which moves are legal, and when the game ends.

**Instance variables**
- **board:** the current `Board`.
- **players:** a dictionary `{WHITE: Player, BLACK: Player}`.
- **current_color:** whose turn it is (White starts).
- **history:** moves played as text, e.g. `["e2-e4", "e7-e5", "d4xe5"]` (`x` marks a capture, and `=N` at the end marks a promotion, e.g. `"e7-e8=N"`).
- **saved_boards:** a copy of the board before each move, for undo.
- **game_over:** `True` once the game has ended.
- **result:** a message such as `"Checkmate! White wins."`, empty while the game is running.
- **resigned:** `True` if the game ended by resignation, so undo knows to take back the resignation instead of a move.
- **positions:** the `position_key()` of every position so far (with whose turn it is), for threefold repetition.

**Functions**
- **`__init__(white_player=None, black_player=None)`:** sets up the board and creates default human players if none are given.
- **`current_player()`:** the `Player` whose turn it is.
- **`get_legal_moves(row, col)`:** the piece's moves (plus castling for a king), keeping only those that don't leave its own king in check.
- **`get_castling_moves(row, col)`:** castling squares for the king, if the king and rook haven't moved, the squares between are empty, and the king is not in check and doesn't pass through or land on an attacked square.
- **`all_legal_moves(color)`:** every legal move for a colour, as `((row, col), (row, col))` pairs.
- **`is_in_check()`:** whether the player to move is in check.
- **`is_checkmate(color)` / `is_stalemate(color)`:** no legal moves, with or without being in check.
- **`is_promotion(start, end)`:** whether the move is a pawn reaching the last row, so the player must choose a piece.
- **`make_move(start_text, end_text, promotion="Q")`:** plays a move given as text (e.g. `"e2", "e4"`; for a promotion, `promotion` is the new piece's letter). Raises `ValueError` with a reason if it isn't allowed. Saves the board for undo, records history, switches turn and checks for the end of the game. Returns any captured piece.
- **`position_key()`:** the board's position key plus whose turn it is.
- **`check_game_over()`:** sets `game_over` and `result` on checkmate, stalemate, insufficient material, the 50-move rule (100 moves in total without a capture or pawn move) or threefold repetition. Draws are declared automatically.
- **`undo()`:** restores the previous board, turn and position list. If the game ended by resignation, it only takes back the resignation.
- **`resign()`:** the player to move gives up.

### 5. Player and ComputerPlayer (`player.py`)

- **Player:** stores `name` and `color`. `is_computer()` returns `False`.
- **ComputerPlayer(Player):** inherits name and colour, overrides `is_computer()` to return `True`, and adds `choose_move(game)`, which picks a random legal move and returns it as text, e.g. `("g8", "f6")`.

New bot strategies can be added as more `Player` subclasses with their own `choose_move`. The GUI only relies on `is_computer()` and `choose_move()`.

### 6. ChessGUI and Button (`gui.py`)

- **Button:** a labelled rectangle with `is_clicked(x, y)` and `draw(screen, font)`.
- **ChessGUI:** owns the pygame window and the current `Game`.
  - Variables: `game`, `selected` (the clicked piece's square), `highlights` (its legal moves), `message` (status text), `buttons`, `promotion` (a pawn move waiting for the player to pick a piece), `saved_path` (where the finished game was saved), `review_lines` and `review_scroll` (the review being shown).
  - Input: `handle_click` decides whether a click is a button, selecting a piece or a move; `select`, `try_move`, `press_button`, `undo` (against the computer it takes back both moves), `computer_turn`. When a move is a promotion, `try_move` stores it in `promotion` instead of playing it; `choose_promotion` plays it once the player clicks one of the four pieces (`promotion_squares` says where they are drawn), or cancels it.
  - Drawing: `draw_board` (squares, selection, red king in check), `draw_pieces` (the piece images from `assets/`, loaded once by `load_piece_images`; falls back to a circle with the piece letter if an image is missing), `draw_move_markers` (dots for moves, rings for captures), `draw_panel` (status, move history, buttons), `draw_review` (the game review over the board), `draw_promotion_choice` (darkens the board and shows the four promotion pieces). `draw_piece` draws one piece and is shared by `draw_pieces` and `draw_promotion_choice`.
  - Saving and review: `save_if_finished` saves the game once it ends; `review` runs `review_game` for the human player(s) and stores the advice in `review_lines`.
  - `run()`: the main loop, which handles events, draws at up to 30 frames per second and lets the computer move after a short delay.

### 7. Storage (`storage.py`)

- **`save_game(game)`:** writes the players, the result and `game.history` to a new JSON file in `saved_games/` and returns its path. The board itself is not stored.
- **`load_game(path)`:** reads the file and replays every move with `Game.make_move`, so the position is rebuilt (and checked) by the normal rules. A resignation is copied across from the saved result.
- **`split_move(move)`:** turns a history entry into `make_move`'s arguments, e.g. `"d7xc8=N"` into `("d7", "c8", "N")`. Also used by the analysis.
- **`list_saved_games()`:** the paths of all saved games.

### 8. Stockfish (`stockfish.py`)

- **Stockfish:** starts the Stockfish program installed on the computer and talks to it with UCI text commands (`position startpos moves e2e4 ...`, `go depth 16`).
  - **`evaluate(moves)`:** returns `(score, best_move)` for the position after those moves. The score is in centipawns from White's point of view; a forced checkmate counts as ±10000.
  - Can be used as `with Stockfish() as engine:` so the program is always closed.
- **`is_installed()`:** whether Stockfish can be found.

Keeping Stockfish behind this small class means the analysis code doesn't know about processes or UCI, and a different engine could be swapped in with the same `evaluate` method.

### 9. Analysis (`analysis.py`)

- **`game_phase(board, half_moves)`:** endgame if no queens are left or the pieces (not counting pawns and kings) add up to 26 or less; opening for the first 10 moves; otherwise middlegame.
- **MoveReview:** one move's number, colour, phase, loss, label (good / inaccuracy / mistake / blunder), Stockfish's better move and its style (attacking / defensive / positional).
- **GameAnalyzer:** replays the game, asks the engine to score every position once, and works out each move's loss (how much the score dropped for the player who moved, capped at 1000). A move that matches Stockfish's own top choice always counts as a loss of 0. Also notes whether each side castled.
- **Report:** for one colour, grades each phase by its average loss (strong / decent / shaky / weak) and writes the advice: a line per phase, a headline comparing the best and worst phase, a tip for a weak phase, a reminder to castle, and the biggest mistake.
- **`review_game(moves, players_to_review, engine=None)`:** runs all of the above (with a real Stockfish unless another engine is passed in, which is how the tests use a fake one) and returns `{color: Report}` (`report.lines()` is the advice, `report.style` the style profile). Also runnable from the terminal on a saved game.

### 10. Style profile (`style.py`)

- **`board_style(before, after, start, end)`:** labels a move from the boards before and after it. *Attacking:* a capture, a check, a new threat (an enemy piece is now in danger) or a piece newly aimed at the squares around the enemy king. *Defensive:* getting out of check, castling, moving a piece that was in danger, or protecting one. Anything else returns `None` (a quiet move).
- **`final_style(label, advantage)`:** a quiet move becomes *defensive* if Stockfish says the mover was at least 1.5 pawns behind, otherwise *positional* (developing, pawn moves, improving a piece).
- A piece is **in danger** if an enemy piece attacks it and it is either undefended or attacked by something worth less.
- **StyleProfile:** for one player, the percentage of moves with each label (always adding up to 100), the main style, and the average Stockfish loss of each kind of move (how accurately you attack, defend and manoeuvre).
- The GUI shows the profile as three coloured bars; the review can be scrolled with the mouse wheel.

## How a move flows through the code

1. The player clicks a piece. `ChessGUI.select` asks `Game.get_legal_moves` and shows the squares.
2. The player clicks a destination. `ChessGUI.try_move` calls `Game.make_move("e2", "e4")`.
3. `Game` converts the text to positions, checks the turn and legality, saves the board, and calls `Board.move_piece`.
4. `Game` records the move, switches `current_color` and runs `check_game_over`.
5. The GUI updates its message (check, checkmate, stalemate or whose turn) and redraws.

## Not built yet / future design

- **Material-counting (greedy) bot:** a `Player` subclass whose `choose_move` picks the move that wins the most material, to compare with the random bot.
- **Faster search:** making and undoing moves in place instead of copying the board, so bots can look several moves ahead.
- **Modular abilities:** the original design idea was to describe movement as reusable ability objects attached to each piece (e.g. `Queen` with `[Slide(STRAIGHT), Slide(DIAGONAL)]`), so a piece's powers could be changed or combined without writing a new class. The `slide`/`jump` helpers with direction lists are the first step towards this.
