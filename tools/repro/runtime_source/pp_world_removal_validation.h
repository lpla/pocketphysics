#ifndef PP_WORLD_REMOVAL_VALIDATION_H
#define PP_WORLD_REMOVAL_VALIDATION_H

#include "Circle.h"

// The host fixture and native replay supply read-only physics/mouse observers.
// All mutations below use actual public application methods.
#define PP_REMOVAL_CHECK(condition) do { if(!(condition)) return false; } while(0)

static const char *const ppRemovalCases[] = {
    "capacity-first", "capacity-middle", "capacity-last", "direct-pin",
    "pin-graph-first", "pin-graph-second", "pin-before-body", "dragged-body",
    "other-drag", "deferred-delete", "deferred-pin", "queue-capacity",
    "nonmember", "unphysical-drag", "deferred-direct-pin", "repeated-graphs",
    "destructor-graph"
};
static const unsigned ppRemovalCaseCount = sizeof(ppRemovalCases)/sizeof(ppRemovalCases[0]);

static Circle *ppRemovalCircle(World &w, int index)
{
    Circle *c = new Circle(Thing::Dynamic,Thing::User);
    c->setPosition(80+20*(index%10),80+20*(index/10));
    c->setRadius(5);
    if(!w.add(c)) { delete c; return 0; }
    if(!w.makePhysical(c)) { w.remove(c); delete c; return 0; }
    return c;
}

static Pin *ppRemovalPin(World &w, Thing *a, Thing *b=0)
{
    Pin *p = new Pin(80,80);
    p->setThing(1,a); p->setThing(2,b);
    if(!w.add(p)) { delete p; return 0; }
    if(!w.makePhysical(p)) { w.remove(p); delete p; return 0; }
    return p;
}

static bool ppRemovalCounts(World &w, int things, int bodies, int joints)
{
    return w.getNThings() == things &&
           PP_REMOVAL_PHYSICS(w)->GetBodyCount() == bodies+2 &&
           PP_REMOVAL_PHYSICS(w)->GetJointCount() == joints;
}

static bool ppRemovalGraph(int target)
{
    World w(768,576);
    Circle *a=ppRemovalCircle(w,0), *b=ppRemovalCircle(w,1), *c=ppRemovalCircle(w,2);
    PP_REMOVAL_CHECK(a && b && c);
    PP_REMOVAL_CHECK(ppRemovalPin(w,a,b) && ppRemovalPin(w,c,a) &&
                     ppRemovalPin(w,a) && ppRemovalPin(w,b,c) && ppRemovalPin(w,b));
    PP_REMOVAL_CHECK(ppRemovalCounts(w,8,3,5));
    Circle *victim = target ? b : a;
    Circle *next = target ? a : b;
    w.remove(victim); delete victim;
    // Each endpoint owns three attached pins; two unrelated pins remain.
    PP_REMOVAL_CHECK(ppRemovalCounts(w,4,2,2));
    w.step(); w.reset(true);
    PP_REMOVAL_CHECK(ppRemovalCounts(w,4,2,2));
    w.remove(next); delete next;
    PP_REMOVAL_CHECK(ppRemovalCounts(w,1,1,0) && w.getThing(0) == c);
    w.step(); w.reset(true);
    return ppRemovalCounts(w,1,1,0);
}

static bool ppValidateRemovalCase(unsigned kind)
{
    if(kind < 3)
    {
        World w(768,576);
        Circle *circles[MAX_THINGS];
        for(int i=0; i<MAX_THINGS; ++i)
        {
            circles[i]=ppRemovalCircle(w,i);
            PP_REMOVAL_CHECK(circles[i]);
        }
        int index = kind == 0 ? 0 : kind == 1 ? MAX_THINGS/2 : MAX_THINGS-1;
        Circle *victim=circles[index];
        w.remove(victim);
        PP_REMOVAL_CHECK(!victim->getb2Body());
        w.remove(victim); // Detached caller-owned objects can be removed again.
        delete victim;
        PP_REMOVAL_CHECK(ppRemovalCounts(w,MAX_THINGS-1,MAX_THINGS-1,0));
        for(int i=0; i<MAX_THINGS-1; ++i)
            PP_REMOVAL_CHECK(w.getThing(i) == circles[i+(i>=index)]);
        w.reset(true); w.step();
        return ppRemovalCounts(w,MAX_THINGS-1,MAX_THINGS-1,0);
    }
    if(kind == 4 || kind == 5) return ppRemovalGraph(kind == 5);
    if(kind == 15)
    {
        for(int i=0; i<24; ++i) PP_REMOVAL_CHECK(ppRemovalGraph(i%2));
        return true;
    }
    World w(768,576);
    Circle *a=ppRemovalCircle(w,0), *b=ppRemovalCircle(w,1);
    PP_REMOVAL_CHECK(a && b);
    if(kind == 3 || kind == 14)
    {
        Pin *p=ppRemovalPin(w,a,b);
        PP_REMOVAL_CHECK(p && ppRemovalCounts(w,3,2,1));
        if(kind == 14) w.markForMakingUnphysical(p);
        w.remove(p);
        PP_REMOVAL_CHECK(!p->getb2Joint());
        delete p;
        w.step(); w.reset(true);
        return ppRemovalCounts(w,2,2,0);
    }
    if(kind == 6)
    {
        // A pin may precede its endpoints in the scene's serialized order.
        w.remove(a); w.remove(b);
        Pin *p=new Pin(80,80);
        p->setThing(1,a); p->setThing(2,b);
        PP_REMOVAL_CHECK(w.add(p) && w.add(a) && w.add(b));
        PP_REMOVAL_CHECK(w.makePhysical(a) && w.makePhysical(b) && w.makePhysical(p));
        w.remove(a); delete a;
        PP_REMOVAL_CHECK(ppRemovalCounts(w,1,1,0) && w.getThing(0) == b);
        w.reset(true); w.step();
        return ppRemovalCounts(w,1,1,0);
    }
    if(kind == 7 || kind == 8 || kind == 13)
    {
        Pin *p=ppRemovalPin(w,a,b);
        PP_REMOVAL_CHECK(p);
        w.grab(kind == 8 ? b : a,80,80);
        PP_REMOVAL_CHECK(PP_REMOVAL_MOUSE(w));
        if(kind == 13)
        {
            w.makeUnphysical(a);
            PP_REMOVAL_CHECK(!a->getb2Body() && !p->getb2Joint() && !PP_REMOVAL_MOUSE(w));
            PP_REMOVAL_CHECK(ppRemovalCounts(w,3,1,0));
            w.drag(82,80); w.letGo(); w.reset(true);
            return ppRemovalCounts(w,3,2,1);
        }
        w.remove(a); delete a;
        PP_REMOVAL_CHECK(bool(PP_REMOVAL_MOUSE(w)) == (kind == 8));
        PP_REMOVAL_CHECK(ppRemovalCounts(w,1,1,kind == 8 ? 1 : 0));
        w.drag(102,80); w.letGo(); w.step(); w.reset(true);
        return ppRemovalCounts(w,1,1,0);
    }
    if(kind == 9)
    {
        w.markForMakingUnphysical(a); w.markForMakingUnphysical(b);
        w.remove(a); delete a;
        w.step();
        PP_REMOVAL_CHECK(!b->getb2Body() && b->isInvisible() && ppRemovalCounts(w,1,0,0));
        w.reset(true);
        return ppRemovalCounts(w,1,1,0) && !b->isInvisible();
    }
    if(kind == 10)
    {
        Pin *p=ppRemovalPin(w,a,b);
        PP_REMOVAL_CHECK(p);
        w.markForMakingUnphysical(a); w.step();
        PP_REMOVAL_CHECK(!a->getb2Body() && b->getb2Body() && !p->getb2Joint());
        PP_REMOVAL_CHECK(p->getThing(1) == a && p->getThing(2) == b);
        w.reset(true); w.step();
        return ppRemovalCounts(w,3,2,1);
    }
    if(kind == 11)
    {
        for(int i=2; i<MAX_THINGS; ++i) PP_REMOVAL_CHECK(ppRemovalCircle(w,i));
        Circle foreign(Thing::Dynamic,Thing::User);
        for(int repeat=0; repeat<4; ++repeat)
        {
            w.markForMakingUnphysical(0); w.markForMakingUnphysical(&foreign);
            for(int i=0; i<MAX_THINGS; ++i) w.markForMakingUnphysical(w.getThing(i));
        }
        w.step();
        PP_REMOVAL_CHECK(ppRemovalCounts(w,MAX_THINGS,0,0));
        for(int i=0; i<MAX_THINGS; ++i)
            PP_REMOVAL_CHECK(!w.getThing(i)->getb2Body() && w.getThing(i)->isInvisible());
        w.reset(true);
        PP_REMOVAL_CHECK(ppRemovalCounts(w,MAX_THINGS,MAX_THINGS,0));
        for(int i=0; i<MAX_THINGS; ++i) w.markForMakingUnphysical(w.getThing(i));
        while(w.getNThings())
        {
            Thing *t=w.getThing(0); w.remove(t); delete t;
        }
        w.step();
        return ppRemovalCounts(w,0,0,0);
    }
    if(kind == 12)
    {
        World other(768,576);
        Circle *foreign=ppRemovalCircle(other,0);
        PP_REMOVAL_CHECK(foreign);
        other.grab(foreign,80,80);
        w.remove(0); w.remove(foreign); w.markForMakingUnphysical(foreign);
        w.step();
        PP_REMOVAL_CHECK(foreign->getb2Body() && PP_REMOVAL_MOUSE(other));
        return ppRemovalCounts(w,2,2,0) && ppRemovalCounts(other,1,1,1);
    }
    if(kind == 16)
    {
        PP_REMOVAL_CHECK(ppRemovalPin(w,a,b) && ppRemovalPin(w,a));
        w.grab(a,80,80); w.markForMakingUnphysical(a);
        // The World destructor must release joints, objects and listeners.
        return ppRemovalCounts(w,4,2,3);
    }
    return false;
}

#undef PP_REMOVAL_CHECK
#endif
