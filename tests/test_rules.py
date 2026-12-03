"""Automatic tests for the chess engine.

Run them from the project folder with:

    python -m unittest discover tests

(or just:  python tests/test_rules.py)

They only test the engine (pieces, board, game), saving/loading and the
game review logic, so pygame and Stockfish are not needed. Instead of the
real Stockfish, the review test uses a small fake engine that returns
made-up scores.
"""

import os
import random
import sys
import tempfile
import unittest

# Make "import chess" work when the tests are run from any folder
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from chess.analysis import review_game, to_uci, from_uci
from chess.board import Board, square_to_position, position_to_square
from chess.game import Game
from chess.pieces import WHITE, BLACK, Pawn, Knight, Bishop, Rook, Queen, King
from chess.player import ComputerPlayer
from chess.storage import save_game, load_game, split_move


# ---------------------------------------------------------------- helpers

PIECE_LETTERS = {"p": Pawn, "n": Knight, "b": Bishop, "r": Rook, "q": Queen, "k": King}


def game_from_fen(fen):
    """Build a Game from a FEN string, the standard way to write down a chess
    position, e.g. "8/8/8/8/8/8/8/K6k w - -". Upper case = White, lower case =
    Black, numbers = empty squares, then whose turn it is and castling rights."""
    placement, turn, castling = fen.split()[:3]
    board = Board()
    for row, row_text in enumerate(placement.split("/")):
        col = 0
        for char in row_text:
            if char.isdigit():
                col += int(char)
                continue
            piece = PIECE_LETTERS[char.lower()](WHITE if char.isupper() else BLACK)
            # Pawns on their starting row haven't moved; every other piece is
            # marked as moved, and the castling rights below "unmove" kings and rooks
            start_row = 6 if piece.color == WHITE else 1
            piece.has_moved = not (isinstance(piece, Pawn) and row == start_row)
            board.place_piece(piece, row, col)
            col += 1

    for letter, (row, rook_col) in {"K": (7, 7), "Q": (7, 0), "k": (0, 7), "q": (0, 0)}.items():
        if letter in castling:
            board.get_piece(row, 4).has_moved = False
            board.get_piece(row, rook_col).has_moved = False

    game = Game()
    game.board = board
    game.current_color = WHITE if turn == "w" else BLACK
    game.positions = [game.position_key()]
    return game


def perft(game, depth):
    """Count every possible sequence of `depth` moves from this position.
    The correct counts for many positions are known, so this checks that
    exactly the right moves are allowed: no missing moves, no extra ones."""
    moves = game.all_legal_moves(game.current_color)
    if depth == 1:
        return len(moves)
    total = 0
    for start, end in moves:
        game.make_move(position_to_square(*start), position_to_square(*end))
        total += perft(game, depth - 1)
        game.undo()
    return total


def play(game, moves):
    """Play moves written like "e2-e4" or "b7xa8=N"."""
    for move in moves:
        game.make_move(*split_move(move))


# ---------------------------------------------------------------- tests

class TestMoveCounts(unittest.TestCase):
    """Perft: the standard test for chess move generators. The expected
    numbers come from the Chess Programming Wiki ("Perft Results")."""

    def test_starting_position(self):
        game = Game()
        self.assertEqual(perft(game, 1), 20)
        self.assertEqual(perft(game, 2), 400)
        self.assertEqual(perft(game, 3), 8902)

    def test_kiwipete(self):
        # A busy position full of castling, pins and captures
        game = game_from_fen("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq -")
        self.assertEqual(perft(game, 1), 48)
        self.assertEqual(perft(game, 2), 2039)

    def test_endgame_with_en_passant_and_checks(self):
        game = game_from_fen("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - -")
        self.assertEqual(perft(game, 1), 14)
        self.assertEqual(perft(game, 2), 191)
        self.assertEqual(perft(game, 3), 2812)

    def test_in_check_position(self):
        game = game_from_fen("r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq -")
        self.assertEqual(perft(game, 1), 6)


class TestSquares(unittest.TestCase):

    def test_text_to_position_and_back(self):
        self.assertEqual(square_to_position("e2"), (6, 4))
        self.assertEqual(square_to_position("a8"), (0, 0))
        self.assertEqual(position_to_square(7, 7), "h1")

    def test_bad_square(self):
        with self.assertRaises(ValueError):
            square_to_position("z9")


class TestIllegalMoves(unittest.TestCase):

    def test_wrong_turn(self):
        with self.assertRaises(ValueError):
            Game().make_move("e7", "e5")

    def test_empty_square(self):
        with self.assertRaises(ValueError):
            Game().make_move("e4", "e5")

    def test_impossible_move(self):
        with self.assertRaisesRegex(ValueError, "cannot move"):
            Game().make_move("e1", "e3")

    def test_pinned_piece_cannot_move(self):
        # The knight on e2 is pinned to the king by the rook on e8
        game = game_from_fen("4r2k/8/8/8/8/8/4N3/4K3 w - -")
        with self.assertRaisesRegex(ValueError, "leave your king in check"):
            game.make_move("e2", "c3")


class TestSpecialMoves(unittest.TestCase):

    def test_castling_both_sides(self):
        game = game_from_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq -")
        game.make_move("e1", "g1")
        self.assertIsInstance(game.board.get_piece(7, 6), King)
        self.assertIsInstance(game.board.get_piece(7, 5), Rook)
        game.make_move("e8", "c8")
        self.assertIsInstance(game.board.get_piece(0, 2), King)
        self.assertIsInstance(game.board.get_piece(0, 3), Rook)

    def test_no_castling_through_attacked_square(self):
        # The black rook on f8 attacks f1, which the king would walk over
        game = game_from_fen("5r1k/8/8/8/8/8/8/4K2R w K -")
        self.assertNotIn((7, 6), game.get_legal_moves(7, 4))

    def test_no_castling_after_king_moved(self):
        game = game_from_fen("4k3/8/8/8/8/8/8/4K2R w K -")
        play(game, ["e1-f1", "e8-d8", "f1-e1", "d8-e8"])
        self.assertNotIn((7, 6), game.get_legal_moves(7, 4))

    def test_en_passant(self):
        game = Game()
        play(game, ["e2-e4", "a7-a6", "e4-e5", "d7-d5", "e5-d6"])
        self.assertIsNone(game.board.get_piece(3, 3))          # the d5 pawn is gone
        self.assertIsInstance(game.board.get_piece(2, 3), Pawn)

    def test_en_passant_only_straight_away(self):
        game = Game()
        play(game, ["e2-e4", "a7-a6", "e4-e5", "d7-d5", "a2-a3", "a6-a5"])
        with self.assertRaises(ValueError):
            game.make_move("e5", "d6")


class TestPromotion(unittest.TestCase):
    # After these moves White's pawn on b7 can capture the rook on a8
    SETUP = ["a2-a4", "b7-b5", "a4xb5", "a7-a6", "b5xa6", "c8-b7", "a6xb7", "h7-h6"]

    def promote(self, letter=None):
        game = Game()
        play(game, self.SETUP)
        if letter is None:
            game.make_move("b7", "a8")
        else:
            game.make_move("b7", "a8", letter)
        return game

    def test_default_is_queen(self):
        game = self.promote()
        self.assertIsInstance(game.board.get_piece(0, 0), Queen)
        self.assertEqual(game.history[-1], "b7xa8=Q")

    def test_each_choice(self):
        for letter, piece_class in [("Q", Queen), ("R", Rook), ("B", Bishop), ("N", Knight), ("n", Knight)]:
            game = self.promote(letter)
            self.assertIsInstance(game.board.get_piece(0, 0), piece_class)
            self.assertEqual(game.history[-1], "b7xa8=" + letter.upper())

    def test_cannot_promote_to_king(self):
        game = Game()
        play(game, self.SETUP)
        with self.assertRaises(ValueError):
            game.make_move("b7", "a8", "K")

    def test_undo_promotion(self):
        game = self.promote("N")
        game.undo()
        self.assertIsInstance(game.board.get_piece(1, 1), Pawn)

    def test_is_promotion(self):
        game = Game()
        play(game, self.SETUP)
        self.assertTrue(game.is_promotion((1, 1), (0, 0)))
        self.assertFalse(game.is_promotion((6, 4), (4, 4)))


class TestGameEnd(unittest.TestCase):

    def test_fools_mate(self):
        game = Game()
        play(game, ["f2-f3", "e7-e5", "g2-g4", "d8-h4"])
        self.assertTrue(game.game_over)
        self.assertEqual(game.result, "Checkmate! Black wins.")

    def test_stalemate(self):
        game = game_from_fen("7k/8/6Q1/8/8/8/8/K7 w - -")
        game.make_move("g6", "f7")
        self.assertEqual(game.result, "Stalemate! The game is a draw.")

    def test_king_and_knight_vs_king_is_a_draw(self):
        game = game_from_fen("7k/8/8/8/8/5r2/8/K5N1 w - -")
        game.make_move("g1", "f3")        # knight takes the last black piece
        self.assertEqual(game.result, "Draw! Not enough pieces left to checkmate.")

    def test_king_and_rook_vs_king_goes_on(self):
        game = game_from_fen("7k/8/8/8/8/8/8/K6R w - -")
        game.make_move("h1", "h2")
        self.assertFalse(game.game_over)

    def test_bare_kings_draw(self):
        game = game_from_fen("7k/8/8/8/8/8/1q6/K7 w - -")
        game.make_move("a1", "b2")        # king takes the last piece
        self.assertEqual(game.result, "Draw! Not enough pieces left to checkmate.")

    def test_threefold_repetition(self):
        game = Game()
        play(game, ["g1-f3", "g8-f6", "f3-g1", "f6-g8", "g1-f3", "g8-f6", "f3-g1", "f6-g8"])
        self.assertEqual(game.result, "Draw by threefold repetition.")

    def test_fifty_move_rule(self):
        game = game_from_fen("7k/8/8/8/8/8/8/K6R w - -")
        game.board.halfmove_clock = 99
        game.make_move("h1", "h2")
        self.assertEqual(game.result, "Draw by the 50-move rule.")


class TestUndoAndResign(unittest.TestCase):

    def test_undo_restores_position_and_turn(self):
        game = Game()
        before = game.board.position_key()
        game.make_move("e2", "e4")
        game.undo()
        self.assertEqual(game.board.position_key(), before)
        self.assertEqual(game.current_color, WHITE)
        self.assertEqual(game.history, [])

    def test_undo_with_no_moves(self):
        with self.assertRaises(ValueError):
            Game().undo()

    def test_undo_after_resign_only_takes_back_the_resignation(self):
        # This was a real bug: undo used to take back a move as well
        game = Game()
        game.make_move("e2", "e4")
        game.resign()
        self.assertTrue(game.game_over)
        game.undo()
        self.assertFalse(game.game_over)
        self.assertEqual(game.history, ["e2-e4"])


class TestSaveAndLoad(unittest.TestCase):

    def test_round_trip(self):
        game = Game()
        play(game, TestPromotion.SETUP + ["b7xa8=N"])
        game.resign()
        with tempfile.TemporaryDirectory() as folder:
            loaded = load_game(save_game(game, folder))
        self.assertEqual(loaded.history, game.history)
        self.assertEqual(loaded.board.position_key(), game.board.position_key())
        self.assertEqual(loaded.result, game.result)
        self.assertTrue(loaded.resigned)

    def test_split_move(self):
        self.assertEqual(split_move("e2-e4"), ("e2", "e4", "Q"))
        self.assertEqual(split_move("d7xc8=N"), ("d7", "c8", "N"))


class TestComputerGames(unittest.TestCase):

    def test_random_bot_games_finish(self):
        """Bot-vs-bot games reach strange positions nobody would set up by hand.
        Every game must end properly, without an error."""
        random.seed(2026)
        for _ in range(5):
            game = Game(ComputerPlayer("A", WHITE), ComputerPlayer("B", BLACK))
            while not game.game_over:
                start, end = game.current_player().choose_move(game)
                game.make_move(start, end)
            self.assertTrue(game.result)


class FakeEngine:
    """Pretends to be Stockfish: White gets steadily better, and it always
    suggests the same move."""

    def evaluate(self, moves):
        return 10 * len(moves), "e2e4"


class TestReview(unittest.TestCase):

    def test_review_runs_and_gives_advice(self):
        game = Game()
        play(game, ["e2-e4", "e7-e5", "g1-f3", "b8-c6", "f1-c4", "g8-f6"])
        reports = review_game(game.history, engine=FakeEngine())
        self.assertEqual(set(reports), {WHITE, BLACK})
        for report in reports.values():
            self.assertTrue(report.lines())
            self.assertEqual(sum(report.style.percentages.values()), 100)

    def test_uci_conversion(self):
        self.assertEqual(to_uci("e2", "e4", Pawn(WHITE)), "e2e4")
        self.assertEqual(to_uci("e7", "e8", Pawn(WHITE), "N"), "e7e8n")
        self.assertEqual(from_uci("e7e8q"), "e7-e8=Q")
        self.assertEqual(from_uci("g1f3"), "g1-f3")


if __name__ == "__main__":
    unittest.main()
