#ifndef ZRX_METADATA_H
#define ZRX_METADATA_H
#include <stdint.h>
/* Factory metadata mode codes; no BK4829 register assumptions. */
typedef enum {ZRX_FM=0,ZRX_NFM=1,ZRX_AM=2,ZRX_NAM=3} zrx_mode;
typedef struct {uint32_t hz;zrx_mode mode;} zrx_request;
#endif
