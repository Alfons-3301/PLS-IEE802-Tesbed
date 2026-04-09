import os
import pmt
from gnuradio import gr


class ber_calculator(gr.basic_block):
    """
    Compute BER of the payload after a fixed-length header.
    Defaults assume IEEE 802.11 MAC header (24 bytes) and a payload of ASCII 'f' (0x66) repeated.
    Works with the connections made in physec_wifi_tx.grc.
    """

    def __init__(self,
                 filename="/tmp/ber_dump.txt",
                 header_len=24,
                 fcs_len=0,
                 log_hex=False):
        gr.basic_block.__init__(self,
                                name="[ber_calculator]",
                                in_sig=None,
                                out_sig=None)

        self._filename = os.path.expanduser(filename)
        self._fh = open(self._filename, "w", encoding="utf-8")
        self._header_len = int(header_len)
        self._fcs_len = int(fcs_len)
        self._expected = 0x66 #& 0xFF
        self._log_hex = bool(log_hex)

        # Running totals
        self._total_bits = 0
        self._total_errs = 0
        self._frames = 0

        print(f"[ber_calculator] logging to {self._filename}")
        print(f"[ber_calculator] header_len={self._header_len}, fcs_len={self._fcs_len}, expected_byte=0x{self._expected:02x}")

        # Ports
        self.message_port_register_in(pmt.intern("in"))
        self.message_port_register_out(pmt.intern("out"))  # emits per-frame BER as a PMT dict
        self.set_msg_handler(pmt.intern("in"), self._handle_pdu)

    # -------- helpers --------
    @staticmethod
    def _popcount8(x):
        # Avoid depending on Python version for int.bit_count()
        x &= 0xFF
        # classic HAKMEM popcount for 8 bits
        x = x - ((x >> 1) & 0x55)
        x = (x & 0x33) + ((x >> 2) & 0x33)
        return (((x + (x >> 4)) & 0x0F) * 0x01) & 0xFF

    @staticmethod
    def _bytes_from_pmt_blob_or_u8vector(obj):
        if pmt.is_u8vector(obj):
            return bytes(bytearray(pmt.u8vector_elements(obj)))
        if pmt.is_blob(obj):
            # pmt.blob_elements returns (buf, len)
            buf, _ = pmt.blob_elements(obj)
            return bytes(bytearray(buf))
        return None

    # -------- core --------
    def _handle_pdu(self, msg):
        if not pmt.is_pair(msg):
            return
        meta = pmt.car(msg)
        cdr = pmt.cdr(msg)

        data = self._bytes_from_pmt_blob_or_u8vector(cdr)
        if data is None:
            return
        if len(data) < self._header_len:
            return

        # Parse seq/frag if present in standard 802.11 header (bytes 22..23)
        seq = frag = None
        if len(data) >= 24:
            seq_ctrl = int.from_bytes(data[22:24], byteorder="little")
            frag = seq_ctrl & 0x0F
            seq = seq_ctrl >> 4

        # Slice payload (after header, excluding optional FCS)
        end_idx = len(data) - self._fcs_len if self._fcs_len > 0 else len(data)
        if end_idx <= self._header_len:
            return
        payload = data[self._header_len:end_idx]

        # Compare against expected byte pattern (0x66)
        errs = 0
        exp = self._expected
        for b in payload:
            errs += self._popcount8(b ^ exp)

        bits = len(payload) * 8
        if bits == 0:
            return

        self._frames += 1
        self._total_bits += bits
        self._total_errs += errs

        ber_inst = errs / bits
        ber_running = self._total_errs / self._total_bits

        # Log
        meta_str = pmt.write_string(meta)
        line_hdr = f"seq={seq} frag={frag} payload_bytes={len(payload)} bits={bits} errs={errs} BER={ber_inst:.6g} running_BER={ber_running:.6g} meta={meta_str}\n"
        self._fh.write(line_hdr)
        if self._log_hex:
            self._fh.write(" ".join(f"{b:02x}" for b in payload) + "\n")
        self._fh.write("\n")
        self._fh.flush()

        print(f"[ber_calculator] frame#{self._frames} seq={seq} frag={frag} errs={errs}/{bits} BER={ber_inst:.6g} running={ber_running:.6g}")

        # Emit per-frame stats as a PMT dict on 'out'
        d = pmt.make_dict()
        d = pmt.dict_add(d, pmt.intern("seq"), pmt.from_long(seq if seq is not None else -1))
        d = pmt.dict_add(d, pmt.intern("frag"), pmt.from_long(frag if frag is not None else -1))
        d = pmt.dict_add(d, pmt.intern("payload_bytes"), pmt.from_long(len(payload)))
        d = pmt.dict_add(d, pmt.intern("bit_errors"), pmt.from_long(errs))
        d = pmt.dict_add(d, pmt.intern("bits"), pmt.from_long(bits))
        d = pmt.dict_add(d, pmt.intern("ber_inst"), pmt.from_double(ber_inst))
        d = pmt.dict_add(d, pmt.intern("ber_running"), pmt.from_double(ber_running))
        self.message_port_pub(pmt.intern("out"), d)

    def stop(self):
        try:
            self._fh.close()
            print(f"[ber_calculator] closed {self._filename}")
        finally:
            return super().stop()
