/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

#include "physec_length_tag_rewriter_impl.h"

#include "physec_utils.h"
#include "utils.h"

#include <gnuradio/io_signature.h>

#include <map>

namespace gr {
namespace ieee802_11 {

physec_length_tag_rewriter::sptr physec_length_tag_rewriter::make(bool debug)
{
    return gnuradio::make_block_sptr<physec_length_tag_rewriter_impl>(debug);
}

physec_length_tag_rewriter_impl::physec_length_tag_rewriter_impl(bool debug)
    : gr::sync_block("physec_length_tag_rewriter",
                     gr::io_signature::make(1, 1, sizeof(gr_complex)),
                     gr::io_signature::make(1, 1, sizeof(gr_complex))),
      d_debug(debug),
      d_key_packet_len(pmt::string_to_symbol("packet_len")),
      d_key_psdu_len(pmt::mp("psdu_len")),
      d_key_encoding(pmt::mp("encoding"))
{
    set_tag_propagation_policy(TPP_DONT);
}

int physec_length_tag_rewriter_impl::work(int noutput_items,
                                          gr_vector_const_void_star& input_items,
                                          gr_vector_void_star& output_items)
{
    const auto* in = static_cast<const gr_complex*>(input_items[0]);
    auto* out = static_cast<gr_complex*>(output_items[0]);

    std::memcpy(out, in, sizeof(gr_complex) * noutput_items);

    const uint64_t nread = nitems_read(0);
    const uint64_t nwrite = nitems_written(0);

    std::vector<tag_t> tags;
    get_tags_in_range(tags, 0, nread, nread + noutput_items);

    if (d_debug && !tags.empty()) {
        std::cout << "[physec_len] window nread=" << nread << " nwrite=" << nwrite
                  << " tags=" << tags.size() << std::endl;
        for (const auto& tag : tags) {
            const auto key_str = pmt::write_string(tag.key);
            std::cout << "  rel_offset=" << (tag.offset - nread) << " key=" << key_str
                      << " value=" << pmt::write_string(tag.value) << std::endl;
        }
    }

    struct frame_info {
        uint64_t offset = 0;
        bool have_psdu = false;
        bool have_encoding = false;
        bool have_packet = false;
        long psdu_len = 0;
        long packet_len = 0;
        gr::ieee802_11::Encoding encoding = gr::ieee802_11::Encoding::BPSK_1_2;
        std::vector<tag_t> passthrough;
    };

    std::map<uint64_t, frame_info> frames;

    for (const auto& tag : tags) {
        const uint64_t rel = tag.offset - nread;
        auto& info = frames[rel];
        info.offset = rel;

        if (pmt::eq(tag.key, d_key_psdu_len)) {
            info.have_psdu = true;
            const long raw_len = static_cast<long>(pmt::to_long(tag.value));
            info.psdu_len = physec::clamp_psdu_length(raw_len);
            gr::tag_t sanitized_tag = tag;
            sanitized_tag.value = pmt::from_long(info.psdu_len);
            info.passthrough.push_back(sanitized_tag);
            if (info.psdu_len != raw_len && d_debug) {
                std::cout << "[physec_len] truncating psdu_len tag " << raw_len
                          << " to MAX_PSDU_SIZE=" << MAX_PSDU_SIZE
                          << " at offset=" << info.offset << std::endl;
            }
            continue;
        } else if (pmt::eq(tag.key, d_key_encoding)) {
            info.have_encoding = true;
            info.encoding = static_cast<gr::ieee802_11::Encoding>(pmt::to_long(tag.value));
        } else if (pmt::eq(tag.key, d_key_packet_len)) {
            info.have_packet = true;
            info.packet_len = static_cast<long>(pmt::to_long(tag.value));
            continue; // skip storing, we'll add rewritten tag later.
        }

        info.passthrough.push_back(tag);
    }

    for (const auto& kv : frames) {
        const auto& info = kv.second;
        const uint64_t absolute = nwrite + info.offset;

        for (const auto& tag : info.passthrough) {
            add_item_tag(0, absolute, tag.key, tag.value, tag.srcid);
        }

        if (!(info.have_psdu && info.have_encoding)) {
            if (d_debug && info.have_packet) {
                std::cout << "[physec_len] dropping header packet_len=" << info.packet_len
                          << " at offset=" << info.offset << " (no PSDU metadata)" << std::endl;
            }
            continue;
        }

        long packet_len = info.have_packet ? info.packet_len : 0;

        if (info.encoding == gr::ieee802_11::PHYSEC_QAM16_1_32) {
            const int sanitized_psdu = physec::clamp_psdu_length(info.psdu_len);
            if (sanitized_psdu <= 0) {
                if (d_debug) {
                    std::cout << "[physec_len] skipping frame with invalid psdu_len="
                              << info.psdu_len << " offset=" << info.offset << std::endl;
                }
                continue;
            }
            const auto layout = physec::compute_layout(sanitized_psdu);
            const long total_symbols = static_cast<long>(layout.n_sym + HEADER_SYMBOLS);
            packet_len = total_symbols * DATA_CARRIERS;
            if (d_debug) {
                std::cout << "[physec_len] rewrite packet_len -> " << packet_len
                          << " (layout n_sym=" << layout.n_sym << " pad_bits=" << layout.pad_bits
                          << " total_encoded_bits=" << layout.total_encoded_bits << ")"
                          << " psdu_len=" << sanitized_psdu << " offset=" << info.offset
                          << std::endl;
            }
        } else if (!info.have_packet) {
            // nothing to forward
            continue;
        }

        add_item_tag(0, absolute, d_key_packet_len, pmt::from_long(packet_len), alias_pmt());
    }

    return noutput_items;
}

} // namespace ieee802_11
} // namespace gr
