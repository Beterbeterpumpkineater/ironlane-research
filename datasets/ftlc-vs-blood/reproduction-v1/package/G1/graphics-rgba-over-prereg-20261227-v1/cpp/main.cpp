#include <cstdint>
#include <cstdio>
#include <vector>
using Byte = unsigned char;
using U = std::uint64_t;
static U word(const Byte* p) {
    U v=0;
    for (unsigned k=0;k<4;++k) v |= U(p[k]) << (8*k);
    return v;
}
int main() {
    constexpr U cap = 12 + 8*524288;
    std::vector<Byte> in;
    Byte block[65536];
    for (;;) {
        auto n=std::fread(block,1,sizeof(block),stdin);
        if (in.size()+n>cap) return 2;
        in.insert(in.end(),block,block+n);
        if (n<sizeof(block)) {
            if (std::ferror(stdin)) return 2;
            break;
        }
    }
    if (in.size()<12 || in[0]!=82 || in[1]!=71 || in[2]!=66 || in[3]!=65) return 2;
    U w=word(in.data()+4), h=word(in.data()+8);
    if (w==0 || h==0 || w>1024 || h>1024) return 2;
    U n=w*h;
    if (n>524288 || in.size()!=12+8*n) return 2;
    std::vector<Byte> out(4*n,0);
    for (U i=0;i<n;++i) {
        U s=12+4*i, d=12+4*n+4*i, o=4*i;
        U sa=in[s+3], da=in[d+3];
        U sw=sa*255, dw=da*(255-sa), a=sw+dw;
        if (a==0) continue;
        for (U c=0;c<3;++c) out[o+c]=Byte((U(in[s+c])*sw+U(in[d+c])*dw+a/2)/a);
        out[o+3]=Byte((a+127)/255);
    }
    if (std::fwrite(out.data(),1,out.size(),stdout)!=out.size() || std::fflush(stdout)!=0) return 2;
    return 0;
}
