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
        "\tu16 *screen = (u16*)malloc(sizeof(u16*)*256*192);\n\tdmaCopy(VRAM_C, screen, 256*192*2);",
        """#ifdef PP_RUNTIME_FIXES
	u16 *screen = (u16*)malloc(sizeof(u16)*256*192);
	if(!screen) { state.draw_window = draw_window_tmp; return 0; }
	// The dual-screen renderer remaps C at VBlank. Read through the CPU
	// while C is mapped as LCD, then restore the renderer's exact mapping.
	int irq = enterCriticalSection();
	while(REG_CAPTURE & BIT(31));
	u8 mapping = VRAM_C_CR;
	vramSetBankC(VRAM_C_LCD);
	swiFastCopy(VRAM_C, screen, 256*192/2);
	VRAM_C_CR = mapping;
	leaveCriticalSection(irq);
#else
	u16 *screen = (u16*)malloc(sizeof(u16*)*256*192);
	dmaCopy(VRAM_C, screen, 256*192*2);
#endif""",
    )
    replace(
        main,
        "\tu16 *screen_scaled = (u16*)malloc(2*64*48);",
        "\tu16 *screen_scaled = (u16*)malloc(2*64*48);\n#ifdef PP_RUNTIME_FIXES\n\tif(!screen_scaled) { free(screen); return 0; }\n#endif",
    )
    replace(
        src / "arm9/source/tobkit/tools.cpp",
        "\t*outdata = outptr;",
        "\t*outdata = outptr;\n#ifdef PP_RUNTIME_FIXES\n\tif(!outptr) return;\n#endif",
    )
    replace(
        main,
        "\tchar *text = tw->getText();",
        r"""	char *text = tw->getText();
#ifdef PP_RUNTIME_FIXES
	// The keyboard includes a slash. A sketch name is one filename.
	if(strpbrk(text, "/\\:") || text[0] == '.') return;
#endif""",
    )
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
		bool save(char *filename, char *thumbnail);
#else
		void save(char *filename, char *thumbnail);
#endif""",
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

bool World::save(char *filename, char *thumbnail)
#else
void World::save(char *filename, char *thumbnail)
#endif""",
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
	if(!idtable) return false;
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
        r"""#ifdef PP_RUNTIME_FIXES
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
#endif""",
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
						return false;
#endif
					}""",
    )
    replace(
        world,
        '\t\t\tprintf("diropen failed!\\n");\n\t\t\treturn;',
        '\t\t\tprintf("diropen failed!\\n");\n#ifdef PP_RUNTIME_FIXES\n\t\t\treturn false;\n#else\n\t\t\treturn;\n#endif',
    )
    replace(
        world,
        "\t// Save\n\t\n\tchar *f = (char*)calloc(1, 255);",
        """\t// Save
#ifdef PP_RUNTIME_FIXES
#include "pp_save_file.inc"
#else
\tchar *f = (char*)calloc(1, 255);""",
    )
    replace(
        world,
        "\tdoc.SaveFile(f);\n\tfree(f);",
        "\tdoc.SaveFile(f);\n\tfree(f);\n#endif",
    )
    replace(
        main,
        "\tworld->save(current_filename, thumbnail);",
        r"""#ifdef PP_RUNTIME_FIXES
	if(!thumbnail || !world->save(current_filename, thumbnail))
	{
		mb = new MessageBox(&main_vram, "save failed", 1, "ok", deleteMessageBox);
		gui->registerOverlayWidget(mb, 0, MAIN_SCREEN);
		mb->show();
		mb->pleaseDraw();
	}
#else
	world->save(current_filename, thumbnail);
#endif""",
    )
    replace(
        main,
        "void overwriteFile(void)\n{\n\tsave();\n\tdeleteMessageBox();",
        """void overwriteFile(void)
{
#ifdef PP_RUNTIME_FIXES
	deleteMessageBox();
	save();
#else
	save();
	deleteMessageBox();
#endif""",
    )
    replace(
        main,
        "\tworld->load(load_dialog->getFilename());",
        r"""#ifdef PP_RUNTIME_FIXES
	if(!world->load(load_dialog->getFilename()))
	{
		deleteLoadDialog();
		mb = new MessageBox(&main_vram, "load failed", 1, "ok", deleteMessageBox);
		gui->registerOverlayWidget(mb, 0, MAIN_SCREEN);
		mb->show();
		mb->pleaseDraw();
		return;
	}
#else
	world->load(load_dialog->getFilename());
#endif""",
    )
    tw = src / "arm9/source/tobkit/typewriter.cpp"
    replace(
        tw,
        "\t\tif(tilex>=1 && tilex<=24 && tiley<=12) {",
        """#ifdef PP_RUNTIME_FIXES
		if(tilex>=1 && tilex<=24 && tiley<12) {
#else
		if(tilex>=1 && tilex<=24 && tiley<=12) {
#endif""",
    )
    replace(
        tw,
        "\t} else if((button==KEY_RIGHT)&&(cursorpos<=strlength)) {",
        """#ifdef PP_RUNTIME_FIXES
	} else if((button==KEY_RIGHT)&&(cursorpos<strlength)) {
#else
	} else if((button==KEY_RIGHT)&&(cursorpos<=strlength)) {
#endif""",
    )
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
        '\t\t\tchar *f = (char*)calloc(1, 255);\n\t\t\tsprintf(f, "%s/%s", datadir, names[file_to_delete]);',
        r"""#ifdef PP_RUNTIME_FIXES
			char f[320];
			int length = snprintf(f, sizeof(f), "%s/%s", datadir, names[file_to_delete]);
			if(length < 0 || size_t(length) >= sizeof(f)) return;
#else
			char *f = (char*)calloc(1, 255);
			sprintf(f, "%s/%s", datadir, names[file_to_delete]);
#endif""",
    )
    replace(
        load,
        "\t\t\tremove(f);\n\t\t\tfree(f);",
        "\t\t\tremove(f);\n#ifndef PP_RUNTIME_FIXES\n\t\t\tfree(f);\n#endif",
    )
    replace(
        load,
        "\t\tdrawImage(px+2, py+2, 64, 48, thumbnails[thumb]);",
        """#ifdef PP_RUNTIME_FIXES
		if(thumbnails[thumb])
#endif
			drawImage(px+2, py+2, 64, 48, thumbnails[thumb]);""",
    )
    replace(
        load,
        "\t// Load\n\tchar *f = (char*)calloc(1, 255);",
        """#ifdef PP_RUNTIME_FIXES
	char f[320];
	int length = snprintf(f, sizeof(f), "%s/%s", datadir, filename);
	if(length < 0 || size_t(length) >= sizeof(f)) return;
	TiXmlDocument doc(f);
#else
	// Load
	char *f = (char*)calloc(1, 255);""",
    )
    replace(
        load,
        "\tTiXmlDocument doc(f);\n\tfree(f);",
        "\tTiXmlDocument doc(f);\n\tfree(f);\n#endif",
    )
    replace(
        load,
        "\tconst char *b64screenshot = imageelement->GetText();",
        """#ifdef PP_RUNTIME_FIXES
	// The writer emits 6144 bytes as 8192 unpadded ASCII characters.
	const char *b64screenshot = imageelement ? imageelement->GetText() : 0;
	if(!b64screenshot || strlen(b64screenshot) != 8192) return;
	for(const char *p = b64screenshot; *p; ++p)
		if(!((*p >= 'A' && *p <= 'Z') || (*p >= 'a' && *p <= 'z') ||
		     (*p >= '0' && *p <= '9') || *p == '+' || *p == '/')) return;
	char *pixels = 0;
	if(b64decode(b64screenshot, &pixels) != 6144) { free(pixels); return; }
	thumbnails[idx] = (u16*)pixels;
#else
	const char *b64screenshot = imageelement->GetText();""",
    )
    replace(
        load,
        "\tthumbnails[idx] = screenshot;",
        "\tthumbnails[idx] = screenshot;\n#endif",
    )
    replace(
        src / "arm9/source/tobkit/tools.cpp",
        "\t*res = result;",
        "\t*res = result;\n#ifdef PP_RUNTIME_FIXES\n\tif(!result) return -1;\n#endif",
    )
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
    for name in ("pp_sketch_input.h", "pp_world_load.inc", "pp_save_file.inc"):
        (src / "arm9/source" / name).write_bytes((storage / name).read_bytes())
    replace(
        world,
        '#include "tools.h"',
        '#ifdef PP_RUNTIME_FIXES\n#include "pp_sketch_input.h"\n#endif\n\n#include "tools.h"',
    )
    replace(
        world,
        "\t\t\t\tPolygon *polygon = (Polygon*)thing;",
        "\t\t\t\tPolygon *polygon = (Polygon*)thing;\n"
        "#ifdef PP_RUNTIME_FIXES\n"
        "\t\t\t\tif(!ppSketchGeometry(polygon)) return false;\n"
        "#endif",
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
