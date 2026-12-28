#ifndef N1_PLATFORM_H
#define N1_PLATFORM_H
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Read exact command; 0 EOF, negative invalid, positive (fixture_id*2+slot)+1.
 * These calls cannot target arbitrary paths or endpoints. All operations BUSTER
 * qualification only inside independently verified private namespace. */
int32_t n1_command(void);
uint32_t n1_begin(uint64_t slot);
uint32_t n1_connect(const uint8_t *request,size_t n);
int32_t n1_recv(uint8_t *buf,size_t n);
void n1_sock_close(void);
/* 0 success,2 known pre-link refuse,5 linked uncertainty, 1 unknown */
uint32_t n1_commit(const uint8_t *bundle,size_t n);
void n1_finish(void);
uint32_t n1_ack(uint64_t status,const uint8_t *bundle,size_t n);
#ifdef __cplusplus
}
#endif
#endif
