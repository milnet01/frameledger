/* include/frameledger_gpu.h compiles and links as C99 and as C++17 under
 * each writer toolchain, its stubs included (docs/specs/FLED-0001-run-file-format.md
 * § 4.6.1). Built by tests/writer/test_compile.sh; tests/test_gpu_helper.py
 * tests what it does. */
#include "../../include/frameledger_gpu.h"

int main(void)
{
    static fled_gpu g;
    double peak = 0, ms = 0;
    char name[32];
    if (fled_gpu_start(&g, 0, 0) && fled_gpu_tick(&g, 1))
        fled_gpu_close(&g, 1);
    return fled_gpu_finish(&g, 2, &peak, name, sizeof name, &ms) < 0;
}
