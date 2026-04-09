/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

#include <ieee802_11/physec_mac.h>

#include <gnuradio/block_detail.h>
#include <gnuradio/io_signature.h>

#include "utils.h"

#if defined(__APPLE__)
#include <architecture/byte_order.h>
#define htole16(x) OSSwapHostToLittleInt16(x)
#elif defined(_WIN32)
#define htole16(x) (x)
#else
#include <endian.h>
#endif

#include <boost/crc.hpp>
#include <cstring>
#include <iostream>
#include <stdexcept>

using namespace gr::ieee802_11;

namespace {

constexpr int HEADER_BYTES = 24;
constexpr int CRC_BYTES = 4;

} // namespace

class physec_mac_impl : public physec_mac
{
public:
    physec_mac_impl(std::vector<uint8_t> src_mac,
                    std::vector<uint8_t> dst_mac,
                    std::vector<uint8_t> bss_mac)
        : block("physec_mac",
                gr::io_signature::make(0, 0, 0),
                gr::io_signature::make(0, 0, 0)),
          d_seq_nr(0)
    {

        message_port_register_out(pmt::mp("phy out"));
        message_port_register_out(pmt::mp("app out"));

        message_port_register_in(pmt::mp("app in"));
        set_msg_handler(
            pmt::mp("app in"), boost::bind(&physec_mac_impl::app_in, this, boost::placeholders::_1));

        message_port_register_in(pmt::mp("phy in"));
        set_msg_handler(
            pmt::mp("phy in"), boost::bind(&physec_mac_impl::phy_in, this, boost::placeholders::_1));

        if (!check_mac(src_mac) || !check_mac(dst_mac) || !check_mac(bss_mac)) {
            throw std::invalid_argument("wrong mac address size");
        }

        for (int i = 0; i < 6; i++) {
            d_src_mac[i] = src_mac[i];
            d_dst_mac[i] = dst_mac[i];
            d_bss_mac[i] = bss_mac[i];
        }
    }

    void phy_in(pmt::pmt_t msg)
    {
        if (!pmt::is_blob(pmt::cdr(msg))) {
            throw std::runtime_error("PMT must be blob");
        }

        pmt::pmt_t blob(pmt::cdr(msg));
        const char* mpdu = reinterpret_cast<const char*>(pmt::blob_data(blob));
        pmt::pmt_t msdu =
            pmt::make_blob(mpdu + HEADER_BYTES, pmt::blob_length(blob) - HEADER_BYTES);

        message_port_pub(pmt::mp("app out"), pmt::cons(pmt::car(msg), msdu));
    }

    void app_in(pmt::pmt_t msg)
    {

        size_t msg_len = 0;
        const char* msdu = nullptr;
        std::string str;

        if (pmt::is_symbol(msg)) {
            str = pmt::symbol_to_string(msg);
            msg_len = str.length();
            msdu = str.data();
        } else if (pmt::is_pair(msg)) {
            msg_len = pmt::blob_length(pmt::cdr(msg));
            msdu = reinterpret_cast<const char*>(pmt::blob_data(pmt::cdr(msg)));
        } else {
            throw std::invalid_argument("MAC expects PDUs or strings");
        }

        if (msg_len > MAX_PAYLOAD_SIZE) {
            throw std::invalid_argument("Frame too large (> 1500)");
        }

        int psdu_length = 0;
        generate_mac_data_frame(msdu, msg_len, &psdu_length);

        pmt::pmt_t dict = pmt::make_dict();
        dict = pmt::dict_add(dict, pmt::mp("crc_included"), pmt::PMT_T);

        pmt::pmt_t mac = pmt::make_blob(d_psdu, psdu_length);

        message_port_pub(pmt::mp("phy out"), pmt::cons(dict, mac));
    }

    void generate_mac_data_frame(const char* msdu, int msdu_size, int* psdu_size)
    {

        mac_header header;
        header.frame_control = 0x0008;
        header.duration = 0x0000;

        for (int i = 0; i < 6; i++) {
            header.addr1[i] = d_dst_mac[i];
            header.addr2[i] = d_src_mac[i];
            header.addr3[i] = d_bss_mac[i];
        }

        header.seq_nr = 0;
        for (int i = 0; i < 12; i++) {
            if (d_seq_nr & (1 << i)) {
                header.seq_nr |= (1 << (i + 4));
            }
        }
        header.seq_nr = htole16(header.seq_nr);
        d_seq_nr++;

        *psdu_size = HEADER_BYTES + CRC_BYTES + msdu_size;

        std::memcpy(d_psdu, &header, HEADER_BYTES);

        boost::crc_32_type result;
        result.process_bytes(d_psdu, HEADER_BYTES);
        const uint32_t header_crc = result.checksum();
        std::memcpy(d_psdu + HEADER_BYTES, &header_crc, CRC_BYTES);

        if (msdu_size > 0) {
            std::memcpy(d_psdu + HEADER_BYTES + CRC_BYTES, msdu, msdu_size);
        }
    }

    bool check_mac(const std::vector<uint8_t>& mac)
    {
        return mac.size() == 6;
    }

private:
    uint16_t d_seq_nr;
    uint8_t d_src_mac[6];
    uint8_t d_dst_mac[6];
    uint8_t d_bss_mac[6];
    uint8_t d_psdu[MAX_PSDU_SIZE];
};

physec_mac::sptr physec_mac::make(std::vector<uint8_t> src_mac,
                                  std::vector<uint8_t> dst_mac,
                                  std::vector<uint8_t> bss_mac)
{
    return gnuradio::get_initial_sptr(new physec_mac_impl(src_mac, dst_mac, bss_mac));
}
