#ifndef PP_SKETCH_INPUT_H
#define PP_SKETCH_INPUT_H

#include <algorithm>
#include <cerrno>
#include <climits>
#include <cmath>
#include <cstdlib>
#include <new>
#include <utility>

// Validate before constructing objects: TinyXML's numeric queries accept a
// valid prefix, and the original constructors assume several attributes exist.
static bool ppSketchInt(TiXmlElement *element, const char *name, int &value)
{
    const char *text = element->Attribute(name);
    if(!text || !*text) return false;
    char *end;
    errno = 0;
    long parsed = strtol(text, &end, 10);
    if(errno || end == text || *end || parsed < INT_MIN || parsed > INT_MAX)
        return false;
    value = int(parsed);
    return true;
}

static bool ppSketchReal(TiXmlElement *element, const char *name, double &value)
{
    const char *text = element->Attribute(name);
    if(!text) return true; // Older sketches omit gravity and rotation.
    char *end;
    errno = 0;
    double parsed = strtod(text, &end);
    if(errno || end == text || *end || !std::isfinite(parsed) ||
       parsed <= -32768.0 || parsed >= 32768.0) return false;
    value = parsed;
    return true;
}

static bool ppSketchCoordinate(TiXmlElement *element, const char *name, int &value)
{
    // Segment differences and the sum of their squared lengths must fit the
    // application's signed 32-bit intermediate before nds_sqrt64 is called.
    return ppSketchInt(element, name, value) && value >= -16383 && value <= 16383;
}

static long long ppSketchCross(int ax, int ay, int bx, int by, int cx, int cy)
{
    return (long long)(bx-ax)*(cy-ay) - (long long)(by-ay)*(cx-ax);
}

static bool ppSketchOnSegment(int ax, int ay, int bx, int by, int x, int y)
{
    return x >= std::min(ax,bx) && x <= std::max(ax,bx) &&
           y >= std::min(ay,by) && y <= std::max(ay,by);
}

// Keep drawn strokes and XML on the same geometry contract. Validate
// before Box2D sees a new shape, including one created by the stylus.
static bool ppSketchGeometry(bool closed, int count, const int *x, const int *y)
{
    if(count > MAX_VERTICES) return false;
    for(int i=1; i<count; ++i)
        if(x[i] == x[i-1] && y[i] == y[i-1]) return false;
    if(count < (closed ? 3 : 2)) return false;
    if(!closed) return true;
    long long area = 0;
    for(int i=0; i<count; ++i)
    {
        int next = (i+1)%count;
        area += (long long)x[i]*y[next] - (long long)x[next]*y[i];
        for(int j=i+1; j<count; ++j)
            if(x[i] == x[j] && y[i] == y[j]) return false;
        for(int j=i+1; j<count; ++j)
        {
            int end = (j+1)%count;
            if(j == next || end == i) continue;
            long long a = ppSketchCross(x[i],y[i],x[next],y[next],x[j],y[j]);
            long long b = ppSketchCross(x[i],y[i],x[next],y[next],x[end],y[end]);
            long long c = ppSketchCross(x[j],y[j],x[end],y[end],x[i],y[i]);
            long long d = ppSketchCross(x[j],y[j],x[end],y[end],x[next],y[next]);
            if(((a<0 && b>0) || (a>0 && b<0)) &&
               ((c<0 && d>0) || (c>0 && d<0))) return false;
            if((!a && ppSketchOnSegment(x[i],y[i],x[next],y[next],x[j],y[j])) ||
               (!b && ppSketchOnSegment(x[i],y[i],x[next],y[next],x[end],y[end])) ||
               (!c && ppSketchOnSegment(x[j],y[j],x[end],y[end],x[i],y[i])) ||
               (!d && ppSketchOnSegment(x[j],y[j],x[end],y[end],x[next],y[next])))
                return false;
        }
    }
    return area != 0;
}

static bool ppSketchPolygon(TiXmlElement *element)
{
    int closed, x[MAX_VERTICES], y[MAX_VERTICES], count = 0;
    if(!ppSketchInt(element, "closed", closed) || (closed != 0 && closed != 1))
        return false;
    for(TiXmlElement *v = element->FirstChildElement(); v; v = v->NextSiblingElement())
    {
        if(strcmp(v->Value(), "vertex") || count == MAX_VERTICES ||
           !ppSketchCoordinate(v,"x",x[count]) || !ppSketchCoordinate(v,"y",y[count]))
            return false;
        ++count;
    }
    return ppSketchGeometry(closed, count, x, y);
}

static bool ppSketchGeometry(Polygon *polygon)
{
    int x[MAX_VERTICES], y[MAX_VERTICES];
    int count = polygon->getNVertices();
    if(count > MAX_VERTICES) return false;
    for(int i=0; i<count; ++i)
        polygon->getVertex(i, &x[i], &y[i], true);
    return ppSketchGeometry(polygon->getClosed(), count, x, y);
}

static bool ppSketchInsideWorld(TiXmlElement *element, int width, int height)
{
    int x, y;
    ppSketchInt(element,"x",x);
    ppSketchInt(element,"y",y);
    // Box2D asserts before returning a shape wholly outside its broad phase.
    // Keep a pixel of clearance for fixed-point conversion at the boundary.
    if(!strcmp(element->Value(),"circle"))
    {
        int radius;
        ppSketchInt(element,"radius",radius);
        return x-radius > -256 && x+radius < width+256 &&
               y-radius > -192 && y+radius < height+192;
    }
    double rotation = 0;
    ppSketchReal(element,"rotation",rotation);
    b2Mat22 transform;
    transform.Set(float32(rotation));
    b2Vec2 origin(float32(x)/PIXELS_PER_UNIT,float32(y)/PIXELS_PER_UNIT);
    double scale = double(float(PIXELS_PER_UNIT));
    for(TiXmlElement *v=element->FirstChildElement(); v; v=v->NextSiblingElement())
    {
        int vx, vy;
        ppSketchInt(v,"x",vx);
        ppSketchInt(v,"y",vy);
        b2Vec2 point = origin + b2Mul(transform,b2Vec2(float32(vx)/PIXELS_PER_UNIT,
                                                   float32(vy)/PIXELS_PER_UNIT));
        double px = double(float(point.x))*scale, py = double(float(point.y))*scale;
        // Open segments extend four pixels normal to their centreline.
        if(px <= -251 || px >= width+251 || py <= -187 || py >= height+187)
            return false;
    }
    return true;
}

#endif
