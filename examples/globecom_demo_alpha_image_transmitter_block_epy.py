import threading
import os
import time
import random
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
    Folder images -> RGB (W x H x 3) -> save raw bytes (.bin) -> (optional) emit full-image PDU

    - Reads images from a directory (image_dir)
    - Lets user pick one image via GTK combo box and send it
    - Optional automatic sending of a random image (not among last 3) after a timeout

    RGB format:
      - 3 channels (RGB), uint8, contiguous row-major C order
      - Dimensions provided via GRC as a list [W, H]

    GRC Parameters (all runtime-tweakable via setters):
      dims: [W, H] list
      image_dir: str   (directory containing input images)
      output_dir: str  (directory to store .bin files)
      filename: str
      overwrite: bool
      emit_pdu_after_save: bool
      window_title: str
      auto_send_random: bool
      auto_interval_s: float (seconds)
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
        dims=[255, 255],
        image_dir=".",
        output_dir=".",
        filename="frame.bin",
        overwrite=True,
        emit_pdu_after_save=False,
        window_title="Images to .bin",
        auto_send_random=False,
        auto_interval_s=5.0,
    ):
        gr.basic_block.__init__(
            self,
            name="Images to .bin",
            in_sig=None,
            out_sig=None
        )

        # params
        self.W, self.H = 255, 255
        self.set_dims(dims)
        self.image_dir = str(image_dir) if image_dir else "."
        self.output_dir = str(output_dir) if output_dir else "."
        self.filename = str(filename) if filename else "frame.bin"
        self.overwrite = bool(overwrite)
        self.emit_pdu_after_save = bool(emit_pdu_after_save)
        self.window_title = str(window_title)
        self.auto_send_random = bool(auto_send_random)
        self.auto_interval_s = float(auto_interval_s) if auto_interval_s else 5.0

        # state
        self._running = True
        self._image_paths = []
        self._recent_indices = []
        self._auto_timeout_id = None

        # ports
        self._port_out = pmt.intern("out")
        self.message_port_register_out(self._port_out)

        # scan images now
        self._scan_images()

        # UI handles
        self.window = None
        self.combo = None
        self.auto_check = None
        self.interval_spin = None
        self.status = None
        self.button = None
        self.image = None
        self.cfg = None
        self._bytes_label = None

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

    # ---------- Image loading ----------
    def _scan_images(self):
        exts = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff")
        paths = []
        try:
            files = sorted(os.listdir(self.image_dir))
            for f in files:
                full = os.path.join(self.image_dir, f)
                if os.path.isfile(full) and f.lower().endswith(exts):
                    paths.append(full)
        except Exception:
            paths = []
        self._image_paths = paths

    def _load_rgb_from_path(self, path):
        """
        Returns (rgb_np, err) for an image file, resized to (H, W) and in RGB.
        """
        try:
            img_bgr = cv2.imread(path, cv2.IMREAD_COLOR)
            if img_bgr is None:
                return None, f"Failed to load image: {path}"
            img_bgr = cv2.resize(img_bgr, (self.W, self.H), interpolation=cv2.INTER_AREA)
            img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
            img_rgb = np.ascontiguousarray(img_rgb.astype(np.uint8))
            return img_rgb, None
        except Exception as e:
            return None, f"Image error: {e}"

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
        self.window.set_default_size(520, 400)
        self.window.connect("delete-event", self._on_window_delete)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.window.add(vbox)

        title = Gtk.Label(label="<b>Folder images to .bin</b>")
        title.set_use_markup(True)
        vbox.pack_start(title, False, False, 0)

        self.cfg = Gtk.Label(label=self._cfg_text())
        self.cfg.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        self.cfg.set_max_width_chars(60)
        self.cfg.set_xalign(0.0)
        vbox.pack_start(self.cfg, False, False, 0)

        # Image selection row
        hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        lbl = Gtk.Label(label="Image:")
        lbl.set_xalign(0.0)
        hbox.pack_start(lbl, False, False, 0)

        self.combo = Gtk.ComboBoxText()
        self._reload_combo_items()
        hbox.pack_start(self.combo, True, True, 0)
        self.combo.connect("changed", self._on_combo_changed)

        reload_btn = Gtk.Button(label="Rescan folder")
        reload_btn.connect("clicked", self._on_rescan_clicked)
        hbox.pack_start(reload_btn, False, False, 0)

        vbox.pack_start(hbox, False, False, 0)

        # Send button
        self.button = Gtk.Button(label="Send selected image")
        self.button.connect("clicked", self._on_send_clicked)
        vbox.pack_start(self.button, False, False, 0)

        # Auto-send controls
        auto_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)

        self.auto_check = Gtk.CheckButton(label="Auto-send random images")
        self.auto_check.set_active(self.auto_send_random)
        self.auto_check.connect("toggled", self._on_auto_toggled)
        auto_box.pack_start(self.auto_check, False, False, 0)

        auto_box.pack_start(Gtk.Label(label="Interval [s]:"), False, False, 0)
        adj = Gtk.Adjustment(
            value=self.auto_interval_s,
            lower=0.5,
            upper=3600.0,
            step_increment=0.5,
            page_increment=1.0
        )
        self.interval_spin = Gtk.SpinButton(adjustment=adj, digits=1)
        self.interval_spin.connect("value-changed", self._on_interval_changed)
        auto_box.pack_start(self.interval_spin, False, False, 0)

        vbox.pack_start(auto_box, False, False, 0)

        # Preview
        self.image = Gtk.Image()
        frame = Gtk.Frame()
        frame.add(self.image)
        vbox.pack_start(frame, False, False, 0)

        # Status
        self.status = Gtk.Label(label="Ready")
        self.status.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        self.status.set_max_width_chars(60)
        self.status.set_xalign(0.0)
        vbox.pack_start(self.status, False, False, 0)

        info = Gtk.Label(label=self._bytes_label_text())
        info.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        info.set_max_width_chars(60)
        info.set_xalign(0.0)
        self._bytes_label = info
        vbox.pack_start(info, False, False, 0)

        self.window.show_all()

    def _reload_combo_items(self):
        if self.combo is None:
            return
        self.combo.remove_all()
        for p in self._image_paths:
            self.combo.append_text(os.path.basename(p))
        if self._image_paths:
            self.combo.set_active(0)

    def _bytes_label_text(self):
        return f"Bytes per frame: {self.W*self.H*3} (W={self.W}, H={self.H}, RGB)"

    def _cfg_text(self):
        return (
            f"dims={self.W}x{self.H}x3 | "
            f"images='{self.image_dir}' | "
            f"out='{os.path.join(self.output_dir, self.filename)}' | "
            f"emit_pdu_after_save={self.emit_pdu_after_save} | "
            f"overwrite={self.overwrite} | "
            f"auto_random={self.auto_send_random} @ {self.auto_interval_s:.1f}s"
        )

    def _update_cfg_label(self):
        if not self._running or self.cfg is None:
            return
        self.cfg.set_text(self._cfg_text())
        if self._bytes_label is not None:
            self._bytes_label.set_text(self._bytes_label_text())

    def _update_status(self, text):
        if not self._running or self.status is None:
            return
        self.status.set_text(text)

    def _set_button_sensitive(self, en):
        if not self._running or self.button is None:
            return
        self.button.set_sensitive(en)

    def _set_preview_from_rgb(self, rgb_np):
        if not self._running or self.image is None or self.window is None:
            return
        h, w, ch = rgb_np.shape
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

    # ---------- internal helpers ----------
    def _get_current_index(self):
        if self.combo is None:
            return -1
        idx = self.combo.get_active()
        if idx < 0 or idx >= len(self._image_paths):
            return -1
        return idx

    def _mark_image_used(self, idx):
        self._recent_indices.append(idx)
        if len(self._recent_indices) > 3:
            self._recent_indices = self._recent_indices[-3:]

    def _send_image_at_index(self, idx, from_auto=False):
        if idx < 0 or idx >= len(self._image_paths):
            GLib.idle_add(self._update_status, "No valid image selected")
            return

        path = self._image_paths[idx]

        def do_send():
            rgb_np, err = self._load_rgb_from_path(path)
            if rgb_np is None:
                GLib.idle_add(self._update_status, err)
                GLib.idle_add(self._set_button_sensitive, True)
                return

            GLib.idle_add(self._set_preview_from_rgb, rgb_np)
            GLib.idle_add(
                self._update_status,
                f"{'Auto' if from_auto else 'Manual'}: Converting & saving..."
            )

            image_bytes = rgb_np.tobytes(order="C")
            try:
                save_path = self._save_bytes(image_bytes)
                msg = (
                    f"{'Auto' if from_auto else 'Manual'}: "
                    f"Saved {len(image_bytes)} bytes to: {save_path}"
                )
                if self.emit_pdu_after_save:
                    self._send_full_image_pdu(image_bytes)
                    msg += " (and emitted PDU)"
                GLib.idle_add(self._update_status, msg)
                self._mark_image_used(idx)
            except Exception as e:
                GLib.idle_add(self._update_status, f"Save failed: {e}")

            GLib.idle_add(self._set_button_sensitive, True)
            GLib.idle_add(self._update_cfg_label)

        threading.Thread(target=do_send, daemon=True).start()

    # ---------- callbacks ----------
    def _on_send_clicked(self, _btn):
        GLib.idle_add(self._set_button_sensitive, False)
        GLib.idle_add(self._update_status, "Preparing to send...")
        idx = self._get_current_index()
        self._send_image_at_index(idx, from_auto=False)

    def _on_rescan_clicked(self, _btn):
        self._scan_images()
        self._reload_combo_items()
        self._update_status(f"Found {len(self._image_paths)} images in folder.")
        self._update_cfg_label()

    def _on_combo_changed(self, combo):
        idx = combo.get_active()
        if idx < 0 or idx >= len(self._image_paths):
            return
        path = self._image_paths[idx]
        rgb_np, err = self._load_rgb_from_path(path)
        if rgb_np is not None:
            self._set_preview_from_rgb(rgb_np)
            self._update_status(f"Selected: {os.path.basename(path)}")
        else:
            self._update_status(err or "Preview error")

    def _on_auto_toggled(self, btn):
        self.auto_send_random = btn.get_active()
        if self.auto_send_random:
            self._start_auto_timer()
            self._update_status("Auto-send enabled.")
        else:
            self._stop_auto_timer()
            self._update_status("Auto-send disabled.")
        self._update_cfg_label()

    def _on_interval_changed(self, spin):
        self.auto_interval_s = float(spin.get_value())
        self._update_cfg_label()
        if self.auto_send_random:
            self._stop_auto_timer()
            self._start_auto_timer()

    def _on_window_delete(self, *args):
        self.window.hide()
        try:
            self.window.destroy()
        except Exception:
            pass
        return True  # keep flowgraph alive

    # ---------- auto-timer ----------
    def _start_auto_timer(self):
        if self._auto_timeout_id is not None:
            return
        interval = max(1, int(self.auto_interval_s))

        def _cb():
            if not self._running or not self.auto_send_random:
                self._auto_timeout_id = None
                return False

            if not self._image_paths:
                self._update_status("Auto-send: no images in folder.")
                return True

            all_indices = list(range(len(self._image_paths)))
            if len(all_indices) > 3 and self._recent_indices:
                exclude = set(self._recent_indices[-3:])
                candidates = [i for i in all_indices if i not in exclude]
                if not candidates:
                    candidates = all_indices
            else:
                candidates = all_indices

            idx = random.choice(candidates)
            self._update_status("Auto-send: picking random image...")
            self._send_image_at_index(idx, from_auto=True)
            return True  # keep timer

        self._auto_timeout_id = GLib.timeout_add_seconds(interval, _cb)

    def _stop_auto_timer(self):
        if self._auto_timeout_id is not None:
            try:
                GLib.source_remove(self._auto_timeout_id)
            except Exception:
                pass
            self._auto_timeout_id = None

    # ---------- lifecycle ----------
    def start(self):
        self._running = True
        if self.auto_send_random:
            self._start_auto_timer()
        return True

    def stop(self):
        self._running = False
        self._stop_auto_timer()
        return True

    # ---------- setters (GRC) ----------
    def set_dims(self, dims_list):
        try:
            W, H = int(dims_list[0]), int(dims_list[1])
        except Exception:
            W, H = 255, 255
        self.W = max(1, W)
        self.H = max(1, H)
        GLib.idle_add(self._update_cfg_label)

    def set_image_dir(self, d: str):
        self.image_dir = str(d) if d else "."
        self._scan_images()
        GLib.idle_add(self._reload_combo_items)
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

    def set_auto_send_random(self, en: bool):
        self.auto_send_random = bool(en)
        if self.auto_check is not None:
            GLib.idle_add(self.auto_check.set_active, self.auto_send_random)
        if self.auto_send_random:
            self._start_auto_timer()
        else:
            self._stop_auto_timer()
        GLib.idle_add(self._update_cfg_label)

    def set_auto_interval_s(self, val: float):
        try:
            self.auto_interval_s = float(val)
        except Exception:
            self.auto_interval_s = 5.0
        if self.interval_spin is not None:
            GLib.idle_add(self.interval_spin.set_value, self.auto_interval_s)
        if self.auto_send_random:
            self._stop_auto_timer()
            self._start_auto_timer()
        GLib.idle_add(self._update_cfg_label)
