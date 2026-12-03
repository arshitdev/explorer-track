# Reflection

My explorer track project for Coding Cafe (Plaksha, Monsoon 2026) was a chess engine in Python with a clean object-oriented design and a pygame GUI. A longer version of this reflection is in the [annexure](ANNEXURE.md).

## What I built

An engine with every chess rule (castling, en passant, promotion with a choice of piece, checkmate, stalemate and all the draw rules), undo and resign, a pygame GUI, a random-move computer opponent, saved games, and a Stockfish game review that gives advice per phase plus a playing-style profile. 35 automatic tests check the rules. The optional material-counting bot did not get done.

## What I learnt

**More classes is not better OOP.** My first design had seven classes, including `Cell`, `Moves` and an `Ability` system so a queen could borrow a knight's move. It looked flexible on paper but was hard to follow in code: a `Cell` only did what an 8x8 list already does. In week 11 I rewrote it around `Piece` (with six subclasses), `Board`, `Game` and `Player`, and that version works. A class should exist because it has one clear job.

**Inheritance saves real code.** Two helper methods in `Piece`, slide and jump, cover every piece's movement; each piece just picks its directions.

**Small design choices matter.** A piece doesn't store its own position, so it can't get out of sync with the board. Check uses attacked squares, not legal moves, which avoids an infinite loop. A move is legal if my king isn't in check after playing it on a copy of the board, which handles pins and escaping check in one idea, though it is too slow for a bot that looks ahead.

**Keep the engine separate from the interface.** Only `gui.py` uses pygame, so I could test rules in the terminal.

**Chess has many edge cases.** Castling alone has five conditions, and en passant and repetition made me think hard about what the "state" of a game is.

I also learnt to talk to another program (Stockfish, through `subprocess` and UCI), to save objects as JSON, and to use AI as a tool while still understanding every line myself.

## What I would do differently

Start coding earlier instead of spending weeks on a design I threw away, write tests from the start instead of in the last week, commit more often, and leave more time for small final features. Next: a greedy bot, faster move checking, and custom pieces.
