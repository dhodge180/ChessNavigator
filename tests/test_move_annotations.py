import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pygame
from djhchess.mychess import TempChessPosition
from djhchess.square import Square
from ChessNavigator import ChessGUI, ClickResult, generate_fen_path, wrap_text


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
        gui.manual_arrows = []
        gui.pending_manual_arrow_index = None
        gui.arrow_drawing_start = None
        gui.arrow_preview_end = None

        gui.update_annotations_for_tree_position()

        self.assertEqual(gui.annotation_squares, {})
        self.assertEqual(gui.annotation_arrows, [("e2", "e4", "B")])
        self.assertEqual(gui.manual_arrows, [])

        gui.composition.tree_position = 3
        gui.update_annotations_for_tree_position()
        self.assertEqual(gui.annotation_arrows, [])

    def test_shift_drag_draws_arrow_and_next_number_recolors_it(self):
        gui = ChessGUI.__new__(ChessGUI)
        start = Square.get(alg="e2")
        end = Square.get(alg="e4")
        gui.arrow_drawing_start = None
        gui.arrow_preview_end = None
        gui.pending_manual_arrow_index = None
        gui.manual_arrows = []
        gui.identify_click_target = lambda _pos: ClickResult("board", start)

        with patch("ChessNavigator.pygame.key.get_mods", return_value=pygame.KMOD_SHIFT):
            gui.handle_mouse_down((100, 100), button=1)

        self.assertIs(gui.arrow_drawing_start, start)
        gui.get_square_under_mouse = lambda _pos: end
        gui.handle_mouse_up((200, 200), button=1)
        self.assertEqual(gui.manual_arrows, [("e2", "e4", "R")])
        self.assertEqual(gui.pending_manual_arrow_index, 0)

        self.assertTrue(gui.recolor_pending_manual_arrow(pygame.K_3))
        self.assertEqual(gui.manual_arrows, [("e2", "e4", "G")])
        self.assertFalse(gui.recolor_pending_manual_arrow(pygame.K_2))

    def test_unmodified_left_drag_still_starts_piece_drag(self):
        gui = ChessGUI.__new__(ChessGUI)
        square = Square.get(alg="e2")
        gui.dragging_piece = None
        gui.dragging_square = None
        gui.piece_source = None
        gui.pieces = {"piece": "image"}
        gui.position = SimpleNamespace(get_piece=lambda _square: "piece")
        gui.identify_click_target = lambda _pos: ClickResult("board", square)

        with patch("ChessNavigator.pygame.key.get_mods", return_value=0):
            gui.handle_mouse_down((100, 100), button=1)

        self.assertEqual(gui.dragging_piece, "image")
        self.assertIs(gui.dragging_square, square)

    def test_manual_arrow_cancelled_when_released_off_board(self):
        gui = ChessGUI.__new__(ChessGUI)
        gui.arrow_drawing_start = Square.get(alg="e2")
        gui.arrow_preview_end = Square.get(alg="e3")
        gui.manual_arrows = []
        gui.pending_manual_arrow_index = None
        gui.get_square_under_mouse = lambda _pos: None

        gui.handle_mouse_up((-1, -1), button=1)

        self.assertEqual(gui.manual_arrows, [])
        self.assertIsNone(gui.arrow_drawing_start)
        self.assertIsNone(gui.arrow_preview_end)

    def test_arrow_drawn_with_black_outline(self):
        gui = ChessGUI.__new__(ChessGUI)
        gui.screen = object()
        color = (240, 128, 128)

        with patch("ChessNavigator.pygame.draw.line") as draw_line, \
                patch("ChessNavigator.pygame.draw.polygon") as draw_polygon:
            gui.draw_arrow("e2", "e4", color)

        self.assertEqual(draw_line.call_args_list[0].args[1], (0, 0, 0))
        self.assertEqual(draw_line.call_args_list[1].args[1], color)
        self.assertEqual(draw_polygon.call_args_list[0].args[1], color)
        self.assertEqual(draw_polygon.call_args_list[1].args[1], (0, 0, 0))
        self.assertEqual(draw_polygon.call_args_list[1].kwargs["width"], 2)

    def test_zero_clears_notation_highlight_for_square(self):
        gui = ChessGUI.__new__(ChessGUI)
        gui.annotation_squares = {"e4": "R", "d5": "G"}

        gui.clear_annotation_square(Square.get(alg="e4"))

        self.assertEqual(gui.annotation_squares, {"d5": "G"})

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
