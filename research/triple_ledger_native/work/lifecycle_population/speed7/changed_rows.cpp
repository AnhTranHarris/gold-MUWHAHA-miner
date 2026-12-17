// Exact bytewise range detection; no floating point, model or label arithmetic.
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <algorithm>
extern "C" std::int64_t tl_changed_runs(const std::uint8_t* oldp,const std::uint8_t* newp,
        std::size_t rows,std::size_t rowbytes,std::size_t newstride,std::int64_t* runs,std::size_t capacity) {
    if (!rowbytes || newstride<rowbytes || (!oldp && rows) || (!newp && rows) || !runs) return -1;
    std::size_t count=0;
    constexpr std::size_t block=256;
    for(std::size_t base=0;base<rows;){
        const std::size_t end=base+std::min(block,rows-base);
        if(newstride==rowbytes && std::memcmp(oldp+base*rowbytes,newp+base*rowbytes,(end-base)*rowbytes)==0){
            base=end;continue;
        }
        for(std::size_t i=base;i<end;++i){
            const auto* a=oldp+i*rowbytes;const auto* b=newp+i*newstride;
            if(rowbytes==40 ? std::memcmp(a,b,40)==0 : std::memcmp(a,b,rowbytes)==0)continue;
            if(count && runs[2*(count-1)+1]==static_cast<std::int64_t>(i)){
                runs[2*(count-1)+1]=static_cast<std::int64_t>(i+1);
            }else{
                if(count>=capacity)return -1;
                runs[2*count]=static_cast<std::int64_t>(i);
                runs[2*count+1]=static_cast<std::int64_t>(i+1);
                ++count;
            }
        }
        base=end;
    }
    return static_cast<std::int64_t>(count);
}
