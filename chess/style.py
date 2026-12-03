"""Playing-style profile: how attacking, defensive or positional was each player?

Every move gets exactly ONE of three labels:

  attacking  - the move goes after the opponent: it captures, gives check,
               creates a new threat (an enemy piece is now in danger), or
               aims a piece at the squares around the enemy king.
  defensive  - the move looks after your own position: it gets out of check,
               castles, moves a piece that was in danger, protects a piece
               that was in danger, or is a quiet move made while Stockfish
               says you are clearly worse (you are "holding on").
  positional - a quiet move that does neither: developing a piece, a pawn
               move, putting a piece on a better square. These moves improve
               your position slowly instead of attacking or defending.

The percentages are simply how many of your moves got each label. Stockfish is
also used to say how ACCURATE each kind of move was (the average "loss" of the
attacking moves, of the defensive moves and of the positional moves).

A piece is "in danger" if an enemy piece attacks it and either nobody defends
it, or the attacker is worth less than it (a pawn attacking a knight).
"""

from chess.pieces import Pawn, Knight, Bishop, Rook, Queen, King, other_color

ATTACKING = "attacking"
DEFENSIVE = "defensive"
POSITIONAL = "positional"
STYLES = [ATTACKING, DEFENSIVE, POSITIONAL]

VALUES = {Pawn: 1, Knight: 3, Bishop: 3, Rook: 5, Queen: 9, King: 100}

# A quiet move made while this many centipawns behind (1.5 pawns) counts as defensive
WORSE = -150

DESCRIPTIONS = {
    ATTACKING: "you look for captures, checks and threats against the enemy pieces",
    DEFENSIVE: "you spend many moves protecting your pieces and your king",
    POSITIONAL: "you prefer quiet moves that slowly improve your pieces",
}


def value(piece):
    return VALUES[type(piece)]


def attackers(board, row, col, by_color):
    """All pieces of by_color that attack the square (row, col)."""
    found = []
    for r in range(8):
        for c in range(8):
            piece = board.get_piece(r, c)
            if piece is not None and piece.color == by_color:
                if (row, col) in piece.get_attacks(board, r, c):
                    found.append(piece)
    return found


def is_defended(board, row, col):
    """Is the piece on (row, col) protected by its own side?

    Pieces don't "attack" squares with their own pieces on them, so we
    pretend for a moment that an enemy pawn stands there and ask whether
    the piece's own side could capture it."""
    piece = board.get_piece(row, col)
    board.grid[row][col] = Pawn(other_color(piece.color))
    defended = len(attackers(board, row, col, piece.color)) > 0
    board.grid[row][col] = piece
    return defended


def in_danger(board, row, col):
    """Could the piece on (row, col) be won by the opponent?"""
    piece = board.get_piece(row, col)
    if piece is None or isinstance(piece, King):
        return False
    enemies = attackers(board, row, col, other_color(piece.color))
    if not enemies:
        return False
    if not is_defended(board, row, col):
        return True
    return min(value(enemy) for enemy in enemies) < value(piece)


def pieces_in_danger(board, color):
    """The squares of all pieces of this colour that are in danger."""
    squares = set()
    for row in range(8):
        for col in range(8):
            piece = board.get_piece(row, col)
            if piece is not None and piece.color == color and in_danger(board, row, col):
                squares.add((row, col))
    return squares


def king_zone(board, color):
    """The squares right next to the king of this colour."""
    position = board.find_king(color)
    if position is None:
        return set()
    row, col = position
    return {(row + dr, col + dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1)
            if (dr, dc) != (0, 0) and board.is_inside(row + dr, col + dc)}


def board_style(before, after, start, end):
    """Label a move by looking at the board before and after it.

    before, after: Board objects. start, end: (row, col) of the move.
    Returns ATTACKING, DEFENSIVE, or None for a quiet move (decided later
    with the help of Stockfish's score)."""
    piece = before.get_piece(*start)
    color = piece.color
    enemy = other_color(color)
    (start_row, start_col), (end_row, end_col) = start, end

    if before.is_in_check(color):
        return DEFENSIVE                                  # getting out of check
    is_capture = (before.get_piece(*end) is not None
                  or (isinstance(piece, Pawn) and start_col != end_col))   # en passant too
    if is_capture or after.is_in_check(enemy):
        return ATTACKING                                  # capture or check
    if isinstance(piece, King) and abs(end_col - start_col) == 2:
        return DEFENSIVE                                  # castling: king to safety
    if in_danger(before, *start):
        return DEFENSIVE                                  # rescued a piece in danger
    if len(pieces_in_danger(after, color)) < len(pieces_in_danger(before, color)):
        return DEFENSIVE                                  # protected a piece in danger
    if pieces_in_danger(after, enemy) - pieces_in_danger(before, enemy):
        return ATTACKING                                  # a new threat
    zone = king_zone(after, enemy)
    moved = after.get_piece(*end)
    aims_now = zone & set(moved.get_attacks(after, end_row, end_col))
    aimed_before = zone & set(piece.get_attacks(before, start_row, start_col))
    if aims_now and not aimed_before:
        return ATTACKING                                  # aiming at the enemy king
    return None


def final_style(board_label, advantage):
    """Finish the label of a move. advantage: the mover's Stockfish score
    (centipawns, from the mover's point of view) just before the move."""
    if board_label is not None:
        return board_label
    if advantage <= WORSE:
        return DEFENSIVE                                  # quiet move while clearly worse
    return POSITIONAL


class StyleProfile:
    """The style percentages of one player, from that player's MoveReviews."""

    def __init__(self, moves):
        self.moves = moves
        self.counts = {style: 0 for style in STYLES}
        for review in moves:
            self.counts[review.style] += 1
        self.percentages = self.round_percentages()

    def round_percentages(self):
        """Percentages that always add up to exactly 100."""
        total = len(self.moves)
        if total == 0:
            return {style: 0 for style in STYLES}
        exact = {style: 100 * self.counts[style] / total for style in STYLES}
        rounded = {style: int(exact[style]) for style in STYLES}
        # give the missing points to the styles with the biggest leftover fractions
        leftover = sorted(STYLES, key=lambda style: exact[style] - rounded[style], reverse=True)
        for style in leftover[:100 - sum(rounded.values())]:
            rounded[style] += 1
        return rounded

    def main_style(self):
        return max(STYLES, key=lambda style: self.counts[style])

    def average_loss(self, style):
        losses = [review.loss for review in self.moves if review.style == style]
        if not losses:
            return None
        return sum(losses) / len(losses)

    def summary(self):
        """e.g. "45% attacking, 30% defensive, 25% positional" """
        return ", ".join(f"{self.percentages[style]}% {style}" for style in STYLES)

    def lines(self):
        """Sentences explaining the profile (the percentages themselves are in summary())."""
        if not self.moves:
            return []
        main = self.main_style()
        article = "an" if main == ATTACKING else "a"
        lines = [f"You are mainly {article} {main} player: {DESCRIPTIONS[main]}."]
        accuracy = {style: self.average_loss(style) for style in STYLES
                    if self.average_loss(style) is not None}
        parts = [f"{style} {loss / 100:.1f}" for style, loss in accuracy.items()]
        lines.append("Average pawns lost per move: " + ", ".join(parts) + ".")
        if len(accuracy) > 1:
            best = min(accuracy, key=accuracy.get)
            worst = max(accuracy, key=accuracy.get)
            if accuracy[worst] - accuracy[best] >= 30:
                lines.append(f"Your {best} moves are your most accurate; "
                             f"your {worst} moves need the most work.")
        return lines
