// The runner inserts the unchanged application callback and directory method.
// GUI drawing and world serialization are stubs; filename probes use real files.
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <dirent.h>
#include <string>
#include <sys/stat.h>

static bool ppDirExists(const char *path)
{
    DIR *dir = opendir(path);
    if (!dir) return false;
    closedir(dir);
    return true;
}
struct World { const char *getSketchSaveDirectory() const; } worldObject;
World *world = &worldObject;
struct Typewriter {
    char *text;
    explicit Typewriter(const char *name) {
        text = static_cast<char *>(calloc(21, 1));
        assert(text);
        strncpy(text, name, 20);
    }
    ~Typewriter() { free(text); }
    char *getText() { return text; }
};
Typewriter *tw;
unsigned short *main_vram = nullptr;
void overwriteFile() {}
void deleteMessageBox() {}
struct MessageBox {
    MessageBox(unsigned short **, const char *, int, const char *, void (*)(),
               const char *, void (*)()) {}
    void show() {}
    void pleaseDraw() {}
};
MessageBox *mb = nullptr;
struct GUI { void registerOverlayWidget(MessageBox *, int, int) {} } guiObject;
GUI *gui = &guiObject;
const int MAIN_SCREEN = 0;
char filenameStorage[256] = {};
char *current_filename = filenameStorage;
unsigned saves = 0, live_files = 0;
void deleteTypewriter() { delete tw; tw = nullptr; }
void save() { ++saves; }
FILE *probeOpen(const char *path, const char *mode)
{
    FILE *file = fopen(path, mode);
    if (file) ++live_files;
    return file;
}
int probeClose(FILE *file)
{
    if (file) --live_files;
    return fclose(file);
}
#define fopen probeOpen
#define fclose probeClose

// PP_METHODS

#undef fopen
#undef fclose
void createDirectory(const char *path)
{
    std::string name(path);
    for (size_t i = 1; i < name.size(); ++i)
        if (name[i] == '/') mkdir(name.substr(0, i).c_str(), 0700);
    mkdir(path, 0700);
}
int main(int argc, char **argv)
{
    assert(argc == 4);
    const std::string name(argv[1]), root(argv[2]);
    const bool existing = std::string(argv[3]) == "exists";
    if (root == "data" || root == "both") createDirectory("data/pocketphysics/sketches");
    if (root == "legacy" || root == "both") createDirectory("pocketphysics/sketches");
    const char *directory = root == "legacy" ? "pocketphysics/sketches" : "data/pocketphysics/sketches";
    const std::string expected = name.empty() ? "" :
        name.substr(name.size() >= 3 ? name.size()-3 : 0) == ".pp" ? name : name + ".pp";
    if (existing) {
        FILE *file = fopen((std::string(directory) + "/" + expected).c_str(), "w");
        assert(file);
        fputs("original file", file);
        fclose(file);
    }
    tw = new Typewriter(name.c_str());
    handleSaveDialogOk();
    if (name.find_first_of("/\\:") != std::string::npos || name[0] == '.') {
        assert(tw && !mb && !saves && !live_files && !current_filename[0]);
        delete tw;
        return 0;
    }
    const bool leaked = live_files != 0;
    const bool confirmation = !name.empty() && existing;
    const bool badWorkflow = (mb != nullptr) != confirmation ||
        saves != unsigned(!name.empty() && !existing) || current_filename != expected;
    if (tw) deleteTypewriter();
    delete mb;
    if (leaked) { fputs("OPEN_FILE_LEAK\n", stderr); return 51; }
    if (badWorkflow) { fputs("OVERWRITE_WORKFLOW\n", stderr); return 52; }
    puts("save callback passed");
    return 0;
}
