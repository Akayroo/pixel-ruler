#!/usr/bin/env python3
import tkinter as tk, math, os, sys

class PixelRuler:
    COLORS = ["#00e5ff","#ff9800","#69f0ae","#ff4081","#e040fb","#ffeb3b"]
    def __init__(self, path):
        try:
            from PIL import Image, ImageTk
        except ImportError:
            print("sudo dnf install python3-pillow"); sys.exit(1)
        self.Image,self.ImageTk=Image,ImageTk
        self.orig=Image.open(path); self.scale=1.0; self.offset=[0,0]; self._drag=None
        self.traces=[[]]; self.cur=0; self.show_panel=True
        self.root=tk.Tk(); self.root.title("Pixel Ruler")
        self.root.attributes("-zoomed",True)
        self.root.configure(bg="#1e1e1e",cursor="crosshair")
        self.sw=self.root.winfo_screenwidth(); self.sh=self.root.winfo_screenheight()
        self.canvas=tk.Canvas(self.root,bg="#1e1e1e",highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH,expand=True)
        iw,ih=self.orig.size; self.offset=[(self.sw-iw)//2,(self.sh-ih)//2]
        self._render()
        self.canvas.bind("<Button-1>",        self.on_click)
        self.canvas.bind("<Button-3>",        self.drag_start)
        self.canvas.bind("<B3-Motion>",       self.drag_move)
        self.canvas.bind("<ButtonRelease-3>", self.drag_end)
        self.canvas.bind("<Button-4>",        self.zoom)
        self.canvas.bind("<Button-5>",        self.zoom)
        self.canvas.bind("<MouseWheel>",      self.zoom)
        self.canvas.bind("<FocusOut>", lambda e: self.canvas.focus_set())
        for w in (self.root, self.canvas):
            w.bind("<Escape>",    lambda e: self.quit())
            w.bind("q",           lambda e: self.quit())
            w.bind("r",           self.new_trace)
            w.bind("p",           self.toggle_panel)
            w.bind("<Return>",    self.print_distances)
            w.bind("<Control-z>", self.undo)
        self.canvas.focus_set()
        self._hint("Clic gauche=point  |  Clic droit=déplacer  |  Molette=zoom  |  R=nouveau tracé  |  Ctrl+Z=annuler  |  Entrée=distances  |  Échap=quitter")
        self.root.mainloop()

    def _s2i(self,sx,sy): return((sx-self.offset[0])/self.scale,(sy-self.offset[1])/self.scale)
    def _i2s(self,ix,iy): return(ix*self.scale+self.offset[0],iy*self.scale+self.offset[1])

    def _render(self):
        # Viewport culling : on crop la zone visible → resize toujours ≤ taille écran
        ox,oy = self.orig.width, self.orig.height
        ix0 = max(0,   int(-self.offset[0] / self.scale))
        iy0 = max(0,   int(-self.offset[1] / self.scale))
        ix1 = min(ox,  int((self.sw - self.offset[0]) / self.scale) + 1)
        iy1 = min(oy,  int((self.sh - self.offset[1]) / self.scale) + 1)
        if ix0>=ix1 or iy0>=iy1:
            self.canvas.delete("img"); self._redraw_all(); return
        crop = self.orig.crop((ix0, iy0, ix1, iy1))
        cw = max(1, int((ix1-ix0)*self.scale))
        ch = max(1, int((iy1-iy0)*self.scale))
        self.photo = self.ImageTk.PhotoImage(crop.resize((cw,ch), self.Image.LANCZOS))
        sx = int(ix0*self.scale)+self.offset[0]
        sy = int(iy0*self.scale)+self.offset[1]
        self.canvas.delete("img")
        self.canvas.create_image(sx,sy,anchor="nw",image=self.photo,tags="img")
        self.canvas.tag_lower("img"); self._redraw_all()

    def _redraw_all(self):
        self.canvas.delete("measure")
        for t,pts in enumerate(self.traces):
            if not pts: continue
            col=self.COLORS[t%len(self.COLORS)]
            for ix,iy in pts:
                sx,sy=self._i2s(ix,iy)
                self.canvas.create_oval(sx-5,sy-5,sx+5,sy+5,fill=col,outline="white",width=1.5,tags="measure")
            for i in range(1,len(pts)):
                ix1,iy1=pts[i-1]; ix2,iy2=pts[i]
                sx1,sy1=self._i2s(ix1,iy1); sx2,sy2=self._i2s(ix2,iy2)
                self.canvas.create_line(sx1,sy1,sx2,sy2,fill=col,width=2,tags="measure")
                d=math.hypot(ix2-ix1,iy2-iy1); mx,my=(sx1+sx2)/2,(sy1+sy2)/2; lbl=f"{d:.1f}"
                for dy in(-1,1):
                    for dx in(-1,1):
                        self.canvas.create_text(mx+dx,my-12+dy,text=lbl,fill="black",font=("Monospace",10,"bold"),tags="measure")
                self.canvas.create_text(mx,my-12,text=lbl,fill=col,font=("Monospace",10,"bold"),tags="measure")
        if self.show_panel: self._draw_panel()
        self.canvas.tag_raise("hint")

    def _draw_panel(self):
        self.canvas.delete("panel")
        lines=[]
        for t,pts in enumerate(self.traces):
            if len(pts)<2: continue
            col=self.COLORS[t%len(self.COLORS)]; total=0
            lines.append((f"Tracé {t+1}","#cccccc"))
            for i in range(1,len(pts)):
                d=math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]); total+=d
                lines.append((f"  seg{i:2d}: {d:9.2f} px",col))
            lines.append((f"  TOTAL : {total:9.2f} px","#ffffff"))
            lines.append(("","#000000"))
        if not lines: lines=[("(aucun tracé)","#666666")]
        FONT=("Monospace",10); lh=16; pad=10
        fw=max(220,max(len(t) for t,_ in lines)*7+10); ph=len(lines)*lh+2*pad
        px=self.sw-fw-15; py=50
        self.canvas.create_rectangle(px-pad,py-pad,px+fw+pad,py+ph,fill="#111111",outline="#555555",width=1,tags="panel")
        for i,(text,color) in enumerate(lines):
            self.canvas.create_text(px,py+i*lh,text=text,fill=color,font=FONT,anchor="nw",tags="panel")
        self.canvas.tag_raise("panel"); self.canvas.tag_raise("hint")

    def _hint(self,text):
        self.canvas.delete("hint"); x=self.sw//2
        for dy in(-1,1):
            for dx in(-1,1):
                self.canvas.create_text(x+dx,22+dy,text=text,fill="black",font=("Monospace",11,"bold"),tags="hint")
        self.canvas.create_text(x,22,text=text,fill="white",font=("Monospace",11,"bold"),tags="hint")

    def on_click(self,e):
        self.canvas.focus_set()
        ix,iy=self._s2i(e.x,e.y); pts=self.traces[self.cur]; pts.append((ix,iy)); n=len(pts)
        total=sum(math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]) for i in range(1,n))
        self._redraw_all()
        self._hint(f"Tracé {self.cur+1}  |  {n} pts — total : {total:.2f} px  |  R=nouveau  |  Ctrl+Z=annuler  |  Entrée=distances")

    def undo(self,_=None):
        pts=self.traces[self.cur]
        if pts: pts.pop(); self._redraw_all()

    def new_trace(self,_=None):
        if self.traces[self.cur]: self.traces.append([]); self.cur=len(self.traces)-1
        self._redraw_all(); self._hint(f"Nouveau tracé {self.cur+1}  |  Clic gauche = premier point")

    def toggle_panel(self,_=None):
        self.show_panel=not self.show_panel; self._redraw_all()

    def print_distances(self,_=None):
        print("\n"+"="*45)
        for t,pts in enumerate(self.traces):
            if len(pts)<2: continue
            print(f"\nTracé {t+1}"); total=0
            for i in range(1,len(pts)):
                d=math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]); total+=d
                print(f"  seg{i:2d}: {d:.2f}")
            print(f"  TOTAL : {total:.2f}")
        print("="*45)

    def quit(self): self.print_distances(); self.root.destroy()

    def drag_start(self,e): self._drag=(e.x,e.y)
    def drag_move(self,e):
        if self._drag:
            self.offset[0]+=e.x-self._drag[0]; self.offset[1]+=e.y-self._drag[1]
            self._drag=(e.x,e.y); self._render(); self.canvas.tag_raise("hint")
    def drag_end(self,e): self._drag=None

    def zoom(self,e):
        if e.type==tk.EventType.ButtonPress: up=(e.num==4)
        else: up=(e.delta>0)
        f=1.12 if up else (1/1.12)
        ix,iy=self._s2i(e.x,e.y)
        self.scale=max(0.05,min(20.0,self.scale*f))
        self.offset[0]=e.x-ix*self.scale; self.offset[1]=e.y-iy*self.scale
        self._render(); self.canvas.tag_raise("hint")

if __name__=="__main__":
    if len(sys.argv)<2: print("Usage: python3 pixel_ruler.py <image.png>"); sys.exit(1)
    if not os.path.exists(sys.argv[1]): print(f"Introuvable: {sys.argv[1]}"); sys.exit(1)
    PixelRuler(sys.argv[1])
