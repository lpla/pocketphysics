"""Repair selected-profile filename, dialog-buffer, and directory ownership paths."""

from pathlib import Path
import sys

from patch_removal_source import patch as patch_removal


def replace(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError((path, old[:90], text.count(old)))
    path.write_text(text.replace(old, new))


def patch_dialogs(src):
    main = src / "arm9/source/main.cpp"
    world = src / "arm9/source/world.cpp"
    header = src / "arm9/source/world.h"
    replace(
        main,
        '\t\tif( strcmp(text+strlen(text)-3, ".pp") != 0 ) {',
        r"""#ifdef PP_RUNTIME_FIXES
		if( strlen(text) < 3 || strcmp(text+strlen(text)-3, ".pp") != 0 ) {
#else
		if( strcmp(text+strlen(text)-3, ".pp") != 0 ) {
#endif""",
    )
    replace(
        main,
        '\t\tsprintf(fullname, "%s/%s", "pocketphysics/sketches", name);',
        r"""#ifdef PP_RUNTIME_FIXES
		snprintf(fullname, 256, "%s/%s", world->getSketchSaveDirectory(), name);
#else
		sprintf(fullname, "%s/%s", "pocketphysics/sketches", name);
#endif""",
    )
    replace(
        main,
        r"""		if( f != 0 )
		{""",
        r"""		if( f != 0 )
		{
#ifdef PP_RUNTIME_FIXES
			fclose(f);
#endif""",
    )
    replace(
        header,
        "\t\tvoid save(char *filename, char *thumbnail);",
        r"""#ifdef PP_RUNTIME_FIXES
		const char *getSketchSaveDirectory() const;
#endif
		void save(char *filename, char *thumbnail);""",
    )
    replace(
        world,
        "void World::save(char *filename, char *thumbnail)",
        r"""#ifdef PP_RUNTIME_FIXES
const char *World::getSketchSaveDirectory() const
{
	if(ppDirExists("data/pocketphysics/sketches"))
		return "data/pocketphysics/sketches";
	if(ppDirExists("pocketphysics/sketches"))
		return "pocketphysics/sketches";
	return "data/pocketphysics/sketches";
}
#endif

void World::save(char *filename, char *thumbnail)""",
    )
    replace(
        world,
        r"""	if(ppDirExists("pocketphysics/sketches"))
		use_data_dir = false;""",
        r"""#ifdef PP_RUNTIME_FIXES
	if(strcmp(getSketchSaveDirectory(), "pocketphysics/sketches") == 0)
#else
	if(ppDirExists("pocketphysics/sketches"))
#endif
		use_data_dir = false;""",
    )
    replace(
        world,
        "\tThing **idtable = (Thing**)malloc(sizeof(Thing*) * (n_things+1));",
        r"""	Thing **idtable = (Thing**)malloc(sizeof(Thing*) * (n_things+1));
#ifdef PP_RUNTIME_FIXES
	if(!idtable) return;
	idtable[0] = 0;
	for(int i=0; i<n_things; ++i)
		idtable[i+1] = things[i];
#endif""",
    )
    replace(
        world,
        "\tchar authorname[10] = {0};",
        r"""#ifdef PP_RUNTIME_FIXES
	char authorname[11] = {0};
#else
	char authorname[10] = {0};
#endif""",
    )
    replace(
        world,
        '\tworldelement->SetDoubleAttribute("gravity_x", DEFAULT_GRAVITY);\n'
        '\tworldelement->SetDoubleAttribute("gravity_y", 0.0);',
        r'''#ifdef PP_RUNTIME_FIXES
	// The sketch format stores the axes in the opposite order to the world.
	// TinyXML's SetDoubleAttribute uses %g, which loses fixed-point precision.
	char savedGravityX[32], savedGravityY[32];
	snprintf(savedGravityX, sizeof(savedGravityX), "%.17g", double(gravity_y));
	snprintf(savedGravityY, sizeof(savedGravityY), "%.17g", double(gravity_x));
	worldelement->SetAttribute("gravity_x", savedGravityX);
	worldelement->SetAttribute("gravity_y", savedGravityY);
#else
	worldelement->SetDoubleAttribute("gravity_x", DEFAULT_GRAVITY);
	worldelement->SetDoubleAttribute("gravity_y", 0.0);
#endif''',
    )
    replace(
        world,
        "\t\t\t\t\twhile( (idtable[pinned_id] != pinned_thing) && (pinned_id < n_things+1) )",
        r"""#ifdef PP_RUNTIME_FIXES
					while( (pinned_id < n_things+1) && (idtable[pinned_id] != pinned_thing) )
#else
					while( (idtable[pinned_id] != pinned_thing) && (pinned_id < n_things+1) )
#endif""",
    )
    replace(
        world,
        r"""					if(pinned_id == n_things+1)
						printf("Weird: Pinned thing not found!\n");""",
        r"""					if(pinned_id == n_things+1)
					{
						printf("Weird: Pinned thing not found!\n");
#ifdef PP_RUNTIME_FIXES
						// Reject an unresolved endpoint before replacing an existing file.
						delete thingelement;
						delete worldelement;
						free(idtable);
						return;
#endif
					}""",
    )
    tw = src / "arm9/source/tobkit/typewriter.cpp"
    replace(
        tw,
        "\t\t\t\t\tfor(u16 i=cursorpos-1;i<=strlength;++i) {",
        r"""#ifdef PP_RUNTIME_FIXES
					for(u16 i=cursorpos-1;i<strlength;++i) {
#else
					for(u16 i=cursorpos-1;i<=strlength;++i) {
#endif""",
    )
    replace(
        tw,
        "\t\t\t\t\ttext[strlength+1] = 0;",
        r"""#ifdef PP_RUNTIME_FIXES
					text[strlength] = 0;
#else
					text[strlength+1] = 0;
#endif""",
    )
    load = src / "arm9/source/tobkit/loaddialog.cpp"
    replace(
        load,
        '#include "../../../generic/command.h"',
        r"""#include "../../../generic/command.h"

#ifdef PP_RUNTIME_FIXES
static bool ppLoadDirExists(const char *path)
{
	DIR_ITER *dir = diropen(path);
	if(!dir) return false;
	dirclose(dir);
	return true;
}
#endif""",
    )
    replace(
        load,
        '\tif(diropen("/data/pocketphysics/sketches"))',
        r"""#ifdef PP_RUNTIME_FIXES
	if(ppLoadDirExists("/data/pocketphysics/sketches"))
#else
	if(diropen("/data/pocketphysics/sketches"))
#endif""",
    )
    replace(
        load,
        '\telse if(diropen("/pocketphysics/sketches"))',
        r"""#ifdef PP_RUNTIME_FIXES
	else if(ppLoadDirExists("/pocketphysics/sketches"))
#else
	else if(diropen("/pocketphysics/sketches"))
#endif""",
    )
    replace(
        load,
        '\t\t\t\t&& (strcmp(filename+strlen(filename)-3, ".pp") == 0) )',
        r"""#ifdef PP_RUNTIME_FIXES
				&& strlen(filename) >= 3
#endif
				&& (strcmp(filename+strlen(filename)-3, ".pp") == 0) )""",
    )
    replace(
        load,
        r"""		iprintf("Dir read error!\n");
		return;""",
        r"""		iprintf("Dir read error!\n");
#ifdef PP_RUNTIME_FIXES
		free(filename);
#endif
		return;""",
    )
    replace(
        load,
        r"""		iprintf("No files found!\n");
		return;""",
        r"""		iprintf("No files found!\n");
#ifdef PP_RUNTIME_FIXES
		free(filename);
		dirclose(dir);
#endif
		return;""",
    )


def patch(src):
    patch_dialogs(src)
    world = src / "arm9/source/world.cpp"
    # Keep the frozen modern loader in the alternate preprocessor branch.
    storage = Path(__file__).resolve().parent / "storage_source"
    for name in ("pp_sketch_input.h", "pp_world_load.inc"):
        (src / "arm9/source" / name).write_bytes((storage / name).read_bytes())
    replace(
        world,
        '#include "tools.h"',
        '#ifdef PP_RUNTIME_FIXES\n#include "pp_sketch_input.h"\n#endif\n\n#include "tools.h"',
    )
    replace(
        world,
        "bool World::load(char *filename)\n{\n",
        "bool World::load(char *filename)\n{\n#ifdef PP_RUNTIME_FIXES\n"
        '#include "pp_world_load.inc"\n#else\n',
    )
    replace(
        world,
        "\treturn true;\n}\n\nvoid World::markForMakingUnphysical",
        "\treturn true;\n#endif\n}\n\nvoid World::markForMakingUnphysical",
    )
    replace(
        world,
        "World::~World()\n{\n\t\n}",
        """World::~World()
{
#ifdef PP_RUNTIME_FIXES
\tletGo();
\t// Detach joints while every endpoint and pin still exists.
\tfor(int i=0; i<n_things; ++i)
\t\tif(things[i]->getShape() == Thing::Pin) makeUnphysical(things[i]);
\tfor(int i=0; i<n_things; ++i)
\t\tif(things[i]->getShape() != Thing::Pin) makeUnphysical(things[i]);
\tfor(int i=0; i<n_things; ++i) delete things[i];
\tdelete b2world;
\tdelete destruction_listener;
\tdelete boundary_listener;
#endif
}""",
    )
    replace(
        world,
        "void World::reset(bool allow_sleep)\n{",
        "void World::reset(bool allow_sleep)\n{\n#ifdef PP_RUNTIME_FIXES\n"
        "\tletGo();\n\tmake_unphysical_list_length = 0;\n#endif",
    )
    replace(
        world,
        "\tdelete b2world;\n\tinitPhysics(allow_sleep);",
        "\tdelete b2world;\n#ifdef PP_RUNTIME_FIXES\n"
        "\tdelete destruction_listener;\n\tdelete boundary_listener;\n#endif\n"
        "\tinitPhysics(allow_sleep);",
    )
    replace(
        world,
        "\tfor(int i=0;i<n_things;++i)\n\t\tmakePhysical(things[i]);",
        """#ifdef PP_RUNTIME_FIXES
\tfor(int i=0;i<n_things;++i)
\t\tif(things[i]->getShape() != Thing::Pin) makePhysical(things[i]);
\tfor(int i=0;i<n_things;++i)
\t\tif(things[i]->getShape() == Thing::Pin) makePhysical(things[i]);
#else
\tfor(int i=0;i<n_things;++i)
\t\tmakePhysical(things[i]);
#endif""",
    )
    replace(
        src / "arm9/source/PPBoundaryListener.h",
        "\tvoid Violation(b2Body *body);",
        "\tvoid Violation(b2Body *body);\n#ifdef PP_RUNTIME_FIXES\n"
        "\tvoid setWorld(World *owner) { world = owner; }\n#endif",
    )
    thing = src / "arm9/source/thing.cpp"
    replace(
        thing,
        "\tx(0), y(0), rotation(0.0f), b2body(0)\n{",
        """#ifdef PP_RUNTIME_FIXES
\ttype(Solid), createdby(User), x(0), y(0), rotation(0.0f), b2body(0), invisible(false)
#else
\tx(0), y(0), rotation(0.0f), b2body(0)
#endif
{""",
    )
    replace(
        thing,
        '\tif( strcmp(thingelement->Attribute("type"), "solid") == 0 )',
        """#ifdef PP_RUNTIME_FIXES
\tconst char *xml_type = thingelement->Attribute("type");
\tif( !xml_type || strcmp(xml_type, "solid") == 0 || strcmp(xml_type, "static") == 0 )
#else
\tif( strcmp(thingelement->Attribute("type"), "solid") == 0 )
#endif""",
    )
    replace(
        thing,
        "\tdouble rot;",
        "#ifdef PP_RUNTIME_FIXES\n\tdouble rot = 0;\n#else\n\tdouble rot;\n#endif",
    )
    patch_removal(src)


if __name__ == "__main__":
    patch(Path(sys.argv[1]))
