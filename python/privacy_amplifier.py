import numpy as np
from gnuradio import gr
import pmt


def _generate_invertible_bool_matrix(size: int, rng: np.random.Generator) -> np.ndarray:
    """
    Draw random full-rank matrices over GF(2) until an invertible one is found.
    """
    if size <= 0:
        raise ValueError("matrix dimension must be positive")

    while True:
        candidate = rng.integers(0, 2, size=(size, size), dtype=np.uint8)
        try:
            _invert_bool_matrix(candidate.copy())
            return candidate
        except ValueError:
            continue


def _invert_bool_matrix(mat: np.ndarray) -> np.ndarray:
    """
    Gauss-Jordan inverse over GF(2) for a square boolean matrix.
    """
    if mat.ndim != 2 or mat.shape[0] != mat.shape[1]:
        raise ValueError("matrix must be square")

    n = mat.shape[0]
    A = (mat.astype(np.uint8) & 1)
    I = np.eye(n, dtype=np.uint8)

    for col in range(n):
        pivot = None
        for row in range(col, n):
            if A[row, col]:
                pivot = row
                break
        if pivot is None:
            raise ValueError("matrix is singular over GF(2)")
        if pivot != col:
            A[[col, pivot]] = A[[pivot, col]]
            I[[col, pivot]] = I[[pivot, col]]
        for row in range(n):
            if row != col and A[row, col]:
                A[row] ^= A[col]
                I[row] ^= I[col]
    return I


def _vec_mat_mul(vec: np.ndarray, mat: np.ndarray) -> np.ndarray:
    """
    Multiply vec (1×n) with mat (n×n) over GF(2).
    """
    prod = np.matmul(vec.astype(np.int16), mat.astype(np.int16))
    return np.mod(prod, 2).astype(np.uint8)


class PrivacyAmplificationPdu(gr.basic_block):
    """
    GF(2) privacy amplification for PDUs with separate encoder/decoder ports.

    Ports
    -----
    encoder in/out : message
        Apply the privacy amplification matrix (or zero-pad when disabled).
    decoder in/out : message
        Inverse operation, truncating back to the configured message size.

    Parameters
    ----------
    message_bits : int
        Number of information bits per chunk (defaults to 250).
    code_bits : int
        Number of bits after amplification (defaults to 300).
    enable_uhf : bool
        When False, matrices are skipped and PDUs are zero padded.
    deterministic : bool
        Use a fixed salt vector per block instance when True.
    return_salt : bool
        Attach the salt bits as metadata (key given by salt_key) on encoder output.
    salt_key : str
        Metadata key used when return_salt is enabled.
    strict_length_check : bool
        Raise when PDUs do not match the expected byte lengths (otherwise pad/truncate).
    seed : int
        Seed for the RNG used when deterministic = False.
    """

    def __init__(
        self,
        message_bits: int = 250,
        code_bits: int = 300,
        enable_uhf: bool = True,
        deterministic: bool = True,
        return_salt: bool = False,
        salt_key: str = "salt",
        strict_length_check: bool = False,
        seed: int = 0,
    ):
        gr.basic_block.__init__(
            self,
            name="Privacy Amplification (PDU)",
            in_sig=None,
            out_sig=None,
        )

        self.message_bits = max(1, int(message_bits))
        self.code_bits = max(self.message_bits, int(code_bits))
        self.message_bytes = (self.message_bits + 7) // 8
        self.code_bytes = (self.code_bits + 7) // 8
        self.enable_uhf = bool(enable_uhf)
        self.deterministic = bool(deterministic)
        self.return_salt = bool(return_salt)
        self.salt_key = str(salt_key)
        self.strict_length_check = bool(strict_length_check)
        self.seed = int(seed)

        self.k_bits = self.message_bits
        self.q_bits = self.code_bits
        self.b_bits = self.q_bits - self.k_bits
        self._rng = np.random.default_rng(self.seed)

        if self.b_bits < 0:
            raise ValueError("code_bits must be >= message_bits")

        self._deterministic_salt = (
            self._rng.integers(0, 2, size=(self.b_bits,), dtype=np.uint8)
            if self.deterministic and self.b_bits > 0
            else None
        )

        if self.enable_uhf and self.q_bits > 0:
            self._M = _generate_invertible_bool_matrix(self.q_bits, self._rng)
            self._M_inv = _invert_bool_matrix(self._M.copy())
        else:
            self._M = None
            self._M_inv = None

        # Register ports
        self._port_enc_in = pmt.intern("encoder in")
        self._port_enc_out = pmt.intern("encoder out")
        self._port_dec_in = pmt.intern("decoder in")
        self._port_dec_out = pmt.intern("decoder out")
        for port in (self._port_enc_out, self._port_dec_out):
            self.message_port_register_out(port)
        for port in (self._port_enc_in, self._port_dec_in):
            self.message_port_register_in(port)

        self.set_msg_handler(self._port_enc_in, self._handle_encode)
        self.set_msg_handler(self._port_dec_in, self._handle_decode)

    # ------------------------------------------------------------------
    # Message handlers
    # ------------------------------------------------------------------
    def _handle_encode(self, msg_pmt):
        try:
            meta, payload = self._extract_pdu(msg_pmt)
            data = self._ensure_length(payload, self.message_bytes, "encoder input")
            bits = self._bytes_to_bits(data, self.k_bits)

            if not self.enable_uhf:
                encoded_bits = self._pad_bits(bits, self.q_bits)
                salt_bits = np.zeros(self.b_bits, dtype=np.uint8) if self.return_salt else None
            else:
                encoded_bits, salt_bits = self._encode_bits(bits)

            encoded_bytes = self._bits_to_bytes(encoded_bits, self.q_bits)
            out_meta = meta
            if self.return_salt and salt_bits is not None and self.b_bits > 0:
                salt_bytes = self._bits_to_bytes(salt_bits, self.b_bits)
                out_meta = self._attach_salt(meta, salt_bytes)

            self._publish_pdu(self._port_enc_out, out_meta, encoded_bytes)
        except Exception as exc:
            self._log_error(f"encoder path dropped PDU: {exc}")

    def _handle_decode(self, msg_pmt):
        try:
            meta, payload = self._extract_pdu(msg_pmt)
            data = self._ensure_length(payload, self.code_bytes, "decoder input")
            bits = self._bytes_to_bits(data, self.q_bits)

            if not self.enable_uhf:
                decoded_bits = bits[: self.k_bits]
            else:
                decoded_bits = self._decode_bits(bits)

            decoded_bytes = self._bits_to_bytes(decoded_bits, self.k_bits)
            decoded_bytes = self._ensure_length(decoded_bytes, self.message_bytes, "decoder output")
            self._publish_pdu(self._port_dec_out, meta, decoded_bytes)
        except Exception as exc:
            self._log_error(f"decoder path dropped PDU: {exc}")

    # ------------------------------------------------------------------
    # Privacy amplification core
    # ------------------------------------------------------------------
    def _random_salt(self) -> np.ndarray:
        if self.deterministic and self._deterministic_salt is not None:
            return self._deterministic_salt.copy()
        if self.b_bits == 0:
            return np.zeros((0,), dtype=np.uint8)
        return self._rng.integers(0, 2, size=(self.b_bits,), dtype=np.uint8)

    def _encode_bits(self, message_bits: np.ndarray):
        if self._M_inv is None:
            raise RuntimeError("privacy amplification disabled but _encode_bits called")
        salt = self._random_salt()
        v = np.concatenate([message_bits, salt]) if self.b_bits else message_bits
        encoded = _vec_mat_mul(v, self._M_inv)
        return encoded, salt

    def _decode_bits(self, received_bits: np.ndarray):
        if self._M is None:
            raise RuntimeError("privacy amplification disabled but _decode_bits called")
        hashed = _vec_mat_mul(received_bits, self._M)
        return hashed[: self.k_bits]

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _extract_pdu(self, msg_pmt):
        if not pmt.is_pair(msg_pmt):
            raise ValueError("expected PDU pair")
        meta = pmt.car(msg_pmt)
        vec = pmt.cdr(msg_pmt)
        return meta, self._u8vector_to_bytes(vec)

    @staticmethod
    def _u8vector_to_bytes(vec):
        if pmt.is_u8vector(vec):
            return bytes(bytearray(pmt.u8vector_elements(vec)))
        if pmt.is_blob(vec):
            return bytes(bytearray(pmt.blob_data(vec)))
        raise ValueError("PDU payload must be a u8vector or blob")

    @staticmethod
    def _bytes_to_u8vector(data: bytes):
        try:
            arr = np.frombuffer(data, dtype=np.uint8)
            return pmt.to_pmt(arr)
        except Exception:
            return pmt.init_u8vector(len(data), data)

    def _ensure_length(self, payload: bytes, size: int, context: str) -> bytes:
        length = len(payload)
        if length == size:
            return payload
        if length < size:
            return payload + (b"\x00" * (size - length))
        if self.strict_length_check:
            raise ValueError(f"{context} expects {size} bytes but received {length}")
        self._log_warn(f"{context} truncated from {length}→{size} bytes")
        return payload[:size]

    @staticmethod
    def _bytes_to_bits(data: bytes, width_bits: int) -> np.ndarray:
        arr = np.frombuffer(data, dtype=np.uint8)
        bits = np.unpackbits(arr)
        if bits.size < width_bits:
            pad = np.zeros(width_bits - bits.size, dtype=np.uint8)
            bits = np.concatenate([bits, pad])
        elif bits.size > width_bits:
            bits = bits[:width_bits]
        return bits.astype(np.uint8)

    @staticmethod
    def _bits_to_bytes(bits: np.ndarray, width_bits: int) -> bytes:
        if bits.size < width_bits:
            bits = np.concatenate([bits, np.zeros(width_bits - bits.size, dtype=np.uint8)])
        elif bits.size > width_bits:
            bits = bits[:width_bits]
        packed = np.packbits(bits)
        needed = (width_bits + 7) // 8
        return bytes(packed[:needed])

    @staticmethod
    def _pad_bits(bits: np.ndarray, width_bits: int) -> np.ndarray:
        if bits.size == width_bits:
            return bits
        if bits.size < width_bits:
            pad = np.zeros(width_bits - bits.size, dtype=np.uint8)
            return np.concatenate([bits, pad])
        return bits[:width_bits]

    def _attach_salt(self, meta, salt_bytes: bytes):
        key = pmt.intern(self.salt_key)
        try:
            meta_dict = meta if pmt.is_dict(meta) else pmt.make_dict()
            salt_vec = self._bytes_to_u8vector(salt_bytes)
            return pmt.dict_add(meta_dict, key, salt_vec)
        except Exception:
            self._log_warn("failed to attach salt metadata; passing original meta")
            return meta

    def _publish_pdu(self, port, meta, payload: bytes):
        vec = self._bytes_to_u8vector(payload)
        self.message_port_pub(port, pmt.cons(meta, vec))

    def _log_warn(self, message: str):
        if hasattr(self, "logger") and self.logger is not None:
            self.logger.warning(message)

    def _log_error(self, message: str):
        if hasattr(self, "logger") and self.logger is not None:
            self.logger.error(message)
