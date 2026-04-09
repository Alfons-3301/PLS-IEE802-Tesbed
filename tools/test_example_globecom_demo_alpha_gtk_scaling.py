#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def assert_not_contains(text: str, needle: str, context: str) -> None:
    if needle in text:
        raise AssertionError(f"unexpected '{needle}' still present in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]

    capture = (repo_root / "examples" / "globecom_demo_alpha_image_capture_block_epy_0.py").read_text()
    transmit = (repo_root / "examples" / "globecom_demo_alpha_image_transmitter_block_epy.py").read_text()
    viewer = (repo_root / "examples" / "globecom_demo_alpha_image_viewer_epy_0.py").read_text()
    flowgraph_py = (repo_root / "examples" / "globecom_demo_alpha.py").read_text()
    flowgraph_grc = (repo_root / "examples" / "globecom_demo_alpha.grc").read_text()

    for text, context in [
        (capture, "globecom_demo_alpha_image_capture_block_epy_0.py"),
        (transmit, "globecom_demo_alpha_image_transmitter_block_epy.py"),
    ]:
        assert_contains(text, 'self.window.connect("size-allocate", self._on_resize)', context)
        assert_contains(text, "self.preview_scroll = Gtk.ScrolledWindow()", context)
        assert_contains(text, "pixbuf = self._scale_if_needed(pixbuf)", context)
        assert_contains(text, "def _scale_if_needed(self, pixbuf):", context)
        assert_contains(text, "if w <= avail_w and h <= avail_h:", context)
        assert_contains(text, "def _configure_compact_label(self, label):", context)
        assert_contains(text, "label.set_ellipsize(Pango.EllipsizeMode.MIDDLE)", context)
        assert_not_contains(text, "alloc.width*0.7 / w", context)
        assert_not_contains(text, "alloc.width * 0.7 / w", context)

    assert_contains(viewer, 'self.window.set_resizable(True)', "globecom_demo_alpha_image_viewer_epy_0.py")
    assert_contains(
        viewer,
        "disp = self._scale_if_needed(pixbuf) if self.fit_to_window else pixbuf",
        "globecom_demo_alpha_image_viewer_epy_0.py",
    )
    assert_contains(viewer, "def _scale_if_needed(self, pixbuf):", "globecom_demo_alpha_image_viewer_epy_0.py")
    assert_contains(viewer, "def _configure_compact_label(self, label):", "globecom_demo_alpha_image_viewer_epy_0.py")
    assert_contains(viewer, "label.set_ellipsize(Pango.EllipsizeMode.MIDDLE)", "globecom_demo_alpha_image_viewer_epy_0.py")
    assert_not_contains(viewer, "alloc.width*0.7 / w", "globecom_demo_alpha_image_viewer_epy_0.py")

    assert_contains(flowgraph_py, "RawRgb255ViewerGtk(", "globecom_demo_alpha.py")
    assert_contains(flowgraph_grc, "self.preview_scroll = Gtk.ScrolledWindow()", "globecom_demo_alpha.grc")
    assert_contains(flowgraph_grc, "label.set_ellipsize(Pango.EllipsizeMode.MIDDLE)", "globecom_demo_alpha.grc")

    print("test_example_globecom_demo_alpha_gtk_scaling: all checks passed")


if __name__ == "__main__":
    main()
