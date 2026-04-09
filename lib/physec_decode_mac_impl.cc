/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

#include <ieee802_11/physec_decode_mac.h>

#include "physec_utils.h"
#include "utils.h"

#include <boost/crc.hpp>
#include <gnuradio/io_signature.h>

#include <algorithm>
#include <cstring>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

using namespace gr::ieee802_11;

namespace {

constexpr int HEADER_BYTES   = 24;
constexpr int CRC_BYTES      = 4;
constexpr int DATA_CARRIERS  = 48;

inline bool supported_encoding(Encoding e) { return e == PHYSEC_QAM16_1_32; }

} // namespace

class physec_decode_mac_impl : public physec_decode_mac
{
public:
    physec_decode_mac_impl(bool log, bool debug, bool drop_bad_crc)
        : block("physec_decode_mac",
                gr::io_signature::make(1, 1, DATA_CARRIERS),
                gr::io_signature::make(0, 0, 0)),
          d_log(log),
          d_debug(debug),
          d_drop_bad_crc(drop_bad_crc),
          d_ofdm(PHYSEC_QAM16_1_32),
          d_frame(d_ofdm, 0),
          d_frame_complete(true),
          d_drop_remaining(0)
    {
        message_port_register_out(pmt::mp("out"));
    }

    int general_work(int,
                     gr_vector_int& ninput_items,
                     gr_vector_const_void_star& input_items,
                     gr_vector_void_star&) override
    {
        const uint8_t* in = static_cast<const uint8_t*>(input_items[0]);
        int i = 0;

        std::vector<gr::tag_t> tags;
        const uint64_t nread = this->nitems_read(0);

        while (i < ninput_items[0]) {
            tags.clear();

            // If we're dropping a previously-declared frame, skip symbols quickly.
            if (d_drop_remaining > 0) {
                const int available = ninput_items[0] - i;
                const int drop_now = std::min(available, d_drop_remaining);
                i += drop_now;
                in += drop_now * DATA_CARRIERS;
                d_drop_remaining -= drop_now;
                continue;
            }

            // Check if any tags are present at the current absolute item.
            get_tags_in_range(tags, 0, nread + i, nread + i + 1);

            if (!tags.empty()) {
                // Build meta dict from tags at this offset
                pmt::pmt_t new_meta = pmt::make_dict();
                for (const auto& tag : tags) {
                    new_meta = pmt::dict_add(new_meta, tag.key, tag.value);
                }

                // Extract SIGNAL length and encoding from meta
                const int len_data_raw = static_cast<int>(pmt::to_uint64(
                    pmt::dict_ref(new_meta, pmt::mp("frame bytes"), pmt::from_uint64(MAX_PSDU_SIZE + 1))));
                int len_data = physec::clamp_psdu_length(len_data_raw);
                if (len_data != len_data_raw && d_debug) {
                    dout << "PHYSEC decoder: truncated PSDU length " << len_data_raw
                         << " to MAX_PSDU_SIZE=" << MAX_PSDU_SIZE << std::endl;
                }
                const Encoding encoding = static_cast<Encoding>(pmt::to_uint64(
                    pmt::dict_ref(new_meta, pmt::mp("encoding"), pmt::from_uint64(0))));

                if (len_data <= 0) {
                    dout << "PHYSEC decoder: empty frame metadata -- skipping" << std::endl;
                    d_frame_complete = true;
                    copied = 0;
                    schedule_drop(new_meta, "empty metadata");
                    continue;
                }

                // --- Sanity check: packet_len (→ symbol count × 48) must not exceed L-SIG capacity ---
                {
                    const int pkt_syms_unclamped = symbols_from_packet_len_unclamped(new_meta);
                    if (pkt_syms_unclamped > 0) {
                        const long carriers_from_pkt = static_cast<long>(pkt_syms_unclamped) * DATA_CARRIERS;
                        const long bits_capacity     = static_cast<long>(len_data + HEADER_BYTES + CRC_BYTES) * 8L;
                        if (carriers_from_pkt > bits_capacity) {
                            dout << "PHYSEC decoder: malformed frame (packet_len carriers exceed L-SIG capacity) -- dropping"
                                 << std::endl;
                            d_frame_complete = true;
                            copied = 0;
                            schedule_drop(new_meta, "sanity check failed");
                            continue;
                        }
                    }
                }
                // ----------------------------------------------------------------------------------------

                if (!supported_encoding(encoding)) {
                    dout << "PHYSEC decoder: unsupported encoding " << static_cast<int>(encoding)
                         << " -- dropping frame" << std::endl;
                    try {
                        ofdm_param drop_ofdm(encoding);
                        const frame_param drop_frame(drop_ofdm, len_data);
                        const int drop_symbols = std::min(std::max(drop_frame.n_sym, 1), MAX_SYM);
                        d_drop_remaining = drop_symbols;
                    } catch (...) {
                        d_drop_remaining = derive_drop_symbols(new_meta);
                    }
                    d_frame_complete = true;
                    copied = 0;
                    if (d_drop_remaining <= 0) {
                        d_drop_remaining = derive_drop_symbols(new_meta);
                    }
                    continue;
                }

                if (!d_frame_complete) {
                    dout << "Warning: starting new frame before completing last frame" << std::endl;
                    dout << "Already copied " << copied << " out of " << d_frame.n_sym
                         << " symbols of last frame" << std::endl;
                }

                if (!activate_frame(new_meta, encoding, len_data)) {
                    schedule_drop(new_meta, "activate_frame rejected");
                    continue;
                }
            }

            // If no active frame yet, keep scanning/consuming until we reach one.
            if (d_frame_complete) {
                ++i;
                in += DATA_CARRIERS;
                continue;
            }

            // Active frame: collect symbols
            if (copied < d_frame.n_sym) {
                std::memcpy(d_rx_symbols + (copied * DATA_CARRIERS), in, DATA_CARRIERS);
                ++copied;
                in += DATA_CARRIERS;
                ++i;

                if (copied == d_frame.n_sym) {
                    decode();
                    d_frame_complete = true;
                    copied = 0;
                }
                continue;
            } else {
                // shouldn't happen, but advance to avoid stalling
                in += DATA_CARRIERS;
                ++i;
                continue;
            }
        }

        consume(0, i);
        return 0;
    }

private:
    // Initialize frame from SIGNAL (L-SIG length) and PHYSEC layout
    bool activate_frame(const pmt::pmt_t& meta, Encoding encoding, int len_data)
    {
        d_meta   = meta;
        d_ofdm   = ofdm_param(encoding);
        d_frame  = frame_param(d_ofdm, len_data);
        d_layout = physec::compute_layout(len_data);

        // Override standard frame fields with PHYSEC layout
        d_frame.n_sym          = d_layout.n_sym;
        d_frame.n_pad          = d_layout.pad_bits;
        d_frame.n_encoded_bits = d_layout.total_encoded_bits;
        d_frame.n_data_bits    = d_layout.total_original_bits;

        if (d_frame.n_sym > MAX_SYM || d_frame.psdu_size > MAX_PSDU_SIZE) {
            dout << "PHYSEC decoder: frame too large, dropping" << std::endl;
            dout << "PHYSEC decoder: frame too large, d_frame.n_sym:" << d_frame.n_sym << ">" << MAX_SYM << std::endl;
            dout << "PHYSEC decoder: frame too large, d_frame.psdu_size" << d_frame.psdu_size << ">" << MAX_PSDU_SIZE << std::endl;
            
            d_frame_complete = true;
            copied = 0;
            return false;
        }

        d_frame_complete = false;
        copied = 0;
        return true;
    }

    void schedule_drop(const pmt::pmt_t& meta, const char* /*reason*/)
    {
        int drop = derive_drop_symbols(meta);
        if (drop <= 0) drop = MAX_SYM;
        d_frame_complete = true;
        copied = 0;
        d_drop_remaining = drop;
    }

    // Convert packet_len back to symbols (ceil(packet_len / 48)), no clamping.
    int symbols_from_packet_len_unclamped(const pmt::pmt_t& meta) const
    {
        static const pmt::pmt_t key_packet_len = pmt::string_to_symbol("packet_len");
        if (pmt::is_dict(meta) && pmt::dict_has_key(meta, key_packet_len)) {
            pmt::pmt_t value = pmt::dict_ref(meta, key_packet_len, pmt::from_long(0));
            long packet_len = pmt::to_long(value);
            if (packet_len > 0) {
                long symbols = (packet_len + DATA_CARRIERS - 1) / DATA_CARRIERS;
                if (symbols <= 0) symbols = 1;
                return static_cast<int>(symbols);
            }
        }
        return 0;
    }

    // Default drop length when we can only rely on packet_len
    int derive_drop_symbols(const pmt::pmt_t& meta) const
    {
        static const pmt::pmt_t key_packet_len = pmt::string_to_symbol("packet_len");
        if (pmt::is_dict(meta) && pmt::dict_has_key(meta, key_packet_len)) {
            pmt::pmt_t value = pmt::dict_ref(meta, key_packet_len, pmt::from_long(0));
            long packet_len = pmt::to_long(value);
            if (packet_len > 0) {
                long symbols = (packet_len + DATA_CARRIERS - 1) / DATA_CARRIERS;
                if (symbols <= 0) symbols = 1;
                if (symbols > MAX_SYM) symbols = MAX_SYM;
                return static_cast<int>(symbols);
            }
        }
        return MAX_SYM;
    }

    void decode()
    {
        const int bits_per_symbol = d_ofdm.n_bpsc;

        for (int i = 0; i < d_frame.n_sym * DATA_CARRIERS; i++) {
            for (int k = 0; k < bits_per_symbol; k++) {
                d_rx_bits[i * bits_per_symbol + k] =
                    !!(d_rx_symbols[i] & (1 << k));
            }
        }

        deinterleave();
        reconstruct_bits();
        descramble(d_decoded_bits.data());
        handle_output();
    }

    void deinterleave()
    {
        frame_param frame(d_ofdm, d_frame.psdu_size);
        frame.n_sym          = d_frame.n_sym;
        frame.n_pad          = d_frame.n_pad;
        frame.n_encoded_bits = d_frame.n_encoded_bits;
        frame.n_data_bits    = d_frame.n_data_bits;

        interleave(reinterpret_cast<const char*>(d_rx_bits),
                   reinterpret_cast<char*>(d_deinterleaved_bits),
                   frame,
                   d_ofdm,
                   true);
    }

    void reconstruct_bits()
    {
        d_decoded_bits.assign(d_frame.n_data_bits, 0);

        // First the convolutionally protected part
        std::vector<char> encoded_protected(static_cast<size_t>(d_layout.encoded_protected_bits));
        std::copy(d_deinterleaved_bits,
                  d_deinterleaved_bits + encoded_protected.size(),
                  encoded_protected.begin());

        std::vector<char> decoded_protected =
            physec::conv_decode(encoded_protected,
                                static_cast<size_t>(d_layout.protected_data_bits));

        for (size_t i = 0; i < decoded_protected.size(); ++i) {
            d_decoded_bits[i] = decoded_protected[i];
        }

        // Then the remaining unprotected tail bits (directly from interleaver)
        size_t encoded_index = static_cast<size_t>(d_layout.encoded_protected_bits);
        for (size_t bit_index = static_cast<size_t>(d_layout.protected_data_bits);
             bit_index < d_decoded_bits.size();
             ++bit_index) {
            d_decoded_bits[bit_index] = d_deinterleaved_bits[encoded_index++];
        }

        if (encoded_index != static_cast<size_t>(d_frame.n_encoded_bits)) {
            throw std::runtime_error("PHYSEC decoder: bit accounting mismatch");
        }
    }

    void descramble(uint8_t* decoded_bits)
    {
        std::memset(out_bytes, 0, d_frame.psdu_size + 2);

        int state = 0;
        for (int i = 0; i < 7; i++) {
            if (decoded_bits[i]) {
                state |= 1 << (6 - i);
            }
        }
        out_bytes[0] = state;

        int feedback = 0;
        int bit = 0;

        for (int i = 7; i < d_frame.psdu_size * 8 + 16; i++) {
            feedback = ((state & 64) ? 1 : 0) ^ ((state & 8) ? 1 : 0);
            bit = feedback ^ (decoded_bits[i] & 0x1);
            out_bytes[i / 8] |= static_cast<uint8_t>(bit << (i % 8));
            state = ((state << 1) & 0x7e) | feedback;
        }
    }

    void handle_output()
    {
        const uint8_t* mac = out_bytes + 2;
        const int psdu_size = d_frame.psdu_size;

        if (psdu_size < HEADER_BYTES + CRC_BYTES) {
            dout << "PHYSEC decoder: PSDU too small" << std::endl;
            return;
        }

        // Header CRC (compute over header, compare to 4 bytes following header)
        uint32_t received_header_crc = 0;
        std::memcpy(&received_header_crc, mac + HEADER_BYTES, CRC_BYTES);

        const int header_bytes = std::min(psdu_size - CRC_BYTES, HEADER_BYTES);
        boost::crc_32_type result;
        result.process_bytes(mac, header_bytes);

        const uint32_t computed_crc = result.checksum();
        const bool crc_ok = (computed_crc == received_header_crc);
        if (!crc_ok) {
            dout << "PHYSEC decoder: header CRC mismatch"
                 << (d_drop_bad_crc ? " -- dropping frame" : " -- forwarding anyway")
                 << std::endl;
            d_meta = pmt::dict_add(d_meta, pmt::mp("physec_crc_header_only"), pmt::PMT_F);
            if (d_drop_bad_crc) {
                return;
            }
        } else {
            d_meta = pmt::dict_add(d_meta, pmt::mp("physec_crc_header_only"), pmt::PMT_T);
        }

        // Build MPDU: MAC header + payload (header CRC stripped)
        const int payload_bytes = psdu_size - HEADER_BYTES - CRC_BYTES;
        std::vector<uint8_t> mpdu(static_cast<size_t>(psdu_size - CRC_BYTES));
        std::memcpy(mpdu.data(), mac, HEADER_BYTES);
        if (payload_bytes > 0) {
            std::memcpy(mpdu.data() + HEADER_BYTES,
                        mac + HEADER_BYTES + CRC_BYTES,
                        payload_bytes);
        }

        pmt::pmt_t blob = pmt::make_blob(mpdu.data(), mpdu.size());
        message_port_pub(pmt::mp("out"), pmt::cons(d_meta, blob));
    }

private:
    // flags / config
    bool d_log;
    bool d_debug;
    bool d_drop_bad_crc;

    // meta for current frame
    pmt::pmt_t   d_meta;

    // PHY/OFDM params and layout computed from SIGNAL (frame bytes)
    frame_param  d_frame;
    ofdm_param   d_ofdm;
    physec::layout d_layout;

    // working buffers
    uint8_t d_rx_symbols[DATA_CARRIERS * MAX_SYM];
    uint8_t d_rx_bits[MAX_ENCODED_BITS];
    uint8_t d_deinterleaved_bits[MAX_ENCODED_BITS];
    std::vector<uint8_t> d_decoded_bits;
    uint8_t out_bytes[MAX_PSDU_SIZE + 2];

    // state
    int  copied = 0;
    bool d_frame_complete;
    int  d_drop_remaining;
};

physec_decode_mac::sptr physec_decode_mac::make(bool log, bool debug, bool drop_bad_crc)
{
    return gnuradio::get_initial_sptr(new physec_decode_mac_impl(log, debug, drop_bad_crc));
}
