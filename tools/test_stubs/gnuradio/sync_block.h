#pragma once

#include "block.h"

namespace gr {

class sync_block : public block
{
public:
    virtual ~sync_block() = default;
};

} // namespace gr
