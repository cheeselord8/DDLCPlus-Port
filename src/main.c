#include <psp2/kernel/processmgr.h>
#include <psp2/kernel/threadmgr.h>
#include <psp2/ctrl.h>
#include <psp2/touch.h>
#include <psp2/display.h>
#include <psp2/io/stat.h>
#include <psp2/io/fcntl.h>
#include <psp2/rtc.h>
#include <vita2d.h>
#include <lua.h>
#include <lualib.h>
#include <lauxlib.h>
#include <string.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <stdarg.h>
#ifdef QA
#define DIR "ux0:data/DDLPQ0001"
#else
#define DIR "ux0:data/DDLP00001"
#endif
unsigned int _newlib_heap_size_user=128*1024*1024;
unsigned int sceUserMainThreadStackSize=2*1024*1024;
uint32_t frame;
extern unsigned char game_start[],game_end[];
extern int media_init(lua_State *L);
extern void media_finish(void), media_frame_end(void), media_stats(void);
static FILE *logfile;
static double now(void){return sceKernelGetProcessTimeWide()/1000000.0;}
void tracef(const char *fmt,...){
    if(!logfile)return;
    va_list ap;va_start(ap,fmt);
    fprintf(logfile,"%.3f frame=%u ",now(),frame);
    vfprintf(logfile,fmt,ap);fputc('\n',logfile);fflush(logfile);
    va_end(ap);
}
static int l_log(lua_State *L){tracef("%s",luaL_checkstring(L,1));return 0;}
static int l_wall(lua_State *L){
    SceDateTime t={0};sceRtcGetCurrentClockLocalTime(&t);
    char stamp[60];snprintf(stamp,sizeof(stamp),"%04u-%02u-%02u  %02u:%02u",t.year,t.month,t.day,t.hour,t.minute);
    lua_pushstring(L,stamp);lua_pushinteger(L,t.hour);lua_pushinteger(L,t.minute);lua_pushinteger(L,t.second);return 4;
}
static uint32_t checksum(const char *data,unsigned len){
    uint32_t h=2166136261u;
    for(unsigned i=0;i<len;i++)h=(h^(unsigned char)data[i])*16777619u;
    return h;
}
static int path(char *dest,const char *name,int suffix){
    if(!name||!name[0]||strlen(name)>18||strspn(name,"abcdefghijklmnopqrstuvwxyz0123456789")!=strlen(name))return 0;
    snprintf(dest,128,DIR "/%s%s",name,suffix==0?".sav":suffix==1?".bak":".new");
    return 1;
}
static int l_write(lua_State *L){
    char dest[128],bak[128],tmp[128];
    const char *name=luaL_checkstring(L,1);
    size_t sz; const char *data=luaL_checklstring(L,2,&sz);
    int ok=0;
    if(path(dest,name,0)&&path(bak,name,1)&&path(tmp,name,2)&&sz>0&&sz<=2000000){
        SceUID fd=sceIoOpen(tmp,SCE_O_WRONLY|SCE_O_CREAT|SCE_O_TRUNC,0666);
        if(fd>=0){
            uint32_t header[2]={sz,checksum(data,sz)};
            ok=sceIoWrite(fd,header,8)==8 && sceIoWrite(fd,data,sz)==(int)sz;
            if(ok)sceIoSyncByFd(fd,0);
            sceIoClose(fd);
            if(ok){
                SceIoStat st;
                if(sceIoGetstat(dest,&st)>=0 && lua_toboolean(L,3)){
                    /* The current file failed validation on load. Keep the
                       known-good backup while replacing the damaged copy. */
                    ok=sceIoRemove(dest)>=0;
                }else if(sceIoGetstat(dest,&st)>=0){
                    sceIoRemove(bak);
                    ok=sceIoRename(dest,bak)>=0;
                }
                if(ok)ok=sceIoRename(tmp,dest)>=0;
            }
        }
    }
    if(!ok)tracef("WRITE ERROR %s",name);
    lua_pushboolean(L,ok);return 1;
}
static int l_read(lua_State *L){
    char dest[128];
    for(int j=lua_toboolean(L,2)?1:0;j<2;j++){
        if(!path(dest,luaL_checkstring(L,1),j))break;
        SceUID fd=sceIoOpen(dest,SCE_O_RDONLY,0);
        if(fd<0)continue;
        uint32_t h[2];
        if(sceIoRead(fd,h,8)==8 && h[0]>0 && h[0]<=2000000){
            char *data=malloc(h[0]);
            if(data && sceIoRead(fd,data,h[0])==(int)h[0] && checksum(data,h[0])==h[1]){
                sceIoClose(fd);lua_pushlstring(L,data,h[0]);free(data);
                lua_pushboolean(L,j);return 2;
            }
            free(data);
        }
        sceIoClose(fd);
    }
    lua_pushnil(L);return 1;
}
static int fatal(lua_State *L){
    const char *s=lua_tostring(L,-1);
    tracef("ERROR %s",s?s:"runtime");
    if(logfile)fclose(logfile);
    sceKernelExitProcess(1);return 1;
}
static void openlibs(lua_State *L){
    const luaL_Reg libs[]={{"_G",luaopen_base},{"string",luaopen_string},{"math",luaopen_math},{"table",luaopen_table},{"utf8",luaopen_utf8},{NULL,NULL}};
    for(const luaL_Reg *lib=libs;lib->name;lib++){luaL_requiref(L,lib->name,lib->func,1);lua_pop(L,1);}
    lua_register(L,"alog",l_log);lua_register(L,"walltime",l_wall);lua_register(L,"writefile",l_write);lua_register(L,"readfile",l_read);
}
#ifdef QA
// Check real GPU output. Only sample an uninterrupted, stable title screen.
// The three regions cover the front portrait, the logo and the dotted sky.
static void sample_title(lua_State *L,double t){
    static unsigned frames,changes[3],previous[3],slow,worst;
    static double start,prev;
    lua_getglobal(L,"U");
    int title=0;
    if(lua_istable(L,-1)){
        lua_getfield(L,-1,"page");
        const char *page=lua_tostring(L,-1);
        title=page && !strcmp(page,"title");
        lua_pop(L,1);
    }
    lua_pop(L,1);
    if(!title){frames=0;return;}
    if(frames>=607)return;
    if(++frames<7)return;
    vita2d_wait_rendering_done();
    const uint32_t *fb=vita2d_get_current_fb();
    if(!fb)return;
    const unsigned origin[3][2]={{681,113},{50,62},{810,28}};
    if(frames==7){start=t;worst=slow=0;memset(changes,0,sizeof(changes));}
    else{
        unsigned us=(t-prev)*1e6+.5;
        if(us>worst)worst=us;
        if(us>25000)slow++;
    }
    prev=t;
    for(int r=0;r<3;r++){
        unsigned hash=2166136261u;
        for(int y=0;y<60;y+=5)for(int x=0;x<65;x+=5)
            hash=(hash^fb[(origin[r][1]+y)*960+origin[r][0]+x])*16777619u;
        if(frames>7 && previous[r]!=hash)changes[r]++;
        previous[r]=hash;
    }
    if(frames==127 || frames==607)
        tracef("MOTION frames=%u elapsed_ms=%.2f portrait_changes=%u logo_changes=%u dots_changes=%u over_25ms=%u worst_us=%u",
            frames-7,(t-start)*1000,changes[0],changes[1],changes[2],slow,worst);
}
#endif
int main(void){
    sceIoMkdir(DIR,0777);
    logfile=fopen(DIR "/session.log","w");
    tracef("START %s build=%s",DIR,BUILD);
    tracef("REVISION motion-audio-r1");
    vita2d_init_advanced(2*1024*1024);
    vita2d_set_clear_color(RGBA8(17,24,44,255));
    vita2d_texture_set_alloc_memblock_type(SCE_KERNEL_MEMBLOCK_TYPE_USER_RW_UNCACHE);
    sceCtrlSetSamplingMode(SCE_CTRL_MODE_ANALOG);
    sceTouchSetSamplingState(SCE_TOUCH_PORT_FRONT,SCE_TOUCH_SAMPLING_STATE_START);
    lua_State *L=luaL_newstate();if(!L)return 1;
    lua_atpanic(L,fatal);
    openlibs(L);
    if(!media_init(L)){tracef("Invalid media archive");return 2;}
    lua_pushstring(L,BUILD);lua_setglobal(L,"Version");
    lua_pushnumber(L,now());lua_setglobal(L,"T");
    if(luaL_loadbuffer(L,(const char*)game_start,game_end-game_start,"@ddlp.lua")!=LUA_OK || lua_pcall(L,0,0,0)!=LUA_OK)return fatal(L);
    tracef("READY memory_kb=%d",lua_gc(L,LUA_GCCOUNT));
    double start=now(),prev=start;
    uint32_t pressed=0;int lastTouch=0;uint32_t startframe=0;
    for(;;){
        SceCtrlData pad={0};SceTouchData touch={0};
        sceCtrlPeekBufferPositive(0,&pad,1);
        sceTouchPeek(SCE_TOUCH_PORT_FRONT,&touch,1);
        uint32_t b=pad.buttons&0xf3f9;
        if(pad.lx<48)b|=SCE_CTRL_LEFT;
        if(pad.lx>207)b|=SCE_CTRL_RIGHT;
        if(pad.ly<48)b|=SCE_CTRL_UP;
        if(pad.ly>207)b|=SCE_CTRL_DOWN;
        if(pad.buttons&SCE_CTRL_INTERCEPTED)b=pressed;
        int tap=touch.reportNum>0;
        int tx=tap?touch.report[0].x/2:-1,ty=tap?touch.report[0].y/2:-1;
        double t=now();
        if(b!=pressed||tap!=lastTouch) tracef("INPUT held=%04X new=%04X touch=%d,%d",b,b&~pressed,tx,ty);
        vita2d_start_drawing();vita2d_clear_screen();
        lua_getglobal(L,"tick");
        lua_pushnumber(L,t);lua_pushnumber(L,t-prev);
        lua_pushinteger(L,b&~pressed);lua_pushinteger(L,b);
        lua_pushinteger(L,tx);lua_pushinteger(L,ty);lua_pushboolean(L,tap&&!lastTouch);
        int result=lua_pcall(L,7,1,0);
        vita2d_end_drawing();vita2d_swap_buffers();
        if(result!=LUA_OK)return fatal(L);
        int exit=lua_toboolean(L,-1);lua_pop(L,1);
#ifdef QA
        sample_title(L,t);
#endif
        prev=t;pressed=b;lastTouch=tap;frame++;
        media_frame_end();
        if(exit)break;
        if(t-start>=15.0){
            tracef("TIMING seconds=%.3f frames=%u fps=%.2f lua_kb=%d",t-start,frame-startframe,(frame-startframe)/(t-start),lua_gc(L,LUA_GCCOUNT));
            media_stats();start=t;startframe=frame;
        }
    }
    media_stats();media_finish();lua_close(L);vita2d_fini();tracef("EXIT");
    if(logfile)fclose(logfile);
    sceKernelExitProcess(0);return 0;
}
