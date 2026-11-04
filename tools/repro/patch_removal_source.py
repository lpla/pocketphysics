"""Preserve selected-world ownership during removal and deferred boundaries."""

from pathlib import Path


def branch(path, start, end, selected):
    text = path.read_text()
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(f"Removal transform drift: {path}/{start}")
    first = text.index(start) + len(start)
    last = text.index(end, first)
    text = (
        text[:first]
        + "\n#ifdef PP_RUNTIME_FIXES\n"
        + selected
        + "\n#else"
        + text[first:last]
        + "#endif\n"
        + text[last:]
    )
    path.write_text(text)


def patch(src: Path):
    world = src / "arm9/source/world.cpp"
    branch(
        world,
        "void World::remove(Thing *thing)\n{",
        "}\n\n#ifdef PP_PICKING_ITCM",
        """\t// A foreign pointer must not change either world's physics.
\tint index = 0;
\twhile(index < n_things && things[index] != thing) ++index;
\tif(index == n_things) return;
\tfor(int i=index+1; i<n_things; ++i) things[i-1] = things[i];
\tthings[--n_things] = 0;

\t// Boundary callbacks borrow scene objects, never own them.
\tint pending = 0;
\tfor(int i=0; i<make_unphysical_list_length; ++i)
\t\tif(make_unphysical_list[i] != thing)
\t\t\tmake_unphysical_list[pending++] = make_unphysical_list[i];
\tfor(int i=pending; i<make_unphysical_list_length; ++i)
\t\tmake_unphysical_list[i] = 0;
\tmake_unphysical_list_length = pending;

\t// The caller owns the requested object. The world owns attached pins;
\t// destroy their joints and delete them while their endpoints still live.
\tfor(int i=0; i<n_things; )
\t{
\t\tThing *attached = things[i];
\t\tif(attached->getShape() == Thing::Pin &&
\t\t   (static_cast<Pin*>(attached)->getThing(1) == thing ||
\t\t    static_cast<Pin*>(attached)->getThing(2) == thing))
\t\t{
\t\t\tremove(attached);
\t\t\tdelete attached;
\t\t}
\t\telse ++i;
\t}
\tmakeUnphysical(thing);""",
    )
    start = "void World::makeUnphysical(Thing *thing)\n{"
    text = world.read_text()
    assert text.count(start) == 1
    text = text.replace(
        start, start + "\n#ifdef PP_RUNTIME_FIXES\n\tif(!thing) return;\n#endif"
    )
    old = "\t\tb2world->DestroyBody(thing->getb2Body());"
    assert text.count(old) == 1
    text = text.replace(
        old,
        "#ifdef PP_RUNTIME_FIXES\n"
        "\t\tif(mouse_joint && (mouse_joint->GetBody1() == thing->getb2Body() ||\n"
        "\t\t                   mouse_joint->GetBody2() == thing->getb2Body()))\n"
        "\t\t\tletGo();\n#endif\n" + old,
    )
    world.write_text(text)
    branch(
        world,
        "void World::markForMakingUnphysical(Thing *thing)\n{",
        "}\n\n// ===================================== PRIVATE",
        """\tif(!thing) return;
\tbool member = false;
\tfor(int i=0; i<n_things; ++i)
\t\tif(things[i] == thing) { member = true; break; }
\tif(!member) return;
\tfor(int i=0; i<make_unphysical_list_length; ++i)
\t\tif(make_unphysical_list[i] == thing) return;
\tif(make_unphysical_list_length < MAX_THINGS)
\t\tmake_unphysical_list[make_unphysical_list_length++] = thing;""",
    )
    listener = src / "arm9/source/PPDestructionListener.cpp"
    branch(
        listener,
        "void PPDestructionListener::SayGoodbye(b2Joint* joint)\n{",
        "}\n\nvoid PPDestructionListener::SayGoodbye(b2Shape* shape)",
        """\t// Mouse joints have no Pin user data.
\tif(joint->GetType() != e_revoluteJoint) return;
\tPin *pin = static_cast<Pin*>(joint->GetUserData());
\tif(pin && pin->getb2Joint() == joint) pin->setb2Joint(0);""",
    )
