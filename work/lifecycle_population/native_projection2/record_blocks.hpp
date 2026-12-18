#pragma once
#include <vector>
#include <memory>
#include <stdexcept>
namespace tlreceived {
// The logical size is published only after the synchronous specialist callback
// returns. No previous record is relocated or copied as the population grows.
template<class T, size_t N=128> class Blocks {
    using Block = std::vector<T>;
    std::vector<Block> blocks;
    size_t count=0;
    bool pending=false;
public:
    Blocks() = default;
    Blocks(const Blocks& b):blocks(b.blocks),count(b.count),pending(b.pending) { if(!blocks.empty()) blocks.back().reserve(N); }
    Blocks(Blocks&&) noexcept = default;
    Blocks& operator=(const Blocks& b) { if(this!=&b) *this=Blocks(b); return *this; }
    Blocks& operator=(Blocks&&) noexcept = default;
    size_t size() const noexcept { return count; }
    T& prepare() {
        if(pending) throw std::logic_error("uncommitted receiver record");
        if(count%N==0) {
            blocks.emplace_back();
            blocks.back().reserve(N);
        }
        auto& b=blocks.back();
        b.emplace_back();
        pending=true;
        return b.back();
    }
    void commit() {
        if(!pending) throw std::logic_error("missing receiver record");
        ++count;
        pending=false;
    }
    T& operator[](size_t i) { return blocks[i/N][i%N]; }
    const T& operator[](size_t i) const { return blocks[i/N][i%N]; }
    T& at(size_t i) { if(i>=count) throw std::out_of_range("receiver record"); return (*this)[i]; }
    const T& at(size_t i) const { if(i>=count) throw std::out_of_range("receiver record"); return (*this)[i]; }
};
}
