#include <cstdint>
#include <type_traits>
#include <vector>

#include "physec_decode_mac.h"
#include "physec_frame_equalizer.h"
#include "physec_length_tag_rewriter.h"
#include "physec_mac_debug.h"
#include "physec_mac.h"
#include "physec_mapper.h"

using gr::ieee802_11::physec_decode_mac;
using gr::ieee802_11::physec_frame_equalizer;
using gr::ieee802_11::physec_length_tag_rewriter;
using gr::ieee802_11::physec_mac_debug;
using gr::ieee802_11::physec_mac;
using gr::ieee802_11::physec_mapper;

int main()
{
    using decode_make_sig = physec_decode_mac::sptr (*)(bool, bool, bool);
    using frame_eq_make_sig = physec_frame_equalizer::sptr (*)(
        gr::ieee802_11::Equalizer, double, double, bool, bool, bool);
    using len_rewriter_make_sig = physec_length_tag_rewriter::sptr (*)(bool);
    using mapper_make_sig = physec_mapper::sptr (*)(bool);
    using mac_debug_make_sig = physec_mac_debug::sptr (*)(
        std::vector<uint8_t>, std::vector<uint8_t>, std::vector<uint8_t>);
    using mac_make_sig = physec_mac::sptr (*)(
        std::vector<uint8_t>, std::vector<uint8_t>, std::vector<uint8_t>);

    static_assert(std::is_same<decltype(&physec_decode_mac::make), decode_make_sig>::value,
                  "physec_decode_mac::make signature mismatch");
    static_assert(std::is_same<decltype(&physec_frame_equalizer::make), frame_eq_make_sig>::value,
                  "physec_frame_equalizer::make signature mismatch");
    static_assert(
        std::is_same<decltype(&physec_length_tag_rewriter::make), len_rewriter_make_sig>::value,
        "physec_length_tag_rewriter::make signature mismatch");
    static_assert(std::is_same<decltype(&physec_mapper::make), mapper_make_sig>::value,
                  "physec_mapper::make signature mismatch");
    static_assert(std::is_same<decltype(&physec_mac_debug::make), mac_debug_make_sig>::value,
                  "physec_mac_debug::make signature mismatch");
    static_assert(std::is_same<decltype(&physec_mac::make), mac_make_sig>::value,
                  "physec_mac::make signature mismatch");

    static_assert(std::is_base_of<gr::block, physec_decode_mac>::value,
                  "physec_decode_mac must derive from gr::block");
    static_assert(std::is_base_of<gr::block, physec_frame_equalizer>::value,
                  "physec_frame_equalizer must derive from gr::block");
    static_assert(std::is_base_of<gr::sync_block, physec_length_tag_rewriter>::value,
                  "physec_length_tag_rewriter must derive from gr::sync_block");
    static_assert(std::is_base_of<gr::block, physec_mapper>::value,
                  "physec_mapper must derive from gr::block");
    static_assert(std::is_base_of<gr::block, physec_mac_debug>::value,
                  "physec_mac_debug must derive from gr::block");
    static_assert(std::is_base_of<gr::block, physec_mac>::value,
                  "physec_mac must derive from gr::block");

    return 0;
}
