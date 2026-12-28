// Run on the Frame with DISPLAY set to Unity's Xwayland display.
// Only attach same-process modal/dialog windows owned by the given Editor.
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <poll.h>
static Display *d;
static Window root, editor;
static Atom pid_atom, type_atom, state_atom, dialog, modal, normal;
static volatile sig_atomic_t stop;
static void finish(int s) { (void)s; stop=1; }
static int ignore_gone(Display *display, XErrorEvent *e) {
    (void)display;
    if (e->error_code != BadWindow) fprintf(stderr,"X11 error %u on request %u\n",e->error_code,e->request_code);
    return 0;
}
static unsigned long property(Window w, Atom key, Atom wanted) {
    Atom actual; int format; unsigned long count, left, result=0;
    unsigned char *p=NULL;
    if(XGetWindowProperty(d,w,key,0,32,False,AnyPropertyType,&actual,&format,&count,&left,&p)==Success && format==32 && p){
        for(unsigned long i=0;i<count;i++){
            unsigned long value=((unsigned long*)p)[i];
            if(!wanted || value==wanted){ result=value; break; }
        }
    }
    if(p) XFree(p);
    return result;
}
struct moved {Window w; int x,y;} saved[64];
static void consider(Window w) {
    Window owner=None;
    XWindowAttributes a,b;
    if(w==editor || !XGetTransientForHint(d,w,&owner) || owner!=editor) return;
    if(property(w,pid_atom,0)!=property(editor,pid_atom,0)) return;
    Atom kind=property(w,type_atom,0);
    if(kind!=dialog && !(kind==normal && property(w,state_atom,modal))) return;
    if(!XGetWindowAttributes(d,w,&a) || a.map_state!=IsViewable || a.override_redirect ||
       !XGetWindowAttributes(d,editor,&b) || a.width>b.width || a.height>b.height) return;
    for(int i=0;i<64;i++) if(!saved[i].w) {
        saved[i]=(struct moved){w,a.x,a.y};
        XReparentWindow(d,w,editor,(b.width-a.width)/2,(b.height-a.height)/2);
        XRaiseWindow(d,w);
        XFlush(d);
        puts("Centered an Editor dialog"); fflush(stdout);
        return;
    }
}
int main(int argc,char **argv) {
    if(argc!=2 || !(editor=strtoul(argv[1],NULL,0)) || !(d=XOpenDisplay(NULL))) return 2;
    root=DefaultRootWindow(d);
    XSetErrorHandler(ignore_gone);
    pid_atom=XInternAtom(d,"_NET_WM_PID",False);
    type_atom=XInternAtom(d,"_NET_WM_WINDOW_TYPE",False);
    state_atom=XInternAtom(d,"_NET_WM_STATE",False);
    dialog=XInternAtom(d,"_NET_WM_WINDOW_TYPE_DIALOG",False);
    normal=XInternAtom(d,"_NET_WM_WINDOW_TYPE_NORMAL",False);
    modal=XInternAtom(d,"_NET_WM_STATE_MODAL",False);
    if(!property(editor,pid_atom,0)) return 3;
    signal(SIGTERM,finish); signal(SIGINT,finish);
    XSelectInput(d,root,SubstructureNotifyMask);
    XSelectInput(d,editor,StructureNotifyMask|SubstructureNotifyMask);
    Window r,p,*kids=NULL; unsigned int count;
    if(XQueryTree(d,root,&r,&p,&kids,&count)) {
        for(unsigned i=0;i<count;i++) consider(kids[i]);
        if(kids) XFree(kids);
    }
    struct pollfd fd={ConnectionNumber(d),POLLIN,0};
    while(!stop) {
        if(!XPending(d)){poll(&fd,1,500);continue;}
        XEvent e; XNextEvent(d,&e);
        if(e.type==DestroyNotify) {
            if(e.xdestroywindow.window==editor) break;
            for(int i=0;i<64;i++) if(saved[i].w==e.xdestroywindow.window) saved[i].w=None;
        }
        if(e.type==MapNotify && e.xmap.event==root) consider(e.xmap.window);
    }
    for(int i=0;i<64;i++) if(saved[i].w){
        if(XQueryTree(d,saved[i].w,&r,&p,&kids,&count)){
            if(p==editor) XReparentWindow(d,saved[i].w,root,saved[i].x,saved[i].y);
            if(kids) XFree(kids);
        }
    }
    XCloseDisplay(d);
    return 0;
}
