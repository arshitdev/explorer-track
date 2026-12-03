# Annexure: Detailed Reflection

This is the full version of my one-page [reflection](REFLECTION.md). It is my reflection on the Chess OOP Engine, my explorer track project for the Coding Cafe course at Plaksha (Monsoon 2026). It covers what I set out to do, what I actually built, what went wrong along the way, and what I learnt from it.

## Where I started

In week 5 I wrote in my [proposal](PROPOSAL.md) that I wanted to build a modular, open-source chess engine in Python, where you could change what a piece can do, add new pieces and plug in different bots. I also wanted it to show what a good object-oriented design looks like. At that point I knew the rules of chess well, but I had never designed a program with more than a couple of classes, and I had never used pygame.

## What I ended up building

- A chess engine with no dependencies (`pieces.py`, `board.py`, `game.py`) that knows every rule: all six pieces, check, checkmate, stalemate, castling with all its conditions, en passant, promotion, and draws by insufficient material, the 50-move rule and threefold repetition.
- Undo, resign, and clear error messages for illegal moves (e.g. "That move would leave your king in check.").
- A pygame GUI with piece images, legal-move dots, a check highlight and a move history.
- Two-player mode and a computer opponent that plays random legal moves.
- Saving finished games as JSON files and loading them again.
- A game review that uses Stockfish to score every move and gives advice per phase ("your opening is strong, however you struggle in the middlegame"), plus a playing-style profile (how many of your moves were attacking, defensive or positional). This was my professor's suggestion and it went beyond my original plan.

One thing from the plan did not get done: the material-counting greedy bot (it was optional). Choosing the piece on promotion was also left until the very end, and I only added it in the last week. I also never got to properly play-test it with friends.

## What I learnt

### 1. Designing on paper is not the same as designing well

My first architecture (weeks 6 to 8) had seven classes: `Piece`, `Board`, `GameEngine`, `Moves`, `Cell`, `Player` and `Ability`. I spent a lot of time on it. Every piece was going to own a list of `Ability` objects ("cross", "straight", "L-shape", "jump"), so that you could give a queen the knight's ability. It sounded very flexible and very "object-oriented".

When I actually started writing it, it was hard to follow. A `Cell` class only stored a row, a column and a piece, which a plain 8x8 list already does. The `Ability` objects needed to know about the board, the piece, the game and special conditions, so the simple idea turned into a lot of code that was hard to reason about. In week 11 I threw most of it away and rewrote the engine with far fewer classes: `Piece` with six subclasses, `Board`, `Game` and `Player`, plus the pygame GUI. I spent week 13 tidying that version up and splitting it into clear layers. That is the version that works.

The lesson for me: more classes does not mean better OOP. A class should exist because it has a clear job, not because the thing exists in real life. A square on a chessboard is a real thing, but in my code it didn't need to be a class.

### 2. Inheritance and avoiding repeated code

In the final version, `Piece` is a parent class and each piece overrides `get_moves`. Rook, bishop and queen all "slide" in a direction until something blocks them, and knight and king "jump" by fixed offsets. Instead of writing that loop six times, I wrote two helper methods (`slide` and `jump`) in the parent class, and each child class just passes in its directions. The queen is literally the rook's directions plus the bishop's directions. This is the part of the project where inheritance finally made sense to me, because I could see the code it saved.

It also kept a little of my original idea: if you want a new piece, you write a small subclass and choose its directions.

### 3. Small design decisions have big effects

A few decisions made everything else easier:

- **A piece does not know where it is.** Only the board stores positions. Earlier I worried about how a piece would find its own square, but storing the position in two places would mean the two copies could get out of sync. Passing `(row, col)` in when needed was simpler.
- **Moves and attacks are separate.** A pawn moves forward but attacks diagonally, so I needed `get_attacks` as well as `get_moves`. This also fixed a problem that confused me for a while: to know if a move is legal you need to know if your king is in check, and if "check" was worked out using legal moves you get an infinite loop. Using attacked squares for check breaks the loop.
- **Legal moves are tested on a copy of the board.** Instead of writing special rules for pins, moving into check and escaping check, I play the move on a `deepcopy` of the board and see if my king is in check. One simple idea handles all three cases. The trade-off is speed: it is fine for a human game but would be too slow for a bot that looks many moves ahead. I learnt that "simple and correct" is a good first version, and that you can note the cost and come back to it later.
- **Keeping per-move state on the board.** The en passant square and the 50-move counter live on `Board`, so every board copy (for undo and for testing legality) carries them automatically.

### 4. Separating the engine from the interface

`gui.py` is the only file that imports pygame. The engine can be used on its own from the Python shell (`g = Game(); g.make_move("e2", "e4")`), which was in my proposal from the start. This separation helped me a lot in practice: when a rule was broken, I could test it in the terminal without clicking around in the window, and when the GUI looked wrong, I knew the rules were not the problem.

### 5. Chess rules are harder than they look

I thought I knew chess well, but writing it down for a computer showed me how many edge cases there are. Castling alone has five conditions (king and rook not moved, squares between them empty, king not in check, not passing through an attacked square, not landing on one). En passant is only allowed on the very next move. Threefold repetition means comparing whole positions, not just moves. Each of these forced me to think about exactly what "state" a game has, which was one of the challenges I wrote in my proposal.

### 6. Testing and debugging

I checked the rules by playing test games, by comparing the number of possible positions after a few moves against the known standard counts (perft), and by running 15 random bot-vs-bot games to make sure none of them crashed. Bot-vs-bot games were a cheap way to hit strange positions I would never set up by hand. I also found bugs that only show up when features interact, for example undo after resigning used to take back a real move instead of just the resignation.

The lesson: testing is not something you do once at the end. My plan had one week for integration and testing, and it was not enough. I should have written small automatic tests from the start. In the end I turned these checks into 35 automatic tests (`tests/test_rules.py`) that run in about 11 seconds, but only in the last week, so for most of the project I was still checking things by hand.

### 7. Working with an external program and files

For the game review I had to talk to Stockfish, which is a separate program. I learnt how to start it with `subprocess` and talk to it in text using the UCI protocol, and what its scores mean (centipawns, "mate in 3"). I also learnt to turn scores into something useful: the drop in score after a move is its "loss", and I grouped losses into inaccuracies, mistakes and blunders, then into opening, middlegame and endgame. Saving games as JSON taught me how to turn my objects into data and back again.

### 8. Documentation is part of the project

I kept `ARCHITECTURE.md`, `README.md` and `PLAN.md` up to date throughout, and rewrote them after the big rewrite. Writing down *why* I made each decision made me notice weak decisions earlier. Having a plan with checkboxes also made it obvious when I was falling behind.

### 9. Using AI as a tool

I worked on part of this project with Claude, in a separate copy of the repository so my original stayed untouched. It was most useful for explaining things (like UCI or why my check detection was looping), reviewing my design and helping with the bigger features after the rewrite. I learnt that I still had to understand every part of the code myself: when I couldn't explain a piece of code, that was usually where the bugs were, and I needed to be able to explain all of it for the presentation anyway.

## What I would do differently

- **Start writing code earlier.** I spent weeks 6 to 8 on a design that I later threw away. A small working version first, and then a better design, would have shown me the problems much sooner.
- **Commit more often, with clear messages.** Most of my progress is in a few big commits, including one that "changed the entire architecture". Smaller commits would have made it easier to see what broke and when. I also committed `__pycache__` files by accident, which a `.gitignore` from day one would have avoided.
- **Write automatic tests from the start**, instead of relying on playing games by hand.
- **Leave more time for the last 20%.** Promotion choice and the greedy bot were small features, but they kept getting pushed back by bugs. Promotion choice only made it in during the final week, and the greedy bot didn't make it at all.

## What's next

If I continue the project, I would like to add the material-counting greedy bot (and compare it with the random bot), make legal-move checking faster by making and undoing moves instead of copying the board, and then go back to my original idea of custom pieces with new abilities, now with a design that can actually support it.

## Summary

The biggest thing I learnt is that good object-oriented design is about giving each class one clear job and keeping the parts separate, not about having lots of classes. I learnt this by building the complicated version first and then simplifying it. I started the semester having never built anything this size, and I now have a working chess game with a GUI, a computer opponent and a game review, and I understand how every part of it fits together.
