#include <nds.h>
#include <nds/debug.h>
#include <stdio.h>
#define PP_PERF_PROFILE
#include "pp_trig_compat.h"

int main(void)
{
    char line[96];
    for (int i = 0; i < 512; i++) {
        const s16 a = (s16)(i << 6);
        snprintf(line, sizeof(line), "PPANGLE,%d,%d,%d,%d,%d;",
                 i, (int)sinLerp(a), pp_sin_bin(i), (int)cosLerp(a), pp_cos_bin(i));
        nocashMessage(line);
    }
    nocashMessage("PPANGLEEND;");
    for (;;) swiWaitForVBlank();
}
