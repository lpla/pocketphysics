#ifndef PP_WORLD_LOAD_VALIDATION_H
#define PP_WORLD_LOAD_VALIDATION_H
#include "Circle.h"
#include <malloc.h>
#include <sys/stat.h>
#include <cerrno>
#include <initializer_list>

// A separate, post-replay protocol: these file operations are excluded from
// the ordinary interaction timings and run only on an isolated emulated card.
struct PPLoadSnapshot {
    void *physics;
    unsigned counts[4], gravity[2];
    void *objects[MAX_THINGS][5];
    unsigned states[MAX_THINGS][7];
};
static PPLoadSnapshot ppLoadBefore, ppLoadAfter;

static void ppLoadSnapshot(World &w, PPLoadSnapshot &s)
{
    memset(&s,0,sizeof(s));
    b2World *physics=w.ppRuntimePhysicsWorld();
    s.physics=physics;
    s.counts[0]=w.getNThings(); s.counts[1]=physics->GetBodyCount();
    s.counts[2]=physics->GetJointCount(); s.counts[3]=w.ppRuntimeHasMouseJoint();
    float32 gx,gy; w.getGravity(&gx,&gy);
    memcpy(&s.gravity[0],&gx,4); memcpy(&s.gravity[1],&gy,4);
    for(int i=0;i<w.getNThings();++i)
    {
        Thing *t=w.getThing(i); s.objects[i][0]=t; s.objects[i][1]=t->getb2Body();
        if(t->getShape()==Thing::Pin)
        {
            Pin *p=static_cast<Pin*>(t);
            s.objects[i][2]=p->getb2Joint();
            s.objects[i][3]=p->getThing(1); s.objects[i][4]=p->getThing(2);
        }
        else if(t->getb2Body())
        {
            b2Body *b=t->getb2Body();
            b2Vec2 p=b->GetPosition(),v=b->GetLinearVelocity();
            float32 values[]={p.x,p.y,v.x,v.y,b->GetAngle(),b->GetAngularVelocity()};
            memcpy(s.states[i],values,sizeof(values));
            s.states[i][6]=b->IsSleeping();
        }
    }
}

static bool ppLoadPhysical(World &w,int count)
{
    if(w.getNThings()!=count || w.ppRuntimeHasMouseJoint()) return false;
    unsigned pins=0;
    for(int i=0;i<count;++i)
    {
        Thing *t=w.getThing(i);
        if(t->getShape()==Thing::Pin)
        {
            Pin *p=static_cast<Pin*>(t);
            if(!p->getThing(1) || !p->getb2Joint() ||
               p->getb2Joint()->GetBody1()!=p->getThing(1)->getb2Body()) return false;
            if(p->getThing(2) && p->getb2Joint()->GetBody2()!=p->getThing(2)->getb2Body())
                return false;
            ++pins;
        }
        else if(!t->getb2Body() || !t->getb2Body()->GetShapeList() ||
                t->getb2Body()->IsFrozen()) return false;
    }
    return w.ppRuntimePhysicsWorld()->GetJointCount()==int(pins) &&
           w.ppRuntimePhysicsWorld()->GetBodyCount()==count-int(pins)+2;
}

static bool ppLoadWrite(const char *xml)
{
    FILE *f=fopen("data/pocketphysics/sketches/native-case.pp","w");
    if(!f) return false;
    bool ok=fputs(xml,f)>=0;
    if(fclose(f)) ok=false;
    return ok;
}

static bool ppLoadCase(const char *xml,bool expected,int count,
                       double gravityX=0,double gravityY=DEFAULT_GRAVITY)
{
    World w(768,576);
    Circle *circle=new Circle(Thing::Dynamic,Thing::User);
    circle->setPosition(50,60); circle->setRadius(7);
    if(!w.add(circle) || !w.makePhysical(circle)) return false;
    Pin *pin=new Pin(50,60); pin->setThing(1,circle);
    if(!w.add(pin) || !w.makePhysical(pin)) return false;
    w.setGravity(float32(0.25),float32(3));
    w.grab(circle,50,60);
    ppLoadSnapshot(w,ppLoadBefore);
    char filename[]="native-case.pp";
    if(xml) { if(!ppLoadWrite(xml)) return false; }
    else remove("data/pocketphysics/sketches/native-case.pp");
    bool loaded=w.load(filename);
    if(loaded!=expected) return false;
    if(!expected)
    {
        ppLoadSnapshot(w,ppLoadAfter);
        return memcmp(&ppLoadBefore,&ppLoadAfter,sizeof(ppLoadBefore))==0;
    }
    if(!ppLoadPhysical(w,count)) return false;
    float32 gx,gy;
    w.getGravity(&gx,&gy);
    if(gx!=float32(gravityX) || gy!=float32(gravityY)) return false;
    for(int repeat=0;repeat<3;++repeat)
    {
        w.reset(true); if(!ppLoadPhysical(w,count)) return false;
        w.step(); w.reset(true);
        char saved[]="native-roundtrip.pp",thumbnail[]="native-fixture";
        if(!w.save(saved,thumbnail)) return false;
        if(!w.load(saved) || !ppLoadPhysical(w,count)) return false;
        float32 restoredX,restoredY;
        w.getGravity(&restoredX,&restoredY);
        if(restoredX!=gx || restoredY!=gy) return false;
    }
    return true;
}

static unsigned ppValidateWorldLoad(bool available,void (*emit)(const char*))
{
    struct Case {
        const char *name,*xml;
        bool expected;
        int count;
        double gravityX=0,gravityY=DEFAULT_GRAVITY;
    };
    const Case cases[]={
        {"missing",nullptr,false,0},
        {"damaged","<ppsketch><world>",false,0},
        {"empty","<ppsketch><world/></ppsketch>",true,0},
        {"id50","<world><circle id=\"50\" type=\"dynamic\" x=\"100\" y=\"100\" radius=\"7\"/></world>",true,1},
        {"saved-pin","<world><circle id=\"1\" type=\"dynamic\" x=\"100\" y=\"100\" radius=\"7\"/><pin x=\"100\" y=\"100\"><pinned_thing id=\"1\"/><pinned_thing id=\"0\"/></pin></world>",true,2},
        {"forward-pin","<world><pin x=\"100\" y=\"100\"><pinned_thing id=\"1\"/><pinned_thing id=\"50\"/></pin><circle id=\"50\" type=\"solid\" x=\"100\" y=\"100\" radius=\"7\"/><circle id=\"1\" type=\"dynamic\" x=\"100\" y=\"100\" radius=\"7\"/></world>",true,3},
        {"invalid-id","<world><circle id=\"51\" type=\"dynamic\" x=\"100\" y=\"100\" radius=\"7\"/></world>",false,0},
        {"invalid-radius","<world><circle id=\"1\" type=\"dynamic\" x=\"100\" y=\"100\" radius=\"0\"/></world>",false,0},
        {"outside","<world><circle id=\"1\" type=\"dynamic\" x=\"16000\" y=\"100\" radius=\"7\"/></world>",false,0},
        {"gravity","<world gravity_x=\"nan\"/>",false,0},
        {"dangling-pin","<world><pin x=\"100\" y=\"100\"><pinned_thing id=\"1\"/><pinned_thing id=\"0\"/></pin></world>",false,0},
        {"open-line","<world><polygon id=\"1\" type=\"dynamic\" x=\"100\" y=\"100\" closed=\"0\"><vertex x=\"0\" y=\"0\"/><vertex x=\"20\" y=\"10\"/></polygon></world>",true,1},
        {"closed-polygon","<world><polygon id=\"1\" type=\"dynamic\" x=\"100\" y=\"100\" closed=\"1\"><vertex x=\"0\" y=\"0\"/><vertex x=\"20\" y=\"0\"/><vertex x=\"20\" y=\"20\"/><vertex x=\"0\" y=\"20\"/></polygon></world>",true,1},
        {"crossing","<world><polygon id=\"1\" type=\"dynamic\" x=\"100\" y=\"100\" closed=\"1\"><vertex x=\"0\" y=\"0\"/><vertex x=\"20\" y=\"20\"/><vertex x=\"0\" y=\"20\"/><vertex x=\"20\" y=\"0\"/></polygon></world>",false,0},
        {"custom-gravity","<world gravity_x=\"-257.0000152587890625\" gravity_y=\"129.0000152587890625\"/>",
         true,0,129.0000152587890625,-257.0000152587890625},
    };
    bool directories=available;
    for(const char *path : {"data","data/pocketphysics","data/pocketphysics/sketches"})
        if(mkdir(path,0777) && errno!=EEXIST) directories=false;
    unsigned failures=0,executed=0;
    int before=mallinfo().uordblks,highest=before;
    char line[200];
    for(const Case &c : cases)
    {
        bool pass=directories && ppLoadCase(c.xml,c.expected,c.count,c.gravityX,c.gravityY);
        ++executed; if(!pass) ++failures;
        int used=mallinfo().uordblks; if(used>highest) highest=used;
        snprintf(line,sizeof(line),"PPLOAD,%s,%s,%u,%d;",PP_RUNTIME_LABEL,c.name,unsigned(pass),used);
        emit(line);
    }
    char dense[8192]; size_t used=snprintf(dense,sizeof(dense),"<world>");
    for(int i=1;i<=MAX_THINGS;++i)
        used+=snprintf(dense+used,sizeof(dense)-used,"<circle id=\"%d\" type=\"dynamic\" x=\"%d\" y=\"%d\" radius=\"7\"/>",i,100+20*((i-1)%10),100+20*((i-1)/10));
    snprintf(dense+used,sizeof(dense)-used,"</world>");
    bool pass=directories && ppLoadCase(dense,true,MAX_THINGS);
    ++executed; if(!pass) ++failures;
    int after=mallinfo().uordblks; if(after>highest) highest=after;
    snprintf(line,sizeof(line),"PPLOAD,%s,capacity,%u,%d;",PP_RUNTIME_LABEL,unsigned(pass),after); emit(line);
    // This reports retained allocator bytes after cases. It is deliberately
    // not a transient high-water measurement of the staged world.
    snprintf(line,sizeof(line),"PPLOADSUMMARY,%s,%u,%u,%d,%d,%d;",PP_RUNTIME_LABEL,executed,failures,before,after,highest); emit(line);
    return failures;
}
#endif
