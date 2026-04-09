import os
import time
import threading
import numpy as np

from gnuradio import gr
import pmt


class FileReceiverPdu(gr.basic_block):
    """
    FileReceiverPdu

    Receives PDUs containing raw bytes and writes them into a file of a known size.
    The block behaves like a simple file sink driven by message PDUs, with a
    small state machine and an inactivity timeout.

    States
    ------
    WAITING:
        - No active file transmission.
        - On first received PDU:
            * Opens the output file (overwrite / truncate).
            * Enters WRITING, starts counting bytes.

    WRITING:
        - Appends incoming PDU bytes to the file.
        - Stops and finalizes when:
            * Exactly `file_size_bytes` bytes have been written, OR
            * No PDU has been received for `timeout_ms` after the last PDU.

        - After finalization, the block returns to WAITING. The next PDU starts
          a new transmission and overwrites the file.

    Notes
    -----
    - Only bytes up to `file_size_bytes` are written. Any excess bytes beyond
      the expected file size *from the same transmission* are ignored.
    - On timeout, the file may be shorter than `file_size_bytes`; no padding
      is added.
    - Input PDUs must have payload as u8vector (or be bare u8vector); metadata
      is ignored.

    Parameters (for GRC)
    --------------------
    output_path : str
        Path to the file to write (directories are created if needed).
    file_size_bytes : int
        Total expected file size in bytes.
    timeout_ms : float
        Timeout in milliseconds since the last received PDU while in WRITING
        state. If <= 0, timeout is disabled.
    debug : bool
        If True, prints debug information to stdout.
    """

    STATE_WAITING = 0
    STATE_WRITING = 1

    def __init__(
        self,
        output_path="received.bin",
        file_size_bytes=1024,
        timeout_ms=2000.0,
        debug=False,
    ):
        gr.basic_block.__init__(
            self,
            name="File Receiver (PDU → file)",
            in_sig=None,
            out_sig=None,
        )

        # Parameters
        self.output_path = str(output_path)
        self.expected_size = max(1, int(file_size_bytes))
        self.timeout_sec = max(0.0, float(timeout_ms) / 1000.0)
        self.debug = bool(debug)

        # State
        self.state = self.STATE_WAITING
        self._file = None
        self._written = 0
        self._last_pdu_time = 0.0

        # Control & stats
        self._lock = threading.Lock()
        self._running = False
        self._watchdog_thread = None
        self._transfers_completed = 0
        self._transfers_timed_out = 0

        # Message port
        self._p_in = pmt.intern("in")
        self.message_port_register_in(self._p_in)
        self.set_msg_handler(self._p_in, self._on_msg)

    # ---------- Debug helpers ----------

    def _dbg(self, *args):
        if self.debug:
            print("[FileReceiverPdu]", *args)

    # ---------- PMT helpers ----------

    @staticmethod
    def _pmt_to_bytes(msg):
        """
        Accepts (meta, vec) or vec and returns a Python bytes object or None.
        """
        vec = pmt.cdr(msg) if pmt.is_pair(msg) else msg
        if pmt.is_u8vector(vec):
            try:
                arr = pmt.to_python(vec)
                if isinstance(arr, np.ndarray) and arr.dtype == np.uint8:
                    return arr.tobytes(order="C")
            except Exception:
                pass
            return bytes(bytearray(pmt.u8vector_elements(vec)))
        return None

    # ---------- File helpers ----------

    def _ensure_dir(self):
        d = os.path.dirname(self.output_path)
        if d:
            os.makedirs(d, exist_ok=True)

    def _open_new_file(self):
        self._ensure_dir()
        if self._file is not None:
            try:
                self._file.close()
            except Exception:
                pass
        self._file = open(self.output_path, "wb")
        self._written = 0
        self._dbg(f"Opened file '{self.output_path}' for new transmission.")

    def _close_file(self):
        if self._file is not None:
            try:
                self._file.flush()
                self._file.close()
            except Exception:
                pass
            self._dbg(
                f"Closed file '{self.output_path}' (written={self._written}/{self.expected_size} bytes)."
            )
        self._file = None

    def _finalize_file(self, reason="completed"):
        """
        Finalize current file transfer and return to WAITING state.
        """
        if self.state != self.STATE_WRITING:
            return

        if reason == "completed":
            self._transfers_completed += 1
            self._dbg(
                f"File transfer COMPLETED: {self._written}/{self.expected_size} bytes (reason={reason})."
            )
        else:
            self._transfers_timed_out += 1
            self._dbg(
                f"File transfer FINALIZED: {self._written}/{self.expected_size} bytes (reason={reason})."
            )

        self._close_file()
        self.state = self.STATE_WAITING
        self._written = 0

    # ---------- Watchdog (timeout thread) ----------

    def _watchdog_loop(self):
        self._dbg("Watchdog started.")
        while self._running:
            time.sleep(0.1)
            if self.timeout_sec <= 0:
                continue
            with self._lock:
                if self.state == self.STATE_WRITING and self._last_pdu_time > 0:
                    elapsed = time.time() - self._last_pdu_time
                    if elapsed > self.timeout_sec:
                        self._dbg(
                            f"Timeout: {elapsed:.3f}s since last PDU (limit={self.timeout_sec:.3f}s)."
                        )
                        self._finalize_file(reason="timeout")
        self._dbg("Watchdog stopped.")

    # ---------- Message handler ----------

    def _on_msg(self, msg):
        data = self._pmt_to_bytes(msg)
        if data is None:
            self._dbg("Received non-u8vector PDU, ignoring.")
            return

        if len(data) == 0:
            self._dbg("Received empty PDU, ignoring.")
            return

        with self._lock:
            now = time.time()
            if self.state == self.STATE_WAITING:
                # Start a new transmission
                self._open_new_file()
                self.state = self.STATE_WRITING
                self._last_pdu_time = now
                self._dbg(
                    f"Starting new transmission, expected_size={self.expected_size} bytes."
                )

            elif self.state == self.STATE_WRITING:
                # Update last-PDU timestamp
                self._last_pdu_time = now

            # At this point, state should be WRITING; if not, bail.
            if self.state != self.STATE_WRITING or self._file is None:
                self._dbg("Internal state error: WRITING expected but not set.")
                return

            remaining = self.expected_size - self._written
            if remaining <= 0:
                # We already have enough bytes; ignore extras from this transmission.
                self._dbg(
                    f"Ignoring {len(data)} extra bytes (file already complete)."
                )
                return

            # Write only as many bytes as needed to reach expected_size
            chunk = data[:remaining]
            self._file.write(chunk)
            self._written += len(chunk)
            self._dbg(
                f"Wrote {len(chunk)} bytes (total={self._written}/{self.expected_size})."
            )

            # If we've reached expected size, finalize
            if self._written >= self.expected_size:
                self._finalize_file(reason="completed")

    # ---------- Lifecycle ----------

    def start(self):
        self._dbg("start()")
        self._running = True
        # spawn watchdog thread
        self._watchdog_thread = threading.Thread(
            target=self._watchdog_loop, daemon=True
        )
        self._watchdog_thread.start()
        return True

    def stop(self):
        self._dbg("stop()")
        self._running = False
        try:
            if self._watchdog_thread is not None:
                self._watchdog_thread.join(timeout=1.0)
        except Exception:
            pass
        with self._lock:
            # finalize any open file (timeout reason if incomplete)
            if self.state == self.STATE_WRITING:
                reason = (
                    "completed" if self._written >= self.expected_size else "stop()"
                )
                self._finalize_file(reason=reason)
        self._dbg(
            f"stats: transfers_completed={self._transfers_completed}, "
            f"transfers_timed_out={self._transfers_timed_out}"
        )
        return True

    # ---------- Setters for GRC ----------

    def set_output_path(self, path: str):
        with self._lock:
            self.output_path = str(path) if path else "received.bin"
            self._dbg(f"set_output_path -> '{self.output_path}'")

    def set_file_size_bytes(self, n: int):
        with self._lock:
            n = int(n)
            if n <= 0:
                self._dbg(f"set_file_size_bytes ignored (invalid {n})")
                retu
