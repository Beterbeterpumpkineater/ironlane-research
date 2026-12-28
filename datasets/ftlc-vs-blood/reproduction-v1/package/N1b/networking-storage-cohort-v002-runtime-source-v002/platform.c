#define _GNU_SOURCE
#include "platform.h"
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
enum{ACK_CAP=1048656};
static int rootfd=-1,dirfd=-1,sockfd=-1,outfd=-1;
static struct stat rootstate,dirstate;
static char slotname[6];
static int64_t deadline;
static uint64_t commands;
/* Shared deterministic test-only fault gate; absent in every timed run.
 * It simulates an early write/sync failure, not an actual hardware fault. */
enum fault_kind { FAULT_NONE, FAULT_PREWRITE, FAULT_FILESYNC, FAULT_DIRSYNC, FAULT_INVALID };
static enum fault_kind test_fault(void){
 const char *f=getenv("N1_TEST_FAULT");
 if(!f)return FAULT_NONE;
 if(!strcmp(f,"prewrite"))return FAULT_PREWRITE;
 if(!strcmp(f,"file-fsync"))return FAULT_FILESYNC;
 if(!strcmp(f,"dir-fsync"))return FAULT_DIRSYNC;
 return FAULT_INVALID;
}
static int64_t ns(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return -1;return (int64_t)t.tv_sec*1000000000+t.tv_nsec;}
static int alive(void){int64_t t=ns();return t>=0&&t<deadline;}
static int waitfd(int fd,short events){
  for(;;){int64_t t=ns();if(t<0||t>=deadline)return 0;
    int ms=(int)((deadline-t+999999)/1000000);
    struct pollfd p={fd,events,0};
    int n=poll(&p,1,ms);if(n<0&&errno==EINTR)continue;
    return n==1&&(p.revents&(events|POLLHUP|POLLERR))&&alive();}
}
static int write_all(int fd,const uint8_t *p,size_t n,int socket){
  size_t i=0;while(i<n){if(!waitfd(fd,POLLOUT))return 0;
    ssize_t v=socket?send(fd,p+i,n-i,MSG_NOSIGNAL):write(fd,p+i,n-i);
    if(v<0&&(errno==EINTR||errno==EAGAIN))continue;
    if(v<=0)return 0;i+=(size_t)v;
  }return alive();
}
static int read_exact(int fd,uint8_t *p,size_t n){
  size_t i=0;while(i<n){if(!waitfd(fd,POLLIN))return -1;
    ssize_t v=read(fd,p+i,n-i);
    if(v<0&&(errno==EINTR||errno==EAGAIN))continue;
    if(v<0)return -1;if(v==0)return i? -1:0;i+=(size_t)v;
  }return alive()?1:-1;
}
int32_t n1_command(void){
  uint8_t p[12];int64_t t=ns();if(t<0)return -1;deadline=t+2000000000;
  int r=read_exact(STDIN_FILENO,p,sizeof(p));
  if(r<=0)return r;
  if(commands>=2||memcmp(p,"N1CMD001",8)||!p[8]||p[9]>1||p[10]||p[11]||p[9]!=commands)return -1;
  ++commands;
  return (int32_t)(p[8]*2+p[9]+1);
}
static int same(const struct stat *a,const struct stat *b){return a->st_dev==b->st_dev&&a->st_ino==b->st_ino;}
static int private_dir(const struct stat *s){return S_ISDIR(s->st_mode)&&s->st_uid==geteuid()&&(s->st_mode&07777)==0700;}
static int private_file(const struct stat *s,size_t n,unsigned links){return S_ISREG(s->st_mode)&&s->st_uid==geteuid()&&(s->st_mode&07777)==0600&&s->st_size==(off_t)n&&s->st_nlink==links;}
static int coherent(void){
  struct stat r,d,n;
  return rootfd>=0&&dirfd>=0&&!fstat(rootfd,&r)&&private_dir(&r)&&same(&r,&rootstate)
   &&!fstat(dirfd,&d)&&private_dir(&d)&&same(&d,&dirstate)
   &&!fstatat(rootfd,slotname,&n,AT_SYMLINK_NOFOLLOW)&&same(&d,&n)&&private_dir(&n)
   &&!fstatat(AT_FDCWD,"/fixture",&n,AT_SYMLINK_NOFOLLOW)&&same(&r,&n)&&private_dir(&n);
}
static int absent(void){struct stat s;return fstatat(dirfd,"bundle.bin",&s,AT_SYMLINK_NOFOLLOW)<0&&errno==ENOENT;}
static int isolated(void){
  /* No socket until exact loopback-only namespace and absence of default route
   * independently verified by host; this is additional runtime path checking. */
  FILE *f=fopen("/proc/net/dev","r");if(!f)return 0;
  char line[512];unsigned seen=0;int ok=1;
  while(fgets(line,sizeof(line),f)){
    if(!strchr(line,'\n')){ok=0;break;}
    char *c=strchr(line,':');if(c){*c=0;char *p=line;while(*p==' '||*p=='\t')p++;if(strcmp(p,"lo")){ok=0;break;}seen++;}
  } if(ferror(f))ok=0;fclose(f);
  if(!ok||seen!=1)return 0;
  f=fopen("/proc/net/route","r");if(!f)return 0;
  unsigned n=0;while(fgets(line,sizeof(line),f)){if(!strchr(line,'\n'))ok=0;n++;}
  if(ferror(f))ok=0;fclose(f);return ok&&n==1;
}
uint32_t n1_begin(uint64_t slot){
  if(slot>1||rootfd!=-1||!alive()||!isolated()||test_fault()==FAULT_INVALID)return 0;
  rootfd=open("/fixture",O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
  if(rootfd<0||fstat(rootfd,&rootstate)||!private_dir(&rootstate))return 0;
  memcpy(slotname,slot?"slot1":"slot0",6);
  dirfd=openat(rootfd,slotname,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
  if(dirfd<0||fstat(dirfd,&dirstate)||!private_dir(&dirstate))return 0;
  return coherent()&&absent()&&alive();
}
uint32_t n1_connect(const uint8_t *req,size_t n){
  if(!req||!n||n>256||sockfd!=-1||!alive()||!coherent()||!absent())return 0;
  sockfd=socket(AF_INET,SOCK_STREAM|SOCK_CLOEXEC|SOCK_NONBLOCK,IPPROTO_TCP);if(sockfd<0)return 0;
  struct sockaddr_in a={0};a.sin_family=AF_INET;a.sin_port=htons(39117);a.sin_addr.s_addr=htonl(INADDR_LOOPBACK);
  if(connect(sockfd,(struct sockaddr*)&a,sizeof(a))<0&&errno!=EINPROGRESS)return 0;
  if(!waitfd(sockfd,POLLOUT))return 0;
  int error=0;socklen_t len=sizeof(error);if(getsockopt(sockfd,SOL_SOCKET,SO_ERROR,&error,&len)||error)return 0;
  struct sockaddr_in peer;socklen_t plen=sizeof(peer);if(getpeername(sockfd,(struct sockaddr*)&peer,&plen)||plen!=sizeof(peer)||peer.sin_family!=AF_INET||peer.sin_port!=a.sin_port||peer.sin_addr.s_addr!=a.sin_addr.s_addr)return 0;
  return write_all(sockfd,req,n,1);
}
int32_t n1_recv(uint8_t *p,size_t n){
  if(sockfd<0||!p||!n||n>4096)return -1;
  for(;;){if(!waitfd(sockfd,POLLIN))return -1;
    ssize_t r=recv(sockfd,p,n,0);if(r<0&&(errno==EINTR||errno==EAGAIN))continue;
    if(!alive()||r<0)return -1;return (int32_t)r;}
}
void n1_sock_close(void){if(sockfd>=0){close(sockfd);sockfd=-1;}}
uint32_t n1_commit(const uint8_t *p,size_t n){
  if(!p||!n||n>ACK_CAP||sockfd!=-1||!alive()||!coherent()||!absent())return 2;
  outfd=openat(dirfd,".",O_TMPFILE|O_RDWR|O_CLOEXEC,0600);
  if(outfd<0)return 2;
  if(fchmod(outfd,0600))return 2;
  enum fault_kind f=test_fault();
  if(f==FAULT_PREWRITE){size_t prefix=n>1?n/2:1;(void)write_all(outfd,p,prefix,0);return 2;}
  if(!write_all(outfd,p,n,0))return 2;
  struct stat a,b,c;if(fstat(outfd,&a)||!private_file(&a,n,0)||f==FAULT_FILESYNC||fsync(outfd)||!alive()||!coherent()||!absent())return 2;
  char procfd[64];int z=snprintf(procfd,sizeof(procfd),"/proc/self/fd/%d",outfd);
  if(z<=0||(size_t)z>=sizeof(procfd))return 2;
  if(linkat(AT_FDCWD,procfd,dirfd,"bundle.bin",AT_SYMLINK_FOLLOW)<0)return 2;
  if(f==FAULT_DIRSYNC||fsync(dirfd)||!alive()||!coherent()||fstat(outfd,&a)||!private_file(&a,n,1)||
     fstatat(dirfd,"bundle.bin",&b,AT_SYMLINK_NOFOLLOW)||!same(&a,&b)||!private_file(&b,n,1))return 5;
  int verify=openat(dirfd,"bundle.bin",O_RDONLY|O_NONBLOCK|O_NOFOLLOW|O_CLOEXEC);if(verify<0)return 5;
  int ok=!fstat(verify,&c)&&same(&a,&c)&&private_file(&c,n,1);size_t i=0;uint8_t buf[4096];
  while(ok&&i<n){size_t wanted=n-i<sizeof(buf)?n-i:sizeof(buf);if(!waitfd(verify,POLLIN)){ok=0;break;}
    ssize_t got=read(verify,buf,wanted);if(got<0&&errno==EINTR)continue;
    if(got<=0||memcmp(buf,p+i,(size_t)got)){ok=0;break;}i+=(size_t)got;}
  if(ok&&i==n){uint8_t x;ssize_t got=read(verify,&x,1);ok=got==0;}else ok=0;
  ok=ok&&alive()&&coherent()&&!fstat(verify,&c)&&same(&a,&c)&&private_file(&c,n,1)&&
    !fstatat(dirfd,"bundle.bin",&b,AT_SYMLINK_NOFOLLOW)&&same(&a,&b)&&private_file(&b,n,1);
  close(verify);return ok?0:5;
}
void n1_finish(void){n1_sock_close();if(outfd>=0)close(outfd);if(dirfd>=0)close(dirfd);if(rootfd>=0)close(rootfd);outfd=dirfd=rootfd=-1;}
uint32_t n1_ack(uint64_t status,const uint8_t *p,size_t n){
  if((status!=0&&status!=2&&status!=5)||n>ACK_CAP||(status&&n)||(!status&&(!p||!n)))return 0;
  uint8_t h[16]={0};memcpy(h,"N1ACK001",8);h[8]=(uint8_t)status;
  for(unsigned i=0;i<4;i++)h[12+i]=(uint8_t)(n>>(i*8));
  return write_all(STDOUT_FILENO,h,sizeof(h),0)&&(!n||write_all(STDOUT_FILENO,p,n,0));
}
