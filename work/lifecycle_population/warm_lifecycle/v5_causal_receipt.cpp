extern "C" int hg_causal_v5_packet_stats(uint64_t*out,int n){
 if(!out||n!=4)return 0;
 out[0]=tlv5pair::packets;out[1]=tlv5pair::rows;out[2]=tlv5pair::probes_avoided;out[3]=tlv5pair::verified;
 return 1;
}
