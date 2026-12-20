#pragma once
#include <cstdint>
// All economic facts use the recipient's order ID and received quote.
// The source row ID is a separate namespace, never fabricated.
struct OwnerEvent {int64_t id,fill,decision_quote,received_quote,time,side,units,unit_cash,kind;};
struct OwnerSnapshot {double bal,eq,margin;int64_t open,pending,remain;};
struct OwnerPacket {int32_t d,chosen;int64_t t;float frame[16];};
static_assert(sizeof(OwnerEvent)==72 && sizeof(OwnerPacket)==80 && sizeof(OwnerSnapshot)==48);
using OwnerStep=int(*)(void*,int,int,OwnerEvent*,OwnerSnapshot*);

using OwnerViews=int(*)(void*,int,int64_t,int64_t*,int64_t*);
