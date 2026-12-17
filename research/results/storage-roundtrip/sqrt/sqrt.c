#include <nds.h>
#include <nds/debug.h>
#include <stdio.h>

int main(void)
{
    const u64 values[] = {
        0, 1, 2, 15, 16, 17, 0xffffffffULL, 0x100000000ULL,
        0x3fffffffffffffffULL, 0x4000000000000000ULL,
        0x4000000100000000ULL, 0x4000000100000001ULL,
        0xfffffffe00000000ULL, 0xfffffffe00000001ULL,
        0xffffffffffffffffULL
    };
    REG_SQRTCNT = SQRT_64;
    for (unsigned i = 0; i < sizeof(values)/sizeof(values[0]); ++i) {
        REG_SQRT_PARAM = values[i];
        while (REG_SQRTCNT & SQRT_BUSY) {}
        char line[80];
        snprintf(line, sizeof(line), "PPSQRT,%08lx%08lx,%08lx;",
                 (unsigned long)(values[i] >> 32), (unsigned long)(u32)values[i],
                 (unsigned long)REG_SQRT_RESULT);
        nocashMessage(line);
    }
    nocashMessage("PPSQRTEND;");
    for (;;) swiWaitForVBlank();
}
