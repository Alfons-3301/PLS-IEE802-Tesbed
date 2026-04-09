import threading
import os
import time
import numpy as np
import cv2

from gnuradio import gr
import pmt

# GTK / GObject
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GdkPixbuf, GLib, Pango


class CamToBinFileGtk(gr.basic_block):
    """
    Camera → RGB (W×H×3) → save raw bytes (.bin) → (optional) emit full-image PDU

    - 3 channels (RGB), uint8, contiguous row-major C order
    - Dimensions provided via GRC as a list [W, H]
    - NO metadata; emits (PMT_NIL, u8vector(payload)) if enabled

    GRC Parameters (all runtime-tweakable via setters):
      camera_index: int
      dims: [W, H] list
      output_dir: str
      filename: str
      overwrite: bool
      emit_pdu_after_save: bool
      window_title: str
    """

    # ---------- shared GTK mainloop ----------
    _gtk_thread = None
    _gtk_main_running = False
    _gtk_lock = threading.Lock()

    @staticmethod
    def _ensure_gtk_main():
        with CamToBinFileGtk._gtk_lock:
            if not CamToBinFileGtk._gtk_main_running:
                CamToBinFileGtk._gtk_main_running = True
                CamToBinFileGtk._gtk_thread = threading.Thread(
                    target=CamToBinFileGtk._gtk_main, daemon=True
                )
                CamToBinFileGtk._gtk_thread.start()

    @staticmethod
    def _gtk_main():
        try:
            Gtk.main()
        except Exception:
            pass
        finally:
            CamToBinFileGtk._gtk_main_running = False

    # ----------------------------------------

    def __init__(
        self,
        camera_index=0,
        dims=[255, 255],              # [W, H] from GRC
        output_dir=".",
        filename="frame.bin",
        overwrite=True,
        emit_pdu_after_save=False,
        window_title="Capture RGB → .bin (GTK)"
    ):
        gr.basic_block.__init__(
            self,
            name="Capture RGB → .bin (GTK)",
            in_sig=None,
            out_sig=None
        )

        # params
        self.camera_index = int(camera_index)
        self.W, self.H = 255, 255
        self.set_dims(dims)
        self.output_dir = str(output_dir) if output_dir else "."
        self.filename = str(filename) if filename else "frame.bin"
        self.overwrite = bool(overwrite)
        self.emit_pdu_after_save = bool(emit_pdu_after_save)
        self.window_title = str(window_title)

        # state
        self._cap = None
        self._running = True
        self._last_preview_rgb = None

        # ports
        self._port_out = pmt.intern("out")
        self.message_port_register_out(self._port_out)

        # UI
        self._build_ui()
        CamToBinFileGtk._ensure_gtk_main()

    # ---------- PMT helpers ----------
    @staticmethod
    def _bytes_to_u8vector(b: bytes):
        try:
            import numpy as _np
            return pmt.to_pmt(_np.frombuffer(b, dtype=_np.uint8))
        except Exception:
            return pmt.init_u8vector(len(b), list(b))

    def _send_full_image_pdu(self, payload: bytes):
        vec = self._bytes_to_u8vector(payload)
        self.message_port_pub(self._port_out, pmt.cons(pmt.PMT_NIL, vec))

    # ---------- Camera ----------
    def _ensure_camera(self):
        if self._cap is None or not self._cap.isOpened():
            self._cap = cv2.VideoCapture(self.camera_index, cv2.CAP_ANY)
            if self._cap is not None:
                self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        return (self._cap is not None) and self._cap.isOpened()

    def _grab_rgb_wh(self):
        """
        Returns (rgb_np, err) where rgb_np is (H,W,3) uint8 in RGB
        """
        if not self._ensure_camera():
            return None, "Camera not available"

        ok = False
        frame_bgr = None
        for _ in range(20):
            try:
                ok, frame_bgr = self._cap.read()
            except Exception:
                ok = False
            

        if not ok or frame_bgr is None:
            return None, "Failed to capture frame"

        frame_bgr = cv2.resize(frame_bgr, (self.W, self.H), interpolation=cv2.INTER_AREA)
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        frame_rgb = np.ascontiguousarray(frame_rgb.astype(np.uint8))
        return frame_rgb, None

    # ---------- Files ----------
    def _current_path(self):
        try:
            os.makedirs(self.output_dir, exist_ok=True)
        except Exception:
            pass
        return os.path.join(self.output_dir, self.filename)

    def _pick_writable_path(self):
        path = self._current_path()
        if self.overwrite or not os.path.exists(path):
            return path
        base, ext = os.path.splitext(path)
        k = 1
        while True:
            cand = f"{base}_{k}{ext}"
            if not os.path.exists(cand):
                return cand
            k += 1

    def _save_bytes(self, b: bytes):
        path = self._pick_writable_path()
        with open(path, "wb") as f:
            f.write(b)
        return path

    # ---------- UI ----------
    def _build_ui(self):
        self.window = Gtk.Window(title=self.window_title)
        self.window.set_border_width(8)
        self.window.set_resizable(True)
        # Keep a moderate default size so HiDPI/Wayland sessions start usable.
        self.window.set_default_size(720, 600)
        self.window.connect("delete-event", self._on_window_delete)
        self.window.connect("size-allocate", self._on_resize)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.window.add(vbox)

        title = Gtk.Label(label="<b>Capture RGB → .bin</b>")
        title.set_use_markup(True)
        vbox.pack_start(title, False, False, 0)

        self.cfg = Gtk.Label(label=self._cfg_text())
        self._configure_compact_label(self.cfg)
        vbox.pack_start(self.cfg, False, False, 0)

        self.button = Gtk.Button(label="📷 Capture & Save")
        self.button.connect("clicked", self._on_capture_clicked)
        vbox.pack_start(self.button, False, False, 0)

        # Preview
        self.preview_scroll = Gtk.ScrolledWindow()
        self.preview_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.image = Gtk.Image()
        frame = Gtk.Frame()
        self.preview_scroll.add(self.image)
        frame.add(self.preview_scroll)
        vbox.pack_start(frame, True, True, 0)

        # Status
        self.status = Gtk.Label(label="Ready")
        self._configure_compact_label(self.status)
        vbox.pack_start(self.status, False, False, 0)

        info = Gtk.Label(label=self._bytes_label_text())
        self._bytes_label = info
        vbox.pack_start(info, False, False, 0)

        self.window.show_all()

    def _configure_compact_label(self, label):
        # Prevent long status/path strings from pinning a large minimum window width.
        label.set_xalign(0.0)
        label.set_halign(Gtk.Align.FILL)
        label.set_hexpand(True)
        label.set_single_line_mode(True)
        label.set_ellipsize(Pango.EllipsizeMode.MIDDLE)

    def _bytes_label_text(self):
        return f"Bytes per frame: {self.W*self.H*3} (W={self.W}, H={self.H}, RGB)"

    def _cfg_text(self):
        return (
            f"cam={self.camera_index} | dims={self.W}×{self.H}×3 | "
            f"out='{os.path.join(self.output_dir, self.filename)}' | "
            f"emit_pdu_after_save={self.emit_pdu_after_save} | overwrite={self.overwrite}"
        )

    def _update_cfg_label(self):
        if not self._running: return
        self.cfg.set_text(self._cfg_text())
        self._bytes_label.set_text(self._bytes_label_text())

    def _update_status(self, text):
        if not self._running: return
        self.status.set_text(text)

    def _set_button_sensitive(self, en):
        if not self._running: return
        self.button.set_sensitive(en)

    def _set_preview_from_rgb(self, rgb_np):
        if not self._running:
            return
        self._last_preview_rgb = rgb_np
        h, w, ch = rgb_np.shape
        pixbuf = GdkPixbuf.Pixbuf.new_from_data(
            rgb_np.tobytes(order="C"),
            GdkPixbuf.Colorspace.RGB,
            False, 8, w, h, w * ch
        )
        pixbuf = self._scale_if_needed(pixbuf)
        self.image.set_from_pixbuf(pixbuf)

    def _scale_if_needed(self, pixbuf):
        alloc = self.preview_scroll.get_allocation()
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


    # ---------- callbacks ----------
    def _on_capture_clicked(self, _btn):
        GLib.idle_add(self._set_button_sensitive, False)
        GLib.idle_add(self._update_status, "Capturing…")

        def do_capture_and_save():
            rgb_np, err = self._grab_rgb_wh()
            if rgb_np is None:
                GLib.idle_add(self._update_status, f"Camera error: {err}")
                GLib.idle_add(self._set_button_sensitive, True)
                return

            GLib.idle_add(self._set_preview_from_rgb, rgb_np)
            GLib.idle_add(self._update_status, "Converting & saving…")

            image_bytes = rgb_np.tobytes(order="C")
            try:
                path = self._save_bytes(image_bytes)
                msg = f"Saved {len(image_bytes)} bytes to: {path}"
                if self.emit_pdu_after_save:
                    self._send_full_image_pdu(image_bytes)
                    msg += " (and emitted PDU)"
                GLib.idle_add(self._update_status, msg)
            except Exception as e:
                GLib.idle_add(self._update_status, f"Save failed: {e}")

            GLib.idle_add(self._set_button_sensitive, True)
            GLib.idle_add(self._update_cfg_label)

        threading.Thread(target=do_capture_and_save, daemon=True).start()

    def _on_resize(self, *_args):
        if self._running and self._last_preview_rgb is not None:
            self._set_preview_from_rgb(self._last_preview_rgb)

    def _on_window_delete(self, *args):
        self.window.hide()
        try:
            #self.window.exit()
            self.window.destroy()

        except:
            pass
        return True  # keep flowgraph alive

    # ---------- lifecycle ----------
    def start(self):
        self._running = True
        return True

    def stop(self):
        self._running = False
        try:
            if self._cap is not None:
                self._cap.release()
        except Exception:
            pass
        return True

    # ---------- setters (GRC) ----------
    def set_camera_index(self, idx: int):
        idx = int(idx)
        if idx == self.camera_index: return
        self.camera_index = idx
        try:
            if self._cap is not None:
                self._cap.release()
        except Exception:
            pass
        self._cap = None
        GLib.idle_add(self._update_status, f"Switched to camera {idx}. Ready.")
        GLib.idle_add(self._update_cfg_label)

    def set_dims(self, dims_list):
        try:
            W, H = int(dims_list[0]), int(dims_list[1])
        except Exception:
            W, H = 255, 255
        self.W = max(1, W)
        self.H = max(1, H)
        GLib.idle_add(self._update_cfg_label)

    def set_output_dir(self, d: str):
        self.output_dir = str(d) if d else "."
        GLib.idle_add(self._update_cfg_label)

    def set_filename(self, name: str):
        self.filename = str(name) if name else "frame.bin"
        GLib.idle_add(self._update_cfg_label)

    def set_overwrite(self, en: bool):
        self.overwrite = bool(en)
        GLib.idle_add(self._update_cfg_label)

    def set_emit_pdu_after_save(self, en: bool):
        self.emit_pdu_after_save = bool(en)
        GLib.idle_add(self._update_cfg_label)
