/* Render one atlas run in one GXM draw instead of one Lua call and shader
 * setup per glyph. The original Lua layout remains the host reference. */
#include <math.h>
typedef struct {
    uint32_t key;
    float u0,v0,u1,v1,w,h,dx,dy,advance;
} Glyph;
typedef struct {
    int off,len,px;
    unsigned mask;
    Glyph g[];
} BitmapFont;

/* Use the UTF-8 bytes themselves as the key. Unmapped glyphs use '?'. */
static uint32_t text_key(const unsigned char **pos,const unsigned char *end){
    const unsigned char *p=*pos;
    uint32_t k=*p++;
    while (p<end && (*p&192)==128) k=(k<<8)|*p++;
    *pos=p;
    return k;
}
static Glyph *glyph_find(BitmapFont *f,uint32_t k){
    unsigned j=(k^(k>>13))&f->mask;
    while(f->g[j].key && f->g[j].key!=k) j=(j+1)&f->mask;
    return f->g+j;
}
static int l_font(lua_State *L){
    luaL_checktype(L,1,LUA_TTABLE);
    unsigned cap=512;
    int expected=INT(7);
    if(expected<0 || expected>8000)return luaL_error(L,"font character count");
    while(cap<expected*2)cap*=2;
    size_t bytes=sizeof(BitmapFont)+cap*sizeof(Glyph);
    BitmapFont *f=lua_newuserdatauv(L,bytes,0);
    memset(f,0,bytes);
    f->mask=cap-1;
    f->off=INT(2);f->len=INT(3);f->px=INT(4);
    float tw=NUM(5),th=NUM(6);
    int n=0;
    lua_pushnil(L);
    while(lua_next(L,1)){
        if(++n>=cap) return luaL_error(L,"font atlas overflow");
        size_t nb;
        const unsigned char *key=(const unsigned char *)lua_tolstring(L,-2,&nb);
        if(!key||!nb) return luaL_error(L,"invalid font key");
        uint32_t k=text_key(&key,key+nb);
        float m[7];
        for(int i=0;i<7;i++){
            lua_rawgeti(L,-1,i+1);m[i]=NUM(-1);lua_pop(L,1);
        }
        *glyph_find(f,k)=(Glyph){k,m[0]/tw,m[1]/th,(m[0]+m[2])/tw,(m[1]+m[3])/th,
                                  m[2],m[3],m[4],m[5],m[6]};
        lua_pop(L,1);
    }
    return 1;
}
static inline Glyph *next_glyph(BitmapFont *f,const unsigned char **p,const unsigned char *end){
    Glyph *g=glyph_find(f,text_key(p,end));
    return g->key?g:glyph_find(f,'?');
}
static int l_typeset(lua_State *L){
    BitmapFont *f=lua_touserdata(L,1);
    size_t nb=0;
    const unsigned char *str=(const unsigned char *)luaL_checklstring(L,2,&nb);
    const unsigned char *p=str,*end=str+nb;
    float sc=NUM(3)/f->px;
    float extent=0;
    unsigned count=0;
    while(p<end){extent+=next_glyph(f,&p,end)->advance;count++;}
    if(lua_gettop(L)==3){lua_pushnumber(L,extent*sc);return 1;}
    float x=NUM(4),y=NUM(5),maxWidth=NUM(8);
    int alpha=INT(9);
    if(maxWidth>0 && extent*sc>maxWidth)sc=maxWidth/extent;
    x-=extent*sc*NUM(7);
    if(!count || sc<=0 || alpha<=0 || y>600 || y< -120 || x>960 || x+extent*sc< -24)return 0;
    vita2d_texture *tex=image(f->off,f->len);
    if(!tex){if(misses++<10)tracef("BLIT MISS font %d",f->off);return 0;}
    typedef vita2d_texture_vertex Vertex;
    if(count>4000 || 6*count*sizeof(Vertex)+32768>vita2d_pool_free_space()){
        if(misses++<10)tracef("BLIT MISS text pool %u",count);
        return 0;
    }
    Vertex *start=vita2d_pool_memalign(6*count*sizeof(Vertex),16),*v=start;
    if(!start)return 0;
    float base=y+f->px*sc*.83f;
    p=str;
    while(p<end){
        uint8_t c=*p;
        Glyph *g=next_glyph(f,&p,end);
        if(c!=' ' && c!='\r' && c!='\n'){
            float l=floorf(x+g->dx*sc+.5f),t=floorf(base+g->dy*sc+.5f);
            float r=l+floorf(g->w*sc+.5f),b=t+floorf(g->h*sc+.5f);
            Vertex tl={l,t,.5f,g->u0,g->v0},tr={r,t,.5f,g->u1,g->v0};
            Vertex bl={l,b,.5f,g->u0,g->v1},br={r,b,.5f,g->u1,g->v1};
            v[0]=tl;v[1]=tr;v[2]=bl;v[3]=bl;v[4]=tr;v[5]=br;v+=6;
        }
        x+=g->advance*sc;
    }
    if(v!=start)vita2d_draw_array_textured(tex,SCE_GXM_PRIMITIVE_TRIANGLES,start,v-start,tint(INT(6),alpha));
    lua_pushnumber(L,x);
    return 1;
}
