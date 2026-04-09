import os
import threading
import time
import numpy as np

from gnuradio import gr
import pmt  # not used, but standard in embedded blocks

# GTK / GObject
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GdkPixbuf, GLib, Pango


class RawRgb255ViewerGtk(gr.basic_block):
    """
    RAW RGB Viewer (GTK)
    --------------------
    Reads a binary file containing raw RGB bytes and displays the first
    255x255x3 bytes as an image. Extra bytes are ignored; if the file has
    fewer than required bytes, the remainder is zero-padded (black).

    Parameters
    ----------
    file_path : str
        Path to the raw RGB file to display.
    refresh_interval_ms : int
        How often to check for changes and refresh the display (>= 10 ms).
    fit_to_window : bool
        Scale to fit the window while preserving aspect ratio.

    Notes
    -----
    - Expected layout: row-major, interleaved RGB, uint8, width=255, height=255.
    - Bytes required: 195,075. More bytes are ignored, fewer -> padded with 0x00.
    """

    # Shared GTK main management
    _gtk_thread = None
    _gtk_main_running = False
    _gtk_lock = threading.Lock()

    def __init__(self,
                 file_path="",
                 refresh_interval_ms=200,
                 fit_to_window=True,
                 window_title="RAW 255x255x3 RGB Viewer (GTK)"):
        gr.basic_block.__init__(self,
                                name="RAW 255x255x3 RGB Viewer (GTK)",
                                in_sig=None, out_sig=None)

        # Parameters
        self.file_path = str(file_path or "")
        self.refresh_ms = max(10, int(refresh_interval_ms))
        self.fit_to_window = bool(fit_to_window)
        self.window_title = str(window_title)

        # Constants
        self.W, self.H, self.CH = 256, 256, 3
        self.NBYTES = self.W * self.H * self.CH

        # State
        self._running = True
        self._timer_id = None
        self._last_mtime = None
        self._last_size = None
        self._last_frame = None  # numpy array HxWx3 uint8

        # Build UI + ensure GTK loop, start timer
        self._build_ui()
        self._ensure_gtk_main()
        self._arm_timer()

    # ---------- GTK UI ----------
    def _build_ui(self):
        self.window = Gtk.Window(title=self.window_title)
        self.window.set_border_width(6)
        self.window.set_default_size(640, 480)
        self.window.connect("delete-event", self._on_window_delete)
        self.window.connect("size-allocate", self._on_resize)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.window.add(vbox)

        self.status = Gtk.Label(label=self._status_text("Ready"))
        self.status.set_use_markup(True)
        self.status.set_xalign(0.0)
        self.status.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        self.status.set_max_width_chars(80)
        vbox.pack_start(self.status, False, False, 0)

        self.scrolled = Gtk.ScrolledWindow()
        self.scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        vbox.pack_start(self.scrolled, True, True, 0)

        self.image = Gtk.Image()
        self.scrolled.add(self.image)

        cfg = Gtk.Label(
            label=f"Refresh: {self.refresh_ms} ms | Fit-to-window: {self.fit_to_window}"
        )
        cfg.set_xalign(0.0)
        cfg.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        cfg.set_max_width_chars(80)
        vbox.pack_start(cfg, False, False, 0)

        self.window.show_all()
        GLib.idle_add(self._refresh_once)

    def _status_text(self, text):
        path = self.file_path if self.file_path else "(no file)"
        return f"<b>File:</b> {path} | {text}"

    # ---------- GTK main management ----------
    def _ensure_gtk_main(self):
        with self._gtk_lock:
            if not RawRgb255ViewerGtk._gtk_main_running:
                RawRgb255ViewerGtk._gtk_main_running = True
                RawRgb255ViewerGtk._gtk_thread = threading.Thread(
                    target=self._gtk_main, daemon=True
                )
                RawRgb255ViewerGtk._gtk_thread.start()

    @staticmethod
    def _gtk_main():
        try:
            Gtk.main()
        except Exception:
            pass
        finally:
            RawRgb255ViewerGtk._gtk_main_running = False

    # ---------- Timer ----------
    def _arm_timer(self):
        if self._timer_id is not None:
            GLib.source_remove(self._timer_id)
            self._timer_id = None
        self._timer_id = GLib.timeout_add(self.refresh_ms, self._on_timeout)

    def _on_timeout(self):
        if not self._running:
            return False
        self._refresh_once()
        return True

    # ---------- File -> frame ----------
    def _refresh_once(self):
        path = self.file_path
        if not path:
            self._update_status("No file path set")
            return

        try:
            st = os.stat(path)
        except Exception as e:
            self._update_status(f"Missing/unreadable: {e}")
            return

        # Only reload if mtime or size changed (handles append-in-place too)
        if self._last_mtime == st.st_mtime and self._last_size == st.st_size:
            return

        try:
            with open(path, "rb") as f:
                data = f.read(self.NBYTES)
        except Exception as e:
            self._update_status(f"Read error: {e}")
            return

        read_len = len(data)
        extra_info = ""
        if read_len < self.NBYTES:
            data = data + b"\x00" * (self.NBYTES - read_len)
            extra_info = f" (padded {self.NBYTES - read_len}B)"
        elif st.st_size > self.NBYTES:
            extra_info = f" (+{st.st_size - self.NBYTES}B ignored)"

        # Convert to numpy HxWx3 uint8
        arr = np.frombuffer(data, dtype=np.uint8, count=self.NBYTES)
        arr = arr.reshape((self.H, self.W, self.CH))

        self._last_mtime = st.st_mtime
        self._last_size = st.st_size
        self._last_frame = arr

        self._render_frame(arr)

        self._update_status(
            f"Updated at {time.strftime('%H:%M:%S')} -- used {read_len}B{extra_info}"
        )

    def _render_frame(self, rgb_np):
        h, w, ch = rgb_np.shape
        assert (w, h, ch) == (self.W, self.H, self.CH)
        pixbuf = GdkPixbuf.Pixbuf.new_from_data(
            rgb_np.tobytes(order="C"),
            GdkPixbuf.Colorspace.RGB,
            False, 8, w, h, w * ch
        )

        alloc = self.window.get_allocation()

        if alloc.width > 0 and alloc.height > 0:
            scale = min(alloc.width * 0.7 / w, alloc.height * 0.7 / h)
            scaled_w = max(1, int(w * scale))
            scaled_h = max(1, int(h * scale))
            if scaled_w != w or scaled_h != h:
                pixbuf = pixbuf.scale_simple(
                    scaled_w, scaled_h, GdkPixbuf.InterpType.BILINEAR
                )
        self.image.set_from_pixbuf(pixbuf)

    def _scale_if_needed(self, pixbuf):
        alloc = self.scrolled.get_allocation()
        avail_w = max(1, alloc.width - 12)
        avail_h = max(1, alloc.height - 12)
        w = pixbuf.get_width()
        h = pixbuf.get_height()
        if w <= avail_w and h <= avail_h:
            return pixbuf
        scale = min(avail_w / float(w), avail_h / float(h))
        new_w = max(1, int(w * scale))
        new_h = max(1, int(h * scale))
        return pixbuf.scale_simple(new_w, new_h, GdkPixbuf.InterpType.BILINEAR)

    # ---------- UI helpers ----------
    def _update_status(self, msg):
        GLib.idle_add(self.status.set_markup, self._status_text(msg))

    def _on_window_delete(self, *args):
        self.window.hide()
        return True

    def _on_resize(self, *args):
        if self.fit_to_window and self._last_frame is not None:
            self._render_frame(self._last_frame)

    # ---------- GNU Radio lifecycle ----------
    def start(self):
        self._running = True
        return True

    def stop(self):
        self._running = False
        try:
            if self._timer_id is not None:
                GLib.source_remove(self._timer_id)
        except Exception:
            pass
        return True

    # ---------- Runtime setters ----------
    def set_file_path(self, path: str):
        self.file_path = str(path or "")
        self._last_mtime = None
        self._last_size = None
        self._update_status("Path changed; awaiting refresh...")

    def set_refresh_interval_ms(self, ms: int):
        ms = int(ms)
        if ms < 10:
            ms = 10
        self.refresh_ms = ms
        self._arm_timer()
        self._update_status(f"Refresh interval set to {ms} ms")

    def set_fit_to_window(self, en: bool):
        self.fit_to_window = bool(en)
        if self._last_frame is not None:
            self._render_frame(self._last_frame)
