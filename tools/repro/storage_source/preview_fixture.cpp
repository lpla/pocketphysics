// Real preview decoder, dialog methods and callbacks. Only UI primitives and
// the result of the separately tested World I/O are simulated.
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include "tinyxml.h"

using u8 = unsigned char;
using u16 = unsigned short;
enum { POLAROID_WIDTH=68, POLAROID_HEIGHT=65, icon_delete_file_raw=0, MAIN_SCREEN=0 };
#define RGB15(r,g,b) 0
#define BIT(n) (1 << (n))
bool failPixels = false;
void *allocate(size_t n, size_t size) {
    return failPixels ? nullptr : calloc(n, size);
}
#define calloc allocate
// PP_DECODER
#undef calloc

struct Theme { int col_text; } colors;
struct PPLoadDialog {
    Theme *theme = &colors;
    const char *datadir = ".";
    char *names[1] = {};
    u16 *thumbnails[1] = {};
    int images = 0, captions = 0;
    char *getFilename() { return names[0]; }
    void drawFullBox(int,int,int,int,int) {}
    void drawBox(int,int,int,int,int) {}
    void drawMonochromeIcon(int,int,int,int,int,int) {}
    void drawString(char *name,int,int,int,int) {
        assert(name == names[0]);
        ++captions;
    }
    void drawImage(int,int,int width,int height,u16 *pixels) {
        assert(pixels && width == 64 && height == 48);
        auto bytes = reinterpret_cast<unsigned char *>(pixels);
        for(int i=0; i<6144; ++i) assert(bytes[i] == (i & 255));
        ++images;
    }
    void drawPolaroid(u8,u8,u8,bool);
    void loadThumbnail(char *,int);
} dialog, *load_dialog = &dialog;
struct World {
    bool success = false;
    bool load(char *) { return success; }
    bool save(char *,char *) { return success; }
} scene, *world = &scene;
struct MessageBox {
    std::string message;
    MessageBox(int *,const char *msg,int,const char *,void (*)()) : message(msg) {}
    void show() {}
    void pleaseDraw() {}
} *mb = nullptr;
struct Gui {
    void registerOverlayWidget(MessageBox *box,int,int) { assert(box == mb); }
} ui, *gui = &ui;
int main_vram, closed;
char current_filename[256] = "original.pp";
void deleteLoadDialog() { ++closed; }
void deleteMessageBox() { assert(mb); delete mb; mb = nullptr; }
bool failScreenshot;
char *b64screenshot() { return failScreenshot ? nullptr : strdup("preview"); }
// PP_METHODS

int main(int argc, char **argv) {
    assert(argc == 4);
    failPixels = atoi(argv[3]);
    dialog.names[0] = argv[1];
    dialog.loadThumbnail(argv[1],0);
    dialog.drawPolaroid(0,0,0,true);
    dialog.drawPolaroid(0,0,0,false);
    assert(dialog.captions == 2 && dialog.images == 2*atoi(argv[2]));
    free(dialog.thumbnails[0]);
    handleLoadDialogOk();
    assert(closed == 1 && !strcmp(current_filename,"original.pp"));
    assert(mb && mb->message == "load failed");
    deleteMessageBox();
    save();
    assert(mb && mb->message == "save failed");
    deleteMessageBox();
    mb = new MessageBox(nullptr,"overwrite",1,"yes",overwriteFile);
    overwriteFile();
    assert(mb && mb->message == "save failed");
    deleteMessageBox();
    scene.success = true;
    failScreenshot = true;
    save();
    assert(mb && mb->message == "save failed");
    deleteMessageBox();
    failScreenshot = false;
    handleLoadDialogOk();
    assert(closed == 2 && !mb && !strcmp(current_filename,argv[1]));
    save();
    assert(!mb);
}
