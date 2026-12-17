#pragma once
// Cycle 34 storage-only compatibility implementation. Original header absent;
// behavior derived from the preserved native catalog binary's allocator ABI.
#include <cstdlib>
#include <limits>
#include <memory>
#include <new>
#include <stdexcept>
#include <string>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
namespace tlspool {
inline const std::string& directory() {
    static const std::string s = [] { const char* p=std::getenv("TL_NATIVE_SPOOL_DIR"); return p?std::string(p):std::string(); }();
    return s;
}
inline std::size_t threshold() {
    static const std::size_t n=[]()->std::size_t {
        const char* p=std::getenv("TL_NATIVE_SPOOL_THRESHOLD");
        if (!p) return 32u*1024u*1024u;
        char* end=nullptr; auto x=std::strtoull(p,&end,10);
        if (!end || *end || !x || x>std::numeric_limits<std::size_t>::max()) throw std::invalid_argument("invalid native spool threshold");
        return static_cast<std::size_t>(x);
    }();
    return n;
}
inline bool filebacked(std::size_t bytes) { return !directory().empty() && bytes>=threshold(); }
template<class T> struct Allocator {
    using value_type=T;
    Allocator() noexcept=default;
    template<class U> Allocator(const Allocator<U>&) noexcept {}
    T* allocate(std::size_t n) {
        if (n>std::numeric_limits<std::size_t>::max()/sizeof(T)) throw std::bad_array_new_length();
        const auto bytes=n*sizeof(T);
        if (!filebacked(bytes)) return std::allocator<T>{}.allocate(n);
        if (bytes>static_cast<std::size_t>(std::numeric_limits<off_t>::max())) throw std::bad_alloc();
        std::string path=directory()+"/tl-native-XXXXXX";
        int fd=::mkstemp(&path[0]);
        if (fd<0) throw std::bad_alloc();
        if (::unlink(path.c_str())!=0 || ::posix_fallocate(fd,0,static_cast<off_t>(bytes))!=0) { ::close(fd); throw std::bad_alloc(); }
        void* p=::mmap(nullptr,bytes,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
        ::close(fd);
        if (p==MAP_FAILED) throw std::bad_alloc();
        return static_cast<T*>(p);
    }
    void deallocate(T* p,std::size_t n) noexcept {
        if (filebacked(n*sizeof(T))) ::munmap(p,n*sizeof(T));
        else std::allocator<T>{}.deallocate(p,n);
    }
};
template<class T,class U> constexpr bool operator==(const Allocator<T>&,const Allocator<U>&) noexcept { return true; }
template<class T,class U> constexpr bool operator!=(const Allocator<T>&,const Allocator<U>&) noexcept { return false; }
}
