import collections
import time

import pmt
from gnuradio import gr

# Qt / plotting
from PyQt5 import QtCore, QtWidgets
import pyqtgraph as pg


class ber_qt_plot(gr.basic_block):
    """
    Show a live Qt window that plots instantaneous BER and running BER from ber_calculator.

    Connect: ber_calculator.out  -->  ber_qt_plot.in

    Notes:
      - Requires PyQt5 and pyqtgraph.
      - Assumes a QApplication already exists (e.g., Qt GUI flowgraph from GRC).
      - If you run in a non-Qt top block, create a QApplication before starting the flowgraph.
    """

    def __init__(self,
                 title="BER Live Plot",
                 max_points=5000,
                 update_ms=100,
                 log_y=True):
        gr.basic_block.__init__(self,
                                name="[ber_qt_plot]",
                                in_sig=None,
                                out_sig=None)

        self.message_port_register_in(pmt.intern("in"))
        self.set_msg_handler(pmt.intern("in"), self._handle_msg)

        # Buffers
        self.max_points = int(max_points)
        self.x_idx = 0
        self.x_vals = collections.deque(maxlen=self.max_points)
        self.ber_inst = collections.deque(maxlen=self.max_points)
        self.ber_run  = collections.deque(maxlen=self.max_points)

        # Build UI if we can
        self.app = QtWidgets.QApplication.instance()
        if self.app is None:
            print("[ber_qt_plot] WARNING: No QApplication found. "
                  "This block needs a Qt GUI flowgraph (or create a QApplication before run()).")
            self.window = None
            return

        self.window = _BERWindow(title=title, log_y=log_y)
        self.window.show()

        # Update timer
        self.timer = QtCore.QTimer()
        self.timer.setInterval(int(update_ms))
        self.timer.timeout.connect(self._refresh_plot)
        self.timer.start()

        print("[ber_qt_plot] Qt window started.")

    # ---- message handling ----
    def _handle_msg(self, msg):
        """
        Expects a PMT dict with keys:
          'ber_inst' (double), 'ber_running' (double)   -- from ber_calculator
        Optionally 'seq' or 'bits', etc. are ignored for plotting.
        """
        try:
            if not pmt.is_dict(msg):
                # Accept pair(dict, _), which is common pattern too
                if pmt.is_pair(msg) and pmt.is_dict(pmt.car(msg)):
                    d = pmt.car(msg)
                else:
                    return
            else:
                d = msg

            # Extract values safely
            ber_i = self._get_double(d, "ber_inst")
            ber_r = self._get_double(d, "ber_running")

            if ber_i is None or ber_r is None:
                return

            self.x_vals.append(self.x_idx)
            self.ber_inst.append(ber_i)
            self.ber_run.append(ber_r)
            self.x_idx += 1

        except Exception as e:
            print(f"[ber_qt_plot] error parsing message: {e}")

    @staticmethod
    def _get_double(d, key):
        k = pmt.intern(key)
        if not pmt.dict_has_key(d, k):
            return None
        val = pmt.dict_ref(d, k, pmt.PMT_NIL)
        if pmt.is_real(val) or pmt.is_integer(val):
            return float(pmt.to_double(val) if pmt.is_real(val) else pmt.to_long(val))
        return None

    # ---- plotting ----
    def _refresh_plot(self):
        if self.window is None:
            return
        if len(self.x_vals) == 0:
            return
        self.window.update_curves(list(self.x_vals),
                                  list(self.ber_inst),
                                  list(self.ber_run))

    def stop(self):
        try:
            if hasattr(self, "timer") and self.timer is not None:
                self.timer.stop()
            if self.window is not None:
                self.window.close()
                self.window = None
        finally:
            return super().stop()


class _BERWindow(QtWidgets.QWidget):
    def __init__(self, title="BER Live Plot", log_y=True):
        super().__init__()
        self.setWindowTitle(title)

        # Layout
        layout = QtWidgets.QVBoxLayout(self)

        # Plot widget
        self.plot = pg.PlotWidget()
        # Smoother, thicker-looking lines (global for the app)
        pg.setConfigOptions(antialias=True)

        self.plot.setLabel("bottom", "Frame #")
        self.plot.setLabel("left", "BER")
        if log_y:
            # Use a Log mode on Y via ViewBox transformation
            self.plot.setLogMode(x=False, y=True)
            self.plot.setYRange(-6, 0)  # show ~1e-8 to 1 in log10 scale
        else:
            self.plot.setYRange(0, 1.0)

        self.plot.addLegend()
        layout.addWidget(self.plot)

        # Two curves
        # in _BERWindow.__init__()
        self.curve_inst = self.plot.plot([], [], pen=pg.mkPen(color=(220, 50, 47), width=3), name="Instant BER")
        self.curve_run  = self.plot.plot([], [], pen=pg.mkPen(color=(38, 139, 210), width=3, style=QtCore.Qt.DashLine), name="Running BER")


        # Small status bar
        self.status = QtWidgets.QLabel("Waiting for data…")
        font = self.status.font()
        font.setPointSize(font.pointSize() + 1)
        self.status.setFont(font)
        layout.addWidget(self.status)

        self._last_update_t = time.time()

    def update_curves(self, x, y_inst, y_run):
        self.curve_inst.setData(x, y_inst)
        self.curve_run.setData(x, y_run)

        # Status text with latest values
        try:
            latest_i = y_inst[-1]
            latest_r = y_run[-1]
            self.status.setText(f"Latest: inst={latest_i:.3e}   running={latest_r:.3e}   frames={x[-1]+1}")
        except Exception:
            pass

        # Occasionally auto-range X
        now = time.time()
        if now - self._last_update_t > 0.5:
            self.plot.enableAutoRange(x=True, y=False)
            self._last_update_t = now
