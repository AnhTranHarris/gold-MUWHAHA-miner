#pragma once
#include <array>
#include <cstdint>
#include <stdexcept>
// Feed the actual admitted signals of the four frozen native controllers at the
// SAME observed quote ordinal; zero is abstention. Never use fill or outcome data.
struct EntryVoter {
 int quorum; bool require_base; std::int64_t last=-1000000000000000000LL; int cooldown=1500;
 EntryVoter(int q,bool b):quorum(q),require_base(b){if(q<1||q>4)throw std::invalid_argument("quorum");}
 int decide(std::int64_t t,const std::array<int,4>& votes){int b=0,s=0;for(int v:votes){b+=v==1;s+=v==-1;}int d=b>s&&b>=quorum?1:s>b&&s>=quorum?-1:0;if(require_base&&d!=votes[0])d=0;if(d&&t-last>=cooldown){last=t;return d;}return 0;}
};
