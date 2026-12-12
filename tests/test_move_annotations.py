import unittest
from types import SimpleNamespace

from djhchess.mychess import TempChessPosition
from djhchess.square import Square
from ChessNavigator import ChessGUI, generate_fen_path, wrap_text


class DummyFont:
    def size(self, text):
        return (len(text) * 10, 10)


class MoveAnnotationTests(unittest.TestCase):
    def test_square_annotation_conversion(self):
        result = TempChessPosition.convert_move("R@e4")
        self.assertEqual(
            result,
            {"type": "square_annotation", "color": "R", "square": "e4"},
        )

    def test_arrow_annotation_conversion(self):
        result = TempChessPosition.convert_move("A:e2-e4:G")
        self.assertEqual(
            result,
            {
                "type": "arrow_annotation",
                "from": "e2",
                "to": "e4",
                "color": "G",
            },
        )

    def test_annotations_attach_to_preceding_move(self):
        fen = "8/8/8/8/8/8/4P3/4K2k w - - 0 1"
        fen_result, _grid, _labels, _anim, annotations = generate_fen_path(
            fen,
            ["e2e4", "R@e4", "A:e2-e4:B"],
        )
        self.assertIn(1, annotations)
        self.assertEqual(
            [item["type"] for item in annotations[1]],
            ["square_annotation", "arrow_annotation"],
        )
        self.assertEqual(len(fen_result[0]), 2)

    def test_only_current_tree_position_annotations_are_visible(self):
        gui = ChessGUI.__new__(ChessGUI)
        gui.composition = SimpleNamespace(
            tree_position=2,
            move_id_to_annotations={
                1: [{"type": "square_annotation", "color": "R", "square": "e4"}],
                2: [{"type": "arrow_annotation", "color": "B", "from": "e2", "to": "e4"}],
            },
        )
        gui.annotation_squares = {}
        gui.annotation_arrows = []

        gui.update_annotations_for_tree_position()

        self.assertEqual(gui.annotation_squares, {})
        self.assertEqual(gui.annotation_arrows, [("e2", "e4", "B")])

        gui.composition.tree_position = 3
        gui.update_annotations_for_tree_position()
        self.assertEqual(gui.annotation_arrows, [])

    def test_manual_highlight_overrides_notation_square_color(self):
        gui = ChessGUI.__new__(ChessGUI)
        gui.square_colors = [[(255, 255, 255) for _ in range(8)] for _ in range(8)]
        gui.TRUE_COLORS = [[(255, 255, 255) for _ in range(8)] for _ in range(8)]
        gui.manual_highlights = set()
        square = Square.get(alg="e4")
        manual_color = (1, 2, 3)

        gui.change_square_color(square, manual_color)
        self.assertTrue(gui.has_manual_highlight(*square.coord))

        gui.change_square_color(square, manual_color)
        self.assertFalse(gui.has_manual_highlight(*square.coord))

    def test_text_wrapping_uses_font_width(self):
        font = DummyFont()
        lines = wrap_text(font, "A short title", 80)
        self.assertEqual(lines, ["A short", "title"])

    def test_literal_backslash_n_forces_text_line_break(self):
        font = DummyFont()
        lines = wrap_text(font, r"First line\nSecond line", 200)
        self.assertEqual(lines, ["First line", "Second line"])


if __name__ == "__main__":
    unittest.main()
