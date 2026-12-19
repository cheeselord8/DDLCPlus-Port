/* Native Vita backend. All media offsets come from the compiled index. */
#include <psp2/kernel/threadmgr.h>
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
static int l_blit(lua_State *L){
    float x=NUM(3),y=NUM(4),w=NUM(5),h=NUM(6);
    int alpha=INT(8);
    if(alpha<=0 || x>960 || y>544 || x+w<0 || y+h<0 || w<=0 || h<=0) return 0;
    vita2d_texture *t=image(INT(1),INT(2));
    if(!t){if(misses++<10)tracef("BLIT MISS %d",INT(1));return 0;}
    float sx=NUM(9),sy=NUM(10),sw=NUM(11),sh=NUM(12);
    if(sw<=0)sw=vita2d_texture_get_width(t);
    if(sh<=0)sh=vita2d_texture_get_height(t);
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
typedef struct {int serial,off,len,loop,start,end,repeat,fade;} Request;
typedef struct {Request req; unsigned char *data; stb_vorbis *v; int pos,full; float gain,step;} Sound;
static Request requests[CHANNELS];
static volatile int positions[CHANNELS],playing[CHANNELS],musicvol=70,sfxvol=75,running;
static volatile unsigned outputs,output_errors,audio_errors,active_buffers[CHANNELS],opened[CHANNELS],wraps[CHANNELS];
static volatile int audio_status,hold_scene;
static SceUID mutex=-1,thread=-1;
static void sound_close(Sound *s){
    if(s->v) stb_vorbis_close(s->v);
    free(s->data);
    s->data=NULL;s->v=NULL;
}
static int audio_thread(SceSize size,void *arg){
    int port=sceAudioOutOpenPort(SCE_AUDIO_OUT_PORT_TYPE_MAIN,NS*2,48000,SCE_AUDIO_OUT_MODE_STEREO);
    if(port<0) {audio_status=port;audio_errors++;return port;}
    SceUID fd=sceIoOpen(MEDIA,SCE_O_RDONLY,0);
    if(fd<0) {audio_status=fd;audio_errors++;sceAudioOutReleasePort(port);return fd;}
    audio_status=1;
    Sound s[CHANNELS]={0};
    int buf[NS*2];short src[NS*2],dest[NS*4];
    int prev[2]={0};
    while(running){
        Request snapshot[CHANNELS];
        sceKernelLockMutex(mutex,1,NULL);memcpy(snapshot,requests,sizeof(snapshot));sceKernelUnlockMutex(mutex,1);
        memset(buf,0,sizeof(buf));
        for(int i=0;i<CHANNELS;i++){
            Sound *a=s+i;
            Request r=snapshot[i];
            if(a->req.serial!=r.serial){
                if(!r.off && r.fade && a->v){
                    a->req.serial=r.serial; a->step=-1.f/r.fade;
                }else{
                    sound_close(a);
                    a->req=r;a->pos=0;a->gain=r.fade?0.f:1.f;a->step=r.fade?1.f/r.fade:0.f;
                    if(r.off && (a->data=read_range(fd,r.off,r.len))){
                        int err=0;
                        a->v=stb_vorbis_open_memory(a->data,r.len,&err,NULL);
                        if(a->v){
                            a->full=stb_vorbis_stream_length_in_samples(a->v);
                            if(a->req.end<=0 || a->req.end>a->full) a->req.end=a->full;
                            opened[i]++;
                            if(r.start>0 && r.start<a->req.end){
                                if(stb_vorbis_seek(a->v,r.start)) a->pos=r.start;
                                else audio_errors++;
                            }
                        }
                    }
                    if(r.off && !a->v) audio_errors++;
                }
            }
            if(hold_scene && i!=2)continue;
            int fill=0;
            for(int tries=0;fill<NS && a->v && tries<4;tries++){
                int chunk=NS-fill;
                if(a->req.end-a->pos<chunk) chunk=a->req.end-a->pos;
                int got=chunk>0?stb_vorbis_get_samples_short_interleaved(a->v,2,src+fill*2,chunk*2):0;
                if(got<=0){
                    if(!a->req.loop){sound_close(a);break;}
                    if(a->req.repeat>=a->req.end || !stb_vorbis_seek(a->v,a->req.repeat)){
                        audio_errors++;sound_close(a);break;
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
                    if(a->gain<=0) {a->gain=0;sound_close(a);break;}
                }
                int left=(int)(src[j*2]*vol*a->gain),right=(int)(src[j*2+1]*vol*a->gain);
                signal|=left|right;
                buf[j*2]+=left;buf[j*2+1]+=right;
            }
            if(signal)active_buffers[i]++;
            positions[i]=a->pos;playing[i]=a->v!=NULL;
        }
        for(int j=0;j<NS;j++) for(int c=0;c<2;c++) {
            int v=buf[2*j+c]; if(v>32767)v=32767; if(v< -32768)v=-32768;
            dest[j*4+c]=(short)((prev[c]+v)/2);
            dest[j*4+2+c]=(short)v; prev[c]=v;
        }
        if(sceAudioOutOutput(port,dest)<0) {output_errors++;sceKernelDelayThread(21000);} else outputs++;
    }
    for(int i=0;i<CHANNELS;i++)sound_close(s+i);
    sceIoClose(fd);sceAudioOutReleasePort(port);return 0;
}
static int l_voice(lua_State *L){
    int ch=INT(1);
    if(ch<0||ch>=CHANNELS||mutex<0)return 0;
    sceKernelLockMutex(mutex,1,NULL);
    requests[ch]=(Request){requests[ch].serial+1,INT(2),INT(3),lua_toboolean(L,4),NUM(5)*RATE,NUM(6)*RATE,NUM(7)*RATE,NUM(8)*RATE};
    sceKernelUnlockMutex(mutex,1);
    return 0;
}
static int l_vol(lua_State *L){musicvol=NUM(1)*100;sfxvol=NUM(2)*100;return 0;}
static int l_hold(lua_State *L){hold_scene=lua_toboolean(L,1);return 0;}
static int l_audio(lua_State *L){
    int i=INT(1);if(i<0||i>=CHANNELS)i=0;
    lua_pushnumber(L,positions[i]/(double)RATE);lua_pushboolean(L,playing[i]);return 2;
}
void media_stats(void){
    tracef("MEDIA audio_buffers=%u music_sample=%d playing=%d textures=%u cache=%u misses=%u",outputs,positions[0],playing[0],loads,used_bytes,misses);
    tracef("MIXER status=%d decoded=%u,%u,%u signal=%u,%u,%u loops=%u,%u,%u errors=%u output_errors=%u",
        audio_status,opened[0],opened[1],opened[2],active_buffers[0],active_buffers[1],active_buffers[2],
        wraps[0],wraps[1],wraps[2],audio_errors,output_errors);
}
int media_init(lua_State *L){
    imgfd=sceIoOpen(MEDIA,SCE_O_RDONLY,0);
    if(imgfd<0)return 0;
    char magic[8]; if(sceIoRead(imgfd,magic,8)!=8 || memcmp(magic,"DDLP1000",8)) return 0;
    media_size=sceIoLseek(imgfd,0,SCE_SEEK_END);
    lua_pushinteger(L,media_size);lua_setglobal(L,"ArchiveLength");
    lua_register(L,"blit",l_blit);lua_register(L,"rect",l_rect);lua_register(L,"voice",l_voice);
    lua_register(L,"mixvol",l_vol);lua_register(L,"audioState",l_audio);
    lua_register(L,"audioHold",l_hold);
    lua_register(L,"bitmapFont",l_font);lua_register(L,"typeset",l_typeset);
    lua_register(L,"languageBytes",l_locale_bytes);
    mutex=sceKernelCreateMutex("DDLP voice",0,0,NULL);
    if(mutex>=0){
        running=1;
        thread=sceKernelCreateThread("DDLP audio",audio_thread,0x10000100-15,1024*1024,0,0,NULL);
        if(thread>=0){
            int rc=sceKernelStartThread(thread,0,NULL);
            if(rc<0){audio_errors++;audio_status=rc;sceKernelDeleteThread(thread);thread=-1;}
        }else {audio_errors++;audio_status=thread;}
    }
    else {audio_errors++;audio_status=mutex;}
    tracef("BACKEND voice=%08X size=%u",thread,media_size);
    return 1;
}
void media_finish(void){
    running=0;
    if(thread>=0){sceKernelWaitThreadEnd(thread,NULL,NULL);sceKernelDeleteThread(thread);}
    if(mutex>=0)sceKernelDeleteMutex(mutex);
    if(imgfd>=0)sceIoClose(imgfd);
    vita2d_wait_rendering_done();
    for(int i=0;i<MAX_CACHE;i++)if(cache[i].image)vita2d_free_texture(cache[i].image);
}
