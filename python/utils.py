
def encoding_to_parameters(encoding):

    encodings = [
        {"bpsc": 1, "cbps":  48, "dbps":  24},
        {"bpsc": 1, "cbps":  48, "dbps":  36},
        {"bpsc": 2, "cbps":  96, "dbps":  48},
        {"bpsc": 2, "cbps":  96, "dbps":  72},
        {"bpsc": 4, "cbps": 192, "dbps":  96},
        {"bpsc": 4, "cbps": 192, "dbps": 144},
        {"bpsc": 6, "cbps": 288, "dbps": 192},
        {"bpsc": 6, "cbps": 288, "dbps": 216},
        {"bpsc": 4, "cbps": 192, "dbps":   6},
        ]

    enc = encodings[encoding]

    return enc["bpsc"], enc["cbps"], enc["dbps"]


def payload_to_symbols(payload, encoding):

    if encoding == 8:
        protected_bits = 240
        num_poly = 20
        tail_input = 5
        encoded_protected_bits = (protected_bits + tail_input) * num_poly
        tail_bits = 6
        payload_bits = payload * 8
        raw_bits = encoded_protected_bits + payload_bits + tail_bits
        pad_bits = (192 - (raw_bits % 192)) % 192
        data_symbols = (raw_bits + pad_bits) / 192
        return int(data_symbols + 5)

    bpsc, cbps, dbps = encoding_to_parameters(encoding)

    # 24 header + 4 crc + payload
    data_byte = 24 + 4 + payload
    symbols = int(round((16 + data_byte * 8 + 6) / float(dbps) + 0.5))

    return symbols + 5


def mac_payload_to_payload(payload):
    return payload - 28


def payload_to_mac_payload(payload):
    return payload + 28


def payload_to_samples(payload, encoding):
    if encoding == 8:
        return payload_to_symbols(payload, encoding) * 80 + 1

    return payload_to_symbols(payload, encoding) * 80 + 1


def symbols_to_payload(symbols, encoding):

    if encoding == 8:
        protected_bits = 240
        num_poly = 20
        tail_input = 5
        encoded_protected_bits = (protected_bits + tail_input) * num_poly
        tail_bits = 6
        total_bits = (symbols - 5) * 192
        payload_bits = -1
        for pad_bits in range(0, 192):
            candidate = total_bits - encoded_protected_bits - tail_bits - pad_bits
            if candidate >= 0 and candidate % 8 == 0:
                payload_bits = candidate
                break
        if payload_bits < 0:
            raise ValueError("unable to invert PHYSEC symbol count")

        return payload_bits // 8

    bpsc, cbps, dbps = encoding_to_parameters(encoding)


    bytes = (((symbols - 5) * dbps) - 16 - 6) / 8

    assert(bytes > 28)

    return bytes - 24 - 4
