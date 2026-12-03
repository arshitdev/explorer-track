# Plan

Status: [x] done, [~] partly done, [ ] not started

- Week 05: Proposal, Timeline, Dev Environment, initial repo
  - [x] [Proposal.md](PROPOSAL.md)
  - [x] [Plan.md](PLAN.md)
- Week 06: Architectural Design
  - [x] State Representation
  - [x] OOP Design ([ARCHITECTURE.md](ARCHITECTURE.md))
- Week 07: Phase 1
  - [x] Map OOP Design to classes
  - [x] Implement valid moves for pieces
- Week 08: Phase 2
  - [x] Complete the basic chess engine
  - [x] Player by player move capability
- Week 09: Phase 3 (midpoint checkpoint)
  - [x] Learn PyGame
  - [x] Implement PyGame wrapper around the library
- Week 10: Phase 4 (feature freeze)
  - [x] Checkmate detector (plus stalemate)
  - [x] Special moves: castling and en passant
  - [x] Random move bot
  - [ ] Material-counting greedy bot (optional)
- Week 11: Integration and Testing
  - [x] Testing: 35 automatic tests in [tests/test_rules.py](tests/test_rules.py) (run with `python -m unittest discover tests`): standard move counts (perft) from four test positions, castling, en passant, promotion, checkmate, stalemate, every draw rule, undo/resign, saving/loading, the game review, and random bot-vs-bot games that must all finish without crashing
  - [ ] Try playing games with friends and against supported bots
  - [x] Debug any errors and release first MVP (fixed: undo after resigning took back a move)
- Week 12: Refinement & Optimization
  - [x] En passant
  - [x] Choice of piece on promotion
  - [x] Draw rules (50-move rule, threefold repetition, insufficient material)
  - [ ] Faster legal-move checking (make/undo a move instead of copying the board)
- Week 13: Documentation
  - [x] README updated to match the code
  - [x] ARCHITECTURE.md updated to match the code
  - [x] [REFLECTION.md](REFLECTION.md): what I learnt over the project (one page), with the longer version in [ANNEXURE.md](ANNEXURE.md)
- Week 14: Presentation Prep & Buffer
- Week 15: Final Presentation
- Week 16: home 🏡 ;)

## Done beyond the original plan

- Undo and resign
- Helpful error messages for illegal moves
- Legal-move highlights, check highlight and move history in the GUI
- Piece images in the GUI
- Saving games to JSON files and loading them again
- Game review with Stockfish: advice per phase (opening, middlegame, endgame), suggested by my professor
- Playing-style profile in the review: what share of your moves were attacking, defensive or positional, and how accurate each kind was
- A picker in the GUI for the promotion piece (queen, knight, rook or bishop)
- Automatic tests for the rules
