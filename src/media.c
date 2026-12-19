/* Native Vita backend. All media offsets come from the compiled index. */
#include <psp2/kernel/threadmgr.h>
#include <psp2/kernel/processmgr.h>
#include <math.h>
#include <psp2/audioout.h>
#include <psp2/io/fcntl.h>
#include <psp2/io/stat.h>
#include <vita2d.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "lua.h"
#include "lauxlib.h"
#define STBI_ONLY_JPEG
#define STBI_ONLY_PNG
#define STBI_NO_STDIO
#define STBI_MAX_DIMENSIONS 2048
#define STB_IMAGE_IMPLEMENTATION
#include "stb_image.h"
#define STB_VORBIS_NO_STDIO
#include "stb_vorbis.c"
#undef L
#undef R
extern void tracef(const char *fmt,...);
extern uint32_t frame;
#define MEDIA "app0:media.bin"
static uint32_t media_size;
static SceUID imgfd=-1;
extern unsigned char virtual_png[],virtual_png_end[];
extern unsigned char locales_start[],locales_end[];
static int l_locale_bytes(lua_State *L){
    lua_Integer pos=luaL_checkinteger(L,1),len=luaL_checkinteger(L,2);
    size_t size=locales_end-locales_start;
    if(pos<0 || len<0 || pos>size || len>size-pos)return luaL_error(L,"Text range");
    lua_pushlstring(L,(const char*)locales_start+pos,len);
    return 1;
}
static unsigned char *read_range(SceUID fd,int off,int len) {
    if(fd<0 || len<1 || len>12000000 || off<8 || (uint64_t)off+len>media_size) return NULL;
    unsigned char *data=malloc(len);
    if(!data) return NULL;
    int pos=0;
    while(pos<len){
        int n=sceIoPread(fd,data+pos,len-pos,(SceOff)off+pos);
        if(n<=0) {free(data);return NULL;}
        pos+=n;
    }
    return data;
}
/* Cache misses are synchronous. Eviction happens after rendering, never while a draw is in flight. */
typedef struct {int offset; uint32_t used; vita2d_texture *image; unsigned bytes;} Cache;
#define MAX_CACHE 160
static Cache cache[MAX_CACHE];
static unsigned used_bytes,loads,misses;
static int last;
static vita2d_texture *image(int off, int len){
    if(cache[last].offset==off && cache[last].image) { cache[last].used=frame; return cache[last].image; }
    int free_slot=-1;
    for(int j=0;j<MAX_CACHE;j++){
        Cache *c=cache+j;
        if(!c->image) {free_slot=j;continue;}
        if(c->offset==off) { last=j;c->used=frame;return c->image; }
    }
    if(free_slot<0) return NULL;
    int embedded=(off==-1 && virtual_png_end-virtual_png==len);
    unsigned char *data=NULL;
    if(off<=-100 && len>0 && -(int64_t)off-100+len<=locales_end-locales_start){
        data=locales_start+(-off-100);
        embedded=1;
    }else data=embedded ? virtual_png:read_range(imgfd,off,len);
    if(!data) return NULL;
    int w,h,n;
    unsigned char *pixels=stbi_load_from_memory(data,len,&w,&h,&n,4);
    if(!embedded) free(data);
    if(!pixels) {tracef("texture decode failed %d %d",off,len);return NULL;}
    vita2d_texture *tex=vita2d_create_empty_texture(w,h);
    if(!tex) {free(pixels);tracef("texture allocation failed %dx%d",w,h);return NULL;}
    void *base=vita2d_texture_get_datap(tex);
    unsigned stride=vita2d_texture_get_stride(tex);
    for(int y=0;y<h;y++) memcpy((char*)base+stride*y,pixels+4*w*y,4*w);
    free(pixels);
    vita2d_texture_set_filters(tex,SCE_GXM_TEXTURE_FILTER_LINEAR,SCE_GXM_TEXTURE_FILTER_LINEAR);
    cache[free_slot]=(Cache){off,frame,tex,(stride*h+4095)&~4095u};
    used_bytes+=cache[free_slot].bytes;
    last=free_slot;loads++;
    return tex;
}
void media_frame_end(void){
    int n=0;
    for(int i=0;i<MAX_CACHE;i++) if(cache[i].image) n++;
    if(used_bytes<36*1024*1024 && n<108) return;
    vita2d_wait_rendering_done();
    while(n>80 || used_bytes>29*1024*1024) {
        Cache *old=NULL;
        for(int i=0;i<MAX_CACHE;i++) if(cache[i].image && cache[i].used!=frame && (!old || old->used>cache[i].used)) old=cache+i;
        if(!old) break;
        used_bytes-=old->bytes; vita2d_free_texture(old->image);
        memset(old,0,sizeof(*old)); n--;
    }
}
static uint32_t tint(int rgb,int alpha){
    if(alpha>255) alpha=255;
    if(alpha<0) alpha=0;
    return (uint32_t)alpha<<24 | (rgb&255)<<16 | (rgb&0xff00) | ((rgb>>16)&255);
}
#define NUM(i) ((float)lua_tonumber(L,i))
#define INT(i) ((int)lua_tonumber(L,i))
#include "text.h"
static int l_prepare(lua_State *L){
    image(INT(1),INT(2));
    return 0;
}
static int l_blit(lua_State *L){
    float x=NUM(3),y=NUM(4),w=NUM(5),h=NUM(6);
    int alpha=INT(8);
    if(alpha<=0 || x>960 || y>544 || x+w<0 || y+h<0 || w<=0 || h<=0) return 0;
    vita2d_texture *t=image(INT(1),INT(2));
    if(!t){if(misses++<10)tracef("BLIT MISS %d",INT(1));return 0;}
    float sx=NUM(9),sy=NUM(10),sw=NUM(11),sh=NUM(12);
    if(sw<=0)sw=vita2d_texture_get_width(t);
    if(sh<=0)sh=vita2d_texture_get_height(t);
    // Carry fractional motion in the texture coordinates so the sampler can
    // interpolate even when two consecutive quads cover the same pixels.
    if(NUM(13)==0 && (x!=roundf(x) || y!=roundf(y))){
        float px=roundf(x),py=roundf(y);
        sx+=(px-x)*sw/w;sy+=(py-y)*sh/h;
        x=px;y=py;
    }
    vita2d_draw_texture_part_tint_scale_rotate(t,x+w*.5f,y+h*.5f,sx,sy,sw,sh,w/sw,h/sh,NUM(13),tint(INT(7),alpha));
    return 0;
}
static int l_rect(lua_State *L){
    if(NUM(3)>0 && NUM(4)>0) vita2d_draw_rectangle(NUM(1),NUM(2),NUM(3),NUM(4),tint(INT(5),INT(6)));
    return 0;
}
#define NS 512
#define RATE 24000
#define CHANNELS 3
#define OUTPUT_SLOTS 4
#define BLOCK_US (NS*1000000u/RATE)
typedef struct {int serial,off,len,loop,start,end,repeat,fade;} Request;
typedef struct {Request req; unsigned char *data; stb_vorbis *v; int pos,ended; float gain,step;} Sound;
/* requests is written by Lua. Each prepared slot belongs to the loader
   until the mixer swaps it for a retired sound under the same mutex. */
static Request requests[CHANNELS];
static Sound prepared[CHANNELS];
static int applied[CHANNELS],positions[CHANNELS],playing[CHANNELS];
static _Atomic int musicvol=70,sfxvol=75,running,hold_scene,audio_status;
static _Atomic unsigned outputs,output_errors,audio_errors,active_buffers[CHANNELS],opened[CHANNELS],wraps[CHANNELS];
static _Atomic unsigned late_mix,peak_mix,late_output,peak_output,peak_load,loads_done;
static _Atomic int rest_min=-1,rest_max=-1;
static SceUID mutex=-1,thread=-1,loader=-1,wake=-1;
static short pcm[OUTPUT_SLOTS][NS*4] __attribute__((aligned(64)));
static void sound_close(Sound *s){
    if(s->v) stb_vorbis_close(s->v);
    free(s->data);
    *s=(Sound){0};
}
static int load_thread(SceSize size,void *arg){
    SceUID fd=sceIoOpen(MEDIA,SCE_O_RDONLY,0);
    int serviced[CHANNELS]={0};
    while(running){
        if(sceKernelWaitSema(wake,1,NULL)<0)break;
        for(int i=0;i<CHANNELS && running;i++){
            sceKernelLockMutex(mutex,1,NULL);
            Request r=requests[i];
            if(serviced[i]==r.serial){
                sceKernelUnlockMutex(mutex,1);
                continue;
            }
            serviced[i]=r.serial;
            Sound fresh=prepared[i];
            prepared[i]=(Sound){0};
            sceKernelUnlockMutex(mutex,1);
            sound_close(&fresh);
            if(!r.off)continue;
            uint64_t start=sceKernelGetProcessTimeWide();
            fresh.req=r;
            fresh.gain=r.fade?0.f:1.f;
            fresh.step=r.fade?1.f/r.fade:0.f;
            fresh.data=read_range(fd,r.off,r.len);
            if(fresh.data){
                int err=0;
                fresh.v=stb_vorbis_open_memory(fresh.data,r.len,&err,NULL);
                if(fresh.v){
                    int full=stb_vorbis_stream_length_in_samples(fresh.v);
                    if(r.end<=0 || r.end>full)fresh.req.end=full;
                    if(r.start>0 && r.start<fresh.req.end){
                        if(stb_vorbis_seek(fresh.v,r.start))fresh.pos=r.start;
                        else audio_errors++;
                    }
                }
            }
            if(!fresh.v)audio_errors++;
            unsigned elapsed=sceKernelGetProcessTimeWide()-start;
            if(elapsed>peak_load)peak_load=elapsed;
            loads_done++;
            sceKernelLockMutex(mutex,1,NULL);
            if(requests[i].serial==r.serial){
                prepared[i]=fresh;
                fresh=(Sound){0};
            }
            sceKernelUnlockMutex(mutex,1);
            sound_close(&fresh);
        }
    }
    if(fd>=0)sceIoClose(fd);
    return 0;
}
static int audio_thread(SceSize size,void *arg){
    int port=sceAudioOutOpenPort(SCE_AUDIO_OUT_PORT_TYPE_MAIN,NS*2,48000,SCE_AUDIO_OUT_MODE_STEREO);
    if(port<0) {audio_status=port;audio_errors++;return port;}
    audio_status=1;
    Sound s[CHANNELS]={0};
    int buf[NS*2];short src[NS*2];
    int prev[2]={0};
    unsigned slot=0;
    uint64_t last_output=0;
    while(running){
        uint64_t start=sceKernelGetProcessTimeWide();
        // Keep submitted buffers intact while the hardware consumes them.
        short *dest=pcm[slot];
        slot=(slot+1)%OUTPUT_SLOTS;
        sceKernelLockMutex(mutex,1,NULL);
        for(int i=0;i<CHANNELS;i++){
            Request r=requests[i];
            if(applied[i]==r.serial)continue;
            if(!r.off){
                if(r.fade && s[i].v && !s[i].ended)s[i].step=-1.f/r.fade;
                else {s[i].ended=1;s[i].pos=0;}
            }else if(prepared[i].req.serial==r.serial){
                Sound old=s[i];s[i]=prepared[i];prepared[i]=old;
                if(s[i].v)opened[i]++;
            }else continue;
            applied[i]=r.serial;
            positions[i]=s[i].pos;playing[i]=s[i].v && !s[i].ended;
        }
        sceKernelUnlockMutex(mutex,1);
        memset(buf,0,sizeof(buf));
        for(int i=0;i<CHANNELS;i++){
            Sound *a=s+i;
            if(hold_scene && i!=2)continue;
            int fill=0;
            for(int tries=0;fill<NS && a->v && !a->ended && tries<4;tries++){
                int chunk=NS-fill;
                if(a->req.end-a->pos<chunk) chunk=a->req.end-a->pos;
                int got=chunk>0?stb_vorbis_get_samples_short_interleaved(a->v,2,src+fill*2,chunk*2):0;
                if(got<=0){
                    if(!a->req.loop){a->ended=1;break;}
                    if(a->req.repeat>=a->req.end || !stb_vorbis_seek(a->v,a->req.repeat)){
                        audio_errors++;a->ended=1;break;
                    }
                    wraps[i]++;
                    a->pos=a->req.repeat;
                }else{fill+=got;a->pos+=got;}
            }
            float vol=(i?sfxvol:musicvol)*.0085f;
            int signal=0;
            for(int j=0;j<fill;j++){
                if(a->step!=0){
                    a->gain+=a->step;
                    if(a->gain>=1) {a->gain=1;a->step=0;}
                    if(a->gain<=0) {a->gain=0;a->ended=1;break;}
                }
                int left=(int)(src[j*2]*vol*a->gain),right=(int)(src[j*2+1]*vol*a->gain);
                signal|=left|right;
                buf[j*2]+=left;buf[j*2+1]+=right;
            }
            if(signal)active_buffers[i]++;
        }
        sceKernelLockMutex(mutex,1,NULL);
        for(int i=0;i<CHANNELS;i++){
            positions[i]=s[i].pos;playing[i]=s[i].v && !s[i].ended;
        }
        sceKernelUnlockMutex(mutex,1);
        for(int j=0;j<NS;j++) for(int c=0;c<2;c++) {
            int v=buf[2*j+c]; if(v>32767)v=32767; if(v< -32768)v=-32768;
            dest[j*4+c]=(short)((prev[c]+v)/2);
            dest[j*4+2+c]=(short)v; prev[c]=v;
        }
        unsigned duration=sceKernelGetProcessTimeWide()-start;
        if(duration>peak_mix)peak_mix=duration;
        if(duration>=BLOCK_US) late_mix++;
        if(sceAudioOutOutput(port,dest)<0) {output_errors++;sceKernelDelayThread(BLOCK_US);}
        else {
            uint64_t t=sceKernelGetProcessTimeWide();
            if(last_output){
                unsigned gap=t-last_output;
                if(gap>peak_output)peak_output=gap;
                if(gap>BLOCK_US*3/2)late_output++;
            }
            last_output=t;
            int rest=sceAudioOutGetRestSample(port);
            if(rest>=0 && (rest_min<0 || rest<rest_min))rest_min=rest;
            if(rest>rest_max)rest_max=rest;
            outputs++;
        }
    }
    sceAudioOutOutput(port,NULL);
    sceAudioOutReleasePort(port);
    for(int i=0;i<CHANNELS;i++)sound_close(s+i);
    return 0;
}
static int l_voice(lua_State *L){
    int ch=INT(1);
    if(ch<0||ch>=CHANNELS||thread<0)return 0;
    Request r={0,INT(2),INT(3),lua_toboolean(L,4),NUM(5)*RATE,NUM(6)*RATE,NUM(7)*RATE,NUM(8)*RATE};
    sceKernelLockMutex(mutex,1,NULL);
    r.serial=requests[ch].serial+1;
    requests[ch]=r;
    sceKernelUnlockMutex(mutex,1);
    // A single outstanding wakeup covers all channels and rapid retriggers.
    sceKernelSignalSema(wake,1);
    return 0;
}
static int l_vol(lua_State *L){musicvol=NUM(1)*100;sfxvol=NUM(2)*100;return 0;}
static int l_hold(lua_State *L){hold_scene=lua_toboolean(L,1);return 0;}
static int l_audio(lua_State *L){
    int i=INT(1);if(i<0||i>=CHANNELS)i=0;
    int pos=0,active=0;
    if(thread>=0 && audio_status>=0){
        sceKernelLockMutex(mutex,1,NULL);
        int pending=requests[i].off && applied[i]!=requests[i].serial;
        pos=pending?requests[i].start:positions[i];
        active=pending || playing[i];
        sceKernelUnlockMutex(mutex,1);
    }
    lua_pushnumber(L,pos/(double)RATE);lua_pushboolean(L,active);return 2;
}
void media_stats(void){
    int pos=0,active=0;
    if(mutex>=0){
        sceKernelLockMutex(mutex,1,NULL);
        pos=positions[0];active=playing[0];
        sceKernelUnlockMutex(mutex,1);
    }
    tracef("MEDIA audio_buffers=%u music_sample=%d playing=%d textures=%u cache=%u misses=%u",outputs,pos,active,loads,used_bytes,misses);
    tracef("MIXER status=%d decoded=%u,%u,%u signal=%u,%u,%u loops=%u,%u,%u errors=%u output_errors=%u",
        audio_status,opened[0],opened[1],opened[2],active_buffers[0],active_buffers[1],active_buffers[2],
        wraps[0],wraps[1],wraps[2],audio_errors,output_errors);
    tracef("AUDIO_QUEUE slots=%d budget_us=%u peak_mix_us=%u late_mix=%u peak_interval_us=%u late_output=%u rest_samples=%d,%d loads=%u peak_load_us=%u",
        OUTPUT_SLOTS,BLOCK_US,peak_mix,late_mix,peak_output,late_output,rest_min,rest_max,loads_done,peak_load);
}
static SceUID start_worker(const char *name,SceKernelThreadEntry fn,int priority){
    SceUID id=sceKernelCreateThread(name,fn,priority,1024*1024,0,0,NULL);
    if(id<0)return id;
    int rc=sceKernelStartThread(id,0,NULL);
    if(rc<0){sceKernelDeleteThread(id);return rc;}
    return id;
}
int media_init(lua_State *L){
    imgfd=sceIoOpen(MEDIA,SCE_O_RDONLY,0);
    if(imgfd<0)return 0;
    char magic[8]; if(sceIoRead(imgfd,magic,8)!=8 || memcmp(magic,"DDLP1000",8)) return 0;
    media_size=sceIoLseek(imgfd,0,SCE_SEEK_END);
    lua_pushinteger(L,media_size);lua_setglobal(L,"ArchiveLength");
    lua_register(L,"prepareImage",l_prepare);
    lua_register(L,"blit",l_blit);lua_register(L,"rect",l_rect);lua_register(L,"voice",l_voice);
    lua_register(L,"mixvol",l_vol);lua_register(L,"audioState",l_audio);
    lua_register(L,"audioHold",l_hold);
    lua_register(L,"bitmapFont",l_font);lua_register(L,"typeset",l_typeset);
    lua_register(L,"languageBytes",l_locale_bytes);
    mutex=sceKernelCreateMutex("DDLP voice",0,0,NULL);
    if(mutex>=0)wake=sceKernelCreateSema("DDLP request",0,0,1,NULL);
    if(wake>=0){
        running=1;
        loader=start_worker("DDLP load",load_thread,0x10000100-5);
        if(loader>=0)thread=start_worker("DDLP audio",audio_thread,0x10000100-15);
    }
    if(thread<0){
        audio_errors++;
        audio_status=mutex<0?mutex:wake<0?wake:loader<0?loader:thread;
    }
    tracef("BACKEND voice=%08X size=%u loader=%08X",thread,media_size,loader);
    return 1;
}
void media_finish(void){
    running=0;
    if(wake>=0)sceKernelSignalSema(wake,1);
    if(thread>=0){sceKernelWaitThreadEnd(thread,NULL,NULL);sceKernelDeleteThread(thread);}
    if(loader>=0){sceKernelWaitThreadEnd(loader,NULL,NULL);sceKernelDeleteThread(loader);}
    for(int i=0;i<CHANNELS;i++)sound_close(prepared+i);
    if(wake>=0)sceKernelDeleteSema(wake);
    if(mutex>=0)sceKernelDeleteMutex(mutex);
    if(imgfd>=0)sceIoClose(imgfd);
    vita2d_wait_rendering_done();
    for(int i=0;i<MAX_CACHE;i++)if(cache[i].image)vita2d_free_texture(cache[i].image);
}
