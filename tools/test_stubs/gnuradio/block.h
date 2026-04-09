#pragma once

#include <memory>

namespace gr {

class basic_block
{
public:
    virtual ~basic_block() = default;
};

class block : public basic_block
{
public:
    virtual ~block() = default;
};

} // namespace gr
