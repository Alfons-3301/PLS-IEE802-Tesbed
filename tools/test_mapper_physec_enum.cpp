#include <type_traits>

#include "mapper.h"

using gr::ieee802_11::Encoding;
using gr::ieee802_11::PHYSEC_QAM16_1_32;
using gr::ieee802_11::QAM64_3_4;
using gr::ieee802_11::mapper;

int main()
{
    static_assert(static_cast<int>(PHYSEC_QAM16_1_32) == 8,
                  "PHYSEC encoding enum value mismatch");
    static_assert(static_cast<int>(QAM64_3_4) == 7,
                  "Existing enum values should remain stable");
    static_assert(std::is_same<decltype(&mapper::make),
                               mapper::sptr (*)(Encoding, bool)>::value,
                  "mapper::make signature changed unexpectedly");
    return 0;
}
