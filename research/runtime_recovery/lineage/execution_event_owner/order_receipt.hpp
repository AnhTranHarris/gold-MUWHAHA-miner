#pragma once
// Strict chronological report sink. A row remains mutable only while its
// opportunity is pending or its real position is open. Completed rows are
// one-way research output, never a model-input archive.
struct OrderReceiptOwner{
 using Row=std::array<int64_t,COLS>;
 std::deque<Row> active;size_t first=0,peak=0;
 FILE* file=nullptr;bool live=false,keep=!tl_rolling::operational(),hashing=tl_rolling::witness();uint64_t hash=14695981039346656037ULL;
 OrderReceiptOwner()=default;
 OrderReceiptOwner(const OrderReceiptOwner&o){if(o.live||!o.active.empty())throw std::logic_error("native streamed owner cannot clone");}
 OrderReceiptOwner&operator=(const OrderReceiptOwner&)=delete;
 ~OrderReceiptOwner(){if(file)fclose(file);}
 bool enabled()const{return live;}
 void init(){
  if(live)throw std::runtime_error("duplicate receipt init");if(keep&&!(file=tmpfile()))throw std::runtime_error("order receipt spool");live=true;
 }
 int64_t*row(int i){
  if(i<0||size_t(i)<first)throw std::logic_error("expired order row accessed");
  const size_t index=size_t(i)-first;
  // Every issued identity is contiguous; a newly scheduled direction pair
  // may address either side first but never skip an earlier opportunity.
  if(index>active.size()+1)throw std::logic_error("nonchronological order row");
  while(index>=active.size()){Row r{};std::fill_n(r.data()+1,4,-1);active.push_back(r);peak=std::max(peak,active.size());}
  return active[index].data();
 }
 void seal(int stop){
  if(stop<0||size_t(stop)<first||size_t(stop)>first+active.size())throw std::logic_error("order receipt frontier");
  while(first<size_t(stop)){
   if(hashing)hash=tl_rolling::receipt_hash(hash,active.front().data(),sizeof(Row));
   if(keep&&fwrite(active.front().data(),sizeof(Row),1,file)!=1)throw std::runtime_error("order spool write");
   active.pop_front();++first;
  }
 }
 bool export_to(FILE*out,int count){
  if(!keep||!out||count<0||size_t(count)!=first||!active.empty()||fflush(file)||fseeko(file,0,SEEK_SET))return false;
  std::array<Row,256> buf;
  size_t remaining=first;
  while(remaining){size_t n=std::min(remaining,buf.size());if(fread(buf.data(),sizeof(Row),n,file)!=n||fwrite(buf.data(),sizeof(Row),n,out)!=n)return false;remaining-=n;}
  return fflush(out)==0;
 }
};
