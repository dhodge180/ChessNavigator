import unittest

from djhchess.mychess import TempChessPosition
from ChessNavigator import generate_fen_path, wrap_text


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
