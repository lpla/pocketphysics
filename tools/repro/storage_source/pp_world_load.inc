    if(!filename) return false;
    const char *directory = "";
    if(ppDirExists("data/pocketphysics/sketches")) directory = "data/pocketphysics/sketches";
    else if(ppDirExists("pocketphysics/sketches")) directory = "pocketphysics/sketches";
    char path[255];
    int length = snprintf(path, sizeof(path), "%s/%s", directory, filename);
    if(length < 0 || size_t(length) >= sizeof(path)) return false;
    TiXmlDocument doc(path);
    if(!doc.LoadFile()) return false;
    TiXmlNode *root = doc.FirstChildElement("ppsketch");
    if(!root) root = &doc;
    TiXmlElement *element = root->FirstChildElement("world");
    if(!element || element->NextSiblingElement("world")) return false;
    double gx = DEFAULT_GRAVITY, gy = 0;
    if(!ppSketchReal(element,"gravity_x",gx) || !ppSketchReal(element,"gravity_y",gy))
        return false;

    TiXmlElement *elements[MAX_THINGS];
    bool ids[MAX_THINGS+1] = {};
    int count = 0;
    for(TiXmlElement *e=element->FirstChildElement(); e; e=e->NextSiblingElement())
    {
        if(count == MAX_THINGS) return false;
        elements[count++] = e;
        int x, y;
        if(!ppSketchCoordinate(e,"x",x) || !ppSketchCoordinate(e,"y",y)) return false;
        if(!strcmp(e->Value(),"pin"))
        {
            TiXmlElement *endpoint = e->FirstChildElement("pinned_thing");
            if(!endpoint || endpoint != e->FirstChildElement()) return false;
            for(int j=0; j<2; ++j)
            {
                int id;
                if(!endpoint || strcmp(endpoint->Value(),"pinned_thing") ||
                   !ppSketchInt(endpoint,"id",id) || id < (j == 0 ? 1 : 0) ||
                   id > MAX_THINGS) return false;
                endpoint = endpoint->NextSiblingElement();
            }
            if(endpoint) return false;
            continue;
        }
        const char *type = e->Attribute("type");
        int id;
        double rotation = 0;
        if(!type || (strcmp(type,"dynamic") && strcmp(type,"solid") && strcmp(type,"static")) ||
           !ppSketchInt(e,"id",id) || id < 1 || id > MAX_THINGS || ids[id] ||
           !ppSketchReal(e,"rotation",rotation)) return false;
        ids[id] = true;
        if(!strcmp(e->Value(),"circle"))
        {
            int radius;
            if(!ppSketchInt(e,"radius",radius) || radius < 1 || radius > 16383 ||
               e->FirstChildElement()) return false;
        }
        else if(strcmp(e->Value(),"polygon") || !ppSketchPolygon(e)) return false;
        if(!ppSketchInsideWorld(e,width,height)) return false;
    }
    // Resolve references after every body ID has been collected.
    for(int i=0; i<count; ++i)
        if(!strcmp(elements[i]->Value(),"pin"))
        {
            int first, second;
            TiXmlElement *endpoint = elements[i]->FirstChildElement();
            ppSketchInt(endpoint,"id",first);
            ppSketchInt(endpoint->NextSiblingElement(),"id",second);
            if(!ids[first] || (second && !ids[second]) || first == second) return false;
        }

    // Build a complete replacement while the live scene, mouse joint, gravity,
    // and pending boundary callbacks remain intact.
    World staged(width, height, allow_sleep_enabled);
    staged.setGravity(float32(gy), float32(gx)); // Preserve the historical axis swap.
    Thing *table[MAX_THINGS+1] = {};
    for(int i=0; i<count; ++i)
    {
        TiXmlElement *e = elements[i];
        Thing *thing;
        if(!strcmp(e->Value(),"circle")) thing = new(std::nothrow) Circle(e);
        else if(!strcmp(e->Value(),"polygon")) thing = new(std::nothrow) Polygon(e);
        else thing = new(std::nothrow) Pin(e);
        if(!thing) return false;
        staged.add(thing); // Preflight already bounds the object count.
        if(thing->getShape() != Thing::Pin)
        {
            int id;
            ppSketchInt(e,"id",id);
            table[id] = thing;
            if(!staged.makePhysical(thing) || !thing->getb2Body() ||
               thing->getb2Body()->IsFrozen() || !thing->getb2Body()->GetShapeList())
                return false;
        }
    }
    for(int i=0; i<count; ++i)
        if(staged.things[i]->getShape() == Thing::Pin)
        {
            Pin *pin = static_cast<Pin*>(staged.things[i]);
            TiXmlElement *endpoint = elements[i]->FirstChildElement();
            int first, second;
            ppSketchInt(endpoint,"id",first);
            ppSketchInt(endpoint->NextSiblingElement(),"id",second);
            pin->setThing(1,table[first]);
            pin->setThing(2,table[second]);
            if(!staged.makePhysical(pin) || !pin->getb2Joint()) return false;
        }

    // The staged destructor owns the old state after the commit. Rebind each
    // boundary listener because it stores its owning World object's address.
    int old_count = n_things;
    Thing *old_things[MAX_THINGS];
    for(int i=0; i<old_count; ++i) old_things[i] = things[i];
    for(int i=0; i<staged.n_things; ++i) things[i] = staged.things[i];
    for(int i=0; i<old_count; ++i) staged.things[i] = old_things[i];
    std::swap(n_things,staged.n_things);
    std::swap(gravity_x,staged.gravity_x);
    std::swap(gravity_y,staged.gravity_y);
    std::swap(b2world,staged.b2world);
    std::swap(bgbody,staged.bgbody);
    std::swap(destruction_listener,staged.destruction_listener);
    std::swap(boundary_listener,staged.boundary_listener);
    std::swap(mouse_joint,staged.mouse_joint);
    // A successful load discards old deferred boundary work with the old world.
    for(int i=0; i<make_unphysical_list_length; ++i)
        staged.make_unphysical_list[i] = make_unphysical_list[i];
    staged.make_unphysical_list_length = make_unphysical_list_length;
    make_unphysical_list_length = 0;
    boundary_listener->setWorld(this);
    staged.boundary_listener->setWorld(&staged);
    return true;
