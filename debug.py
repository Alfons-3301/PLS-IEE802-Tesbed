import glob, os

def read_bits(path):
    bits = []
    with open(path, 'rb') as f:
        for byte in f.read():
            for b in range(8):
                bits.append((byte >> b) & 1)
    return bits

# Compare the protected bits before/after the FEC
for m_path in sorted(glob.glob('/tmp/physec_mapper_protected_*.bin')):
    idx = m_path.split('_')[-1].split('.')[0]
    d_path = f'/tmp/physec_decoder_decoded_{idx}.bin'
    if not os.path.exists(d_path):
        print(f'missing decoded file for frame {idx}')
        continue
    tx = read_bits(m_path)
    rx = read_bits(d_path)
    mism = sum(a ^ b for a, b in zip(tx, rx))
    print(f'frame {idx}: protected bits len tx={len(tx)} rx={len(rx)} mismatches={mism}')

# Compare the convolutional codewords themselves
for m_path in sorted(glob.glob('/tmp/physec_mapper_encoded_*.bin')):
    idx = m_path.split('_')[-1].split('.')[0]
    d_path = f'/tmp/physec_decoder_encoded_{idx}.bin'
    if not os.path.exists(d_path):
        print(f'missing decoder encoded file for frame {idx}')
        continue
    with open(m_path, 'rb') as f: tx = f.read()
    with open(d_path, 'rb') as f: rx = f.read()
    length = min(len(tx), len(rx))
    diff_bytes = sum(tx[i] != rx[i] for i in range(length))
    print(f'frame {idx}: encoded bytes len tx={len(tx)} rx={len(rx)} differing bytes={diff_bytes}')

print(sorted(glob.glob('/tmp/physec_mapper_protected_*.bin')))