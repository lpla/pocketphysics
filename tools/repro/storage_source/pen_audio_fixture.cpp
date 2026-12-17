#include <initializer_list>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>

using u8 = uint8_t;
using s8 = int8_t;
using u16 = uint16_t;
using s16 = int16_t;
using u32 = uint32_t;
struct Wav {};
class Sample;
Sample *smp_crayon, *smp_click, *smp_play, *smp_del;
enum SoundFormat { SoundFormat_16Bit, SoundFormat_8Bit };
enum { SOUND_16BIT=1, SOUND_8BIT=0 };
struct Playback {
    const void *data;
    u32 bytes;
    int channel;
    bool repeats;
    u16 point;
} last;
int stops;
void soundEnable() {}
void soundKill(int id) { assert(id==0); ++stops; }
void DC_FlushAll() {}
int soundPlaySampleChannel(int channel,const void *data,SoundFormat format,u32 bytes,
                           u16 hz,u8 volume,u8 pan,bool loop,u16 point) {
    assert(format==SoundFormat_16Bit && hz==16381 && volume==127 && pan==64);
    last={data,bytes,channel,loop,point};
    return channel;
}
bool failLoop;
void *allocateLoop(void *pointer,size_t n) {
    return failLoop ? nullptr : realloc(pointer,n);
}
u32 sound_pen_raw_size, sound_play_raw_size, sound_click_raw_size, sound_del_raw_size;
void *sound_pen_raw, *sound_play_raw, *sound_click_raw, *sound_del_raw;
#define realloc allocateLoop
// PP_METHODS
#undef realloc
void Sample::calcRelnoteAndFinetune(u32 hz) { assert(hz == 16381); }

void *raw(const char *filename,u32 &size) {
    FILE *f=fopen(filename,"rb");
    assert(f && !fseek(f,0,SEEK_END));
    size=ftell(f);
    rewind(f);
    void *data=malloc(size);
    assert(data && fread(data,1,size,f)==size && !fclose(f));
    return data;
}

int main() {
    for(bool fail : {false,true}) {
        failLoop=fail;
        sound_pen_raw=raw("sound_pen.raw",sound_pen_raw_size);
        sound_play_raw=raw("sound_play.raw",sound_play_raw_size);
        sound_click_raw=raw("sound_click.raw",sound_click_raw_size);
        sound_del_raw=raw("sound_del.raw",sound_del_raw_size);
        loadSamples();
        CommandPlaySample(smp_crayon,48,255,0);
        assert(last.channel==0 && last.repeats==!fail);
        assert(!memcmp(last.data,sound_pen_raw,sound_pen_raw_size));
        if(!fail) {
            assert(last.point==779 && last.bytes==56092);
            auto original=static_cast<s16 *>(sound_pen_raw);
            auto pcm=static_cast<const s16 *>(last.data);
            for(unsigned i=0;i<14023;++i) assert(pcm[15581+i]==original[15580-i]);
        } else assert(last.point==0 && last.bytes==sound_pen_raw_size);
        CommandPlaySample(smp_del,48,255,1);
        assert(!last.repeats && last.channel==1 && last.bytes==sound_del_raw_size);
        stops=0;
        CommandStopSample(0);
        CommandStopSample(0);
        assert(stops==1);
        for(auto *sample : {smp_click,smp_play}) {
            CommandPlaySample(sample);
            assert(!last.repeats && !last.point && last.bytes==sample->getSize());
        }
        CommandStopSample(0);
        assert(stops==2);
        delete smp_click;
        delete smp_play;
        delete smp_del;
        delete smp_crayon;
    }
    puts("Pen PCM loop, one-shot effects, channel stop and allocation fallback passed.");
}
