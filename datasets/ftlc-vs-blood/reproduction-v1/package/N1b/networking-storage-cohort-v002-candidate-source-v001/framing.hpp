#pragma once
#include <cstddef>
#include <cstdint>
#include <string_view>
#include <optional>
namespace n1 {
// Exact same contract as framing.blood, no locale case conversion.
inline std::optional<uint64_t> header_length(const uint8_t* raw,size_t size) {
 if(size<4 || size>8192) return {};
 for(size_t i=0;i<size;i++) {uint8_t x=raw[i];if(x!=13&&x!=10&&(x<32||x>=127))return {};}
 std::string_view s((const char*)raw,size);
 size_t end=s.find("\r\n\r\n");
 if(end==s.npos||end+4!=size)return {};
 auto h=s.substr(0,end);
 size_t p=h.find("\r\n");
 if(p==h.npos||h.substr(0,p)!="HTTP/1.1 200 OK")return {};
 h.remove_prefix(p+2);
 std::optional<uint64_t> length;
 bool mime=false,close=false;
 for(unsigned i=0;i<3;i++){
  p=h.find("\r\n");
  if((i<2&&p==h.npos)||(i==2&&p!=h.npos))return {};
  auto line=h.substr(0,p);
  if(i<2)h.remove_prefix(p+2);
  p=line.find(": ");
  if(p==line.npos||p==0)return {};
  auto key=line.substr(0,p), val=line.substr(p+2);
  auto eq=[&](std::string_view expected){
   if(key.size()!=expected.size())return false;
   for(size_t k=0;k<key.size();k++){
    unsigned char c=key[k]; if(c>='A'&&c<='Z')c+=32;
    if(c!=(unsigned char)expected[k])return false;
   }return true;
  };
  if(eq("content-length")){
   if(length||val.empty()||val.size()>5||(val.size()>1&&val[0]=='0'))return {};
   uint64_t n=0;
   for(unsigned char c:val){if(c<'0'||c>'9')return {};n=n*10+c-'0';}
   if(n>65536)return {};
   length=n;
  } else if(eq("content-type")){
   if(mime||val!="application/json")return {};mime=true;
  } else if(eq("connection")){
   if(close||val!="close")return {};close=true;
  }else return {};
 }
 if(!mime||!close)return {};
 return length;
}
}
