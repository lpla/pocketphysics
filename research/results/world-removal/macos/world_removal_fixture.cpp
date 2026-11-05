#include <Box2D.h>
#include <tinyxml.h>
#include <cstdio>
#include <cstdlib>
#define private public
#include "world.h"
#undef private
HostFirmware firmware = {};
HostFirmware *PersonalData = &firmware;
#define PP_REMOVAL_PHYSICS(w) ((w).b2world)
#define PP_REMOVAL_MOUSE(w) ((w).mouse_joint != 0)
#include "pp_world_removal_validation.h"

int main(int argc, char **argv)
{
    if(argc != 2) return 2;
    unsigned index = unsigned(atoi(argv[1]));
    if(index >= ppRemovalCaseCount) return 2;
    bool passed = ppValidateRemovalCase(index);
    printf("PPREMOVE,host,%s,%d;\n",ppRemovalCases[index],passed ? 1 : 0);
    return passed ? 0 : 1;
}
