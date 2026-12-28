#include "platform.h"
#include "framing.hpp"
#include <array>
#include <algorithm>
#include <cstdint>
#include <string>
#include <vector>
namespace {
using Bytes=std::vector<uint8_t>;
void le32(Bytes& b,uint32_t n){for(unsigned i=0;i<4;i++)b.push_back((uint8_t)(n>>(i*8)));}
std::string path(uint64_t fixture,size_t i){
 if(fixture==1||fixture==2)return i?"/api/cursor/c"+std::to_string(i*200):"/api/cursor/start";
 return "/api/cursor/test-"+std::string(i<10?"0":"")+std::to_string(i);
}
size_t count(uint64_t fixture){if(fixture==1)return 1;if(fixture==2)return 13;if(fixture==3)return 16;if(fixture==4)return 17;return 0;}
uint32_t transact(uint64_t fixture,uint64_t slot,Bytes& result){
 size_t pages=count(fixture);
 if(!pages||!n1_begin(slot))return 2;
 result.assign({'N','1','B','N','D','L','0','1'});le32(result,(uint32_t)pages);
 size_t total=0;std::array<uint8_t,4096> chunk{};
 for(size_t i=0;i<pages;i++){
  std::string req="GET "+path(fixture,i)+" HTTP/1.1\r\nHost: 127.0.0.1:39117\r\nAccept: application/json\r\nConnection: close\r\n\r\n";
  if(!n1_connect((const uint8_t*)req.data(),req.size()))return 2;
  Bytes head,body;head.reserve(8192);std::optional<uint64_t> declared;
  bool parsed=false;
  for(;;){
   int32_t n=n1_recv(chunk.data(),chunk.size());if(n<0)return 2;
   if(!n){if(!parsed||body.size()!=*declared)return 2;break;}
   for(int32_t j=0;j<n;j++){
    const uint8_t b=chunk[(size_t)j];
    if(!parsed){
      if(head.size()>=8192)return 2;
      head.push_back(b);
      size_t h=head.size();
      if(h>=4&&head[h-4]==13&&head[h-3]==10&&head[h-2]==13&&head[h-1]==10){
       declared=n1::header_length(head.data(),head.size());
       if(!declared||*declared>1048576-total)return 2;
       parsed=true;body.reserve((size_t)*declared);
      }
    }else{
      if(body.size()>=*declared)return 2;
      body.push_back(b);
    }
   }
  }
  n1_sock_close();total+=body.size();le32(result,(uint32_t)body.size());result.insert(result.end(),body.begin(),body.end());
 }
 return n1_commit(result.data(),result.size());
}
}
int main(){
 uint32_t status=2;unsigned used=0;
 while(used<2){
  int32_t command=n1_command();if(!command)return used?(int)status:2;if(command<0)return 1;
  uint64_t key=(uint64_t)command-1;Bytes output;
  status=transact(key/2,key%2,output);n1_finish();++used;
  if(status!=0&&status!=2&&status!=5)return 1;
  if(!n1_ack(status,status?nullptr:output.data(),status?0:output.size()))return 1;
  if(status)return (int)status;
 }
 return (int)status;
}
