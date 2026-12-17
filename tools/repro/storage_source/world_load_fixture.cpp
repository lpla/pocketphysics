#include <Box2D.h>
#include <tinyxml.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <new>
#include <string>
#include <vector>
// Observe actual ownership and deferred work without replacing any method.
#define private public
#include "world.h"
#undef private
#include "Circle.h"
#include "polygon.h"

HostFirmware firmware = {};
HostFirmware *PersonalData = &firmware;
static int fail_object_allocation = 0;
void *operator new(std::size_t size, const std::nothrow_t &) noexcept
{
    if(fail_object_allocation && --fail_object_allocation == 0) return nullptr;
    try { return ::operator new(size); } catch(...) { return nullptr; }
}

static void require(bool condition, const char *label)
{
    if(condition) return;
    printf("WORLD_LOAD_FAILURE %s\n", label);
    fflush(stdout);
    std::_Exit(56);
}

static std::string state(World &world)
{
    std::string result;
    char buffer[512];
    snprintf(buffer,sizeof(buffer),"%p %p %p %p %d %d %.9g %.9g ",
             (void*)world.b2world,(void*)world.mouse_joint,
             (void*)world.boundary_listener,(void*)world.destruction_listener,
             world.n_things,world.make_unphysical_list_length,
             double(world.gravity_x),double(world.gravity_y));
    result += buffer;
    for(int i=0; i<world.make_unphysical_list_length; ++i)
    {
        snprintf(buffer,sizeof(buffer),"pending:%p ",(void*)world.make_unphysical_list[i]);
        result += buffer;
    }
    for(int i=0; i<world.getNThings(); ++i)
    {
        Thing *thing = world.getThing(i);
        TiXmlElement *xml = thing->toXML();
        TiXmlPrinter printer;
        xml->Accept(&printer);
        result += printer.CStr();
        delete xml;
        snprintf(buffer,sizeof(buffer),"%p %p %d ",(void*)thing,
                 (void*)thing->getb2Body(),int(thing->isInvisible()));
        result += buffer;
        if(thing->getb2Body())
        {
            b2Body *b = thing->getb2Body();
            b2Vec2 p = b->GetPosition(), v = b->GetLinearVelocity();
            snprintf(buffer,sizeof(buffer),"%.9g %.9g %.9g %.9g %.9g %.9g %d ",
                     double(p.x),double(p.y),double(b->GetAngle()),double(v.x),
                     double(v.y),double(b->GetAngularVelocity()),int(b->IsSleeping()));
            result += buffer;
        }
        else if(thing->getShape() == Thing::Pin)
        {
            Pin *pin = static_cast<Pin*>(thing);
            snprintf(buffer,sizeof(buffer),"%p %p %p ",(void*)pin->getb2Joint(),
                     (void*)pin->getThing(1),(void*)pin->getThing(2));
            result += buffer;
        }
    }
    return result;
}

static void checkScene(World &world, int count)
{
    require(world.getNThings() == count,"loaded-object-count");
    int pins = 0;
    for(int i=0; i<count; ++i)
    {
        Thing *thing = world.getThing(i);
        require(!thing->isInvisible(),"initialized-visibility");
        if(thing->getShape() == Thing::Pin)
        {
            Pin *pin = static_cast<Pin*>(thing);
            require(pin->getThing(1) && pin->getb2Joint(),"resolved-pin-joint");
            require(pin->getb2Joint()->GetBody1() == pin->getThing(1)->getb2Body(),"first-endpoint");
            require(pin->getb2Joint()->GetBody2() ==
                    (pin->getThing(2) ? pin->getThing(2)->getb2Body() : world.bgbody),"second-endpoint");
            ++pins;
        }
        else require(thing->getb2Body() && thing->getb2Body()->GetShapeList(),"physical-shape");
    }
    require(world.b2world->GetJointCount() == pins,"joint-ownership");
    require(world.b2world->GetBodyCount() == count-pins+2,"body-ownership");
    require(world.boundary_listener->world == &world,"boundary-owner");
}

static void checkInput(World &world, const char *filename)
{
    std::string path = std::string(world.getSketchSaveDirectory()) + "/" + filename;
    TiXmlDocument doc(path.c_str());
    require(doc.LoadFile(),"fixture-input-open");
    TiXmlNode *root = doc.FirstChildElement("ppsketch");
    if(!root) root = &doc;
    TiXmlElement *element = root->FirstChildElement("world");
    Thing *ids[MAX_THINGS+1] = {};
    int index = 0;
    for(TiXmlElement *e=element->FirstChildElement(); e; e=e->NextSiblingElement(),++index)
    {
        Thing *thing = world.getThing(index);
        TiXmlElement *actual = thing->toXML();
        require(!strcmp(e->Value(),actual->Value()),"shape-order");
        for(const char *name : {"x","y","radius","closed"})
        {
            if(!e->Attribute(name)) continue;
            int expected, observed;
            require(e->QueryIntAttribute(name,&expected) == TIXML_SUCCESS &&
                    actual->QueryIntAttribute(name,&observed) == TIXML_SUCCESS &&
                    expected == observed,"serialized-shape-fields");
        }
        if(thing->getShape() != Thing::Pin)
        {
            int id;
            e->QueryIntAttribute("id",&id);
            ids[id] = thing;
            bool dynamic = !strcmp(e->Attribute("type"),"dynamic");
            require(thing->getType() == (dynamic ? Thing::Dynamic : Thing::Solid),"loaded-type");
            require((thing->getb2Body()->GetMass() > 0) == dynamic,"loaded-mass");
            double expected = 0, observed = 0;
            e->QueryDoubleAttribute("rotation",&expected);
            actual->QueryDoubleAttribute("rotation",&observed);
            require(float(expected) == float(observed),"loaded-rotation");
            TiXmlElement *a = actual->FirstChildElement();
            for(TiXmlElement *v=e->FirstChildElement(); v; v=v->NextSiblingElement())
            {
                require(a != nullptr,"polygon-vertex-count");
                for(const char *name : {"x","y"})
                {
                    int expected, observed;
                    v->QueryIntAttribute(name,&expected);
                    a->QueryIntAttribute(name,&observed);
                    require(expected == observed,"polygon-vertex-coordinate");
                }
                a = a->NextSiblingElement();
            }
            require(!a,"polygon-extra-vertex");
        }
        delete actual;
    }
    index = 0;
    for(TiXmlElement *e=element->FirstChildElement(); e; e=e->NextSiblingElement(),++index)
        if(world.getThing(index)->getShape() == Thing::Pin)
        {
            Pin *pin = static_cast<Pin*>(world.getThing(index));
            TiXmlElement *endpoint = e->FirstChildElement();
            for(int j=1; j<=2; ++j,endpoint=endpoint->NextSiblingElement())
            {
                int id;
                endpoint->QueryIntAttribute("id",&id);
                require(pin->getThing(j) == ids[id],"input-endpoint-id");
            }
        }
    double gx = DEFAULT_GRAVITY, gy = 0;
    element->QueryDoubleAttribute("gravity_x",&gx);
    element->QueryDoubleAttribute("gravity_y",&gy);
    require(world.gravity_x == float32(gy) && world.gravity_y == float32(gx),"gravity-axis-format");
}

int main(int argc, char **argv)
{
    require(argc == 6,"fixture-arguments");
    bool expected = atoi(argv[2]) != 0;
    int count = atoi(argv[3]), failures = atoi(argv[4]), repeats = atoi(argv[5]);
    World world(768,576);
#ifndef PP_LOAD_CONTROL
    // A crossed freehand loop used to enter Box2D and save successfully,
    // only to be rejected by the same application's loader after a restart.
    Polygon crossed(Thing::Dynamic,Thing::User);
    crossed.setClosed(true);
    crossed.setPosition(72,72);
    crossed.addVertex(-37,-37);
    crossed.addVertex(38,38);
    crossed.addVertex(-37,38);
    crossed.addVertex(38,-37);
    int bodies = world.b2world->GetBodyCount();
    require(!world.makePhysical(&crossed) && !crossed.getb2Body() &&
            world.b2world->GetBodyCount() == bodies,"crossed-stroke-rejected");
#endif
    Circle *circle = new Circle(Thing::Dynamic,Thing::User);
    circle->setPosition(50,60);
    circle->setRadius(7);
    require(world.add(circle) && world.makePhysical(circle),"seed-circle");
#ifdef PP_LOAD_CONTROL
    Circle *other = new Circle(Thing::Dynamic,Thing::User);
    other->setPosition(100,60);
    other->setRadius(7);
    require(world.add(other) && world.makePhysical(other),"seed-other-circle");
#else
    Pin *pin = new Pin(50,60);
    pin->setThing(1,circle);
    require(world.add(pin) && world.makePhysical(pin),"seed-pin");
    world.setGravity(float32(0.25),float32(3));
    world.grab(circle,50,60);
    world.markForMakingUnphysical(circle);
#endif
    std::string before = state(world);
    for(int i=0; i<repeats; ++i)
    {
        fail_object_allocation = failures;
        bool loaded = world.load(argv[1]);
        fail_object_allocation = 0;
        require(loaded == expected,"load-result");
        if(!expected) require(state(world) == before,"failed-load-preservation");
        else
        {
            checkScene(world,count);
            checkInput(world,argv[1]);
            for(int j=0; j<count; ++j)
                if(world.getThing(j)->getb2Body())
                {
                    world.boundary_listener->Violation(world.getThing(j)->getb2Body());
                    require(world.make_unphysical_list_length == 1,"boundary-callback-owner");
                    break;
                }
            world.reset(true);
            require(world.make_unphysical_list_length == 0,"reset-deferred-work");
            checkScene(world,count);
            world.step();
            world.reset(true);
            checkScene(world,count);
            float32 gravityX, gravityY;
            world.getGravity(&gravityX,&gravityY);
            char saved[] = "roundtrip.pp", thumbnail[] = "fixture-thumbnail";
#ifdef PP_LOAD_CONTROL
            world.save(saved,thumbnail);
#else
            require(world.save(saved,thumbnail),"saver-write");
#endif
            require(world.load(saved),"saver-roundtrip");
            require(world.gravity_x == gravityX && world.gravity_y == gravityY,
                    "gravity-roundtrip");
            checkScene(world,count);
            checkInput(world,saved);
        }
    }
    printf("WORLD_LOAD_PASS expected=%d count=%d repeats=%d\n",int(expected),count,repeats);
    return 0;
}
