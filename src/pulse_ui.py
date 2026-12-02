"""RHM to SSPM interface, styled after the user's local TempoMark design."""
import math
from pathlib import Path
from queue import Queue, Empty
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

BG = '#111111'
PANEL = '#191919'
LINE = '#3c3c3c'
TEXT = '#ededed'
MUTED = '#929292'

class Panel(tk.Canvas):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg=BG, highlightthickness=0, **kwargs)
        self.content = tk.Frame(self, bg=PANEL)
        self.item = self.create_window(1, 1, window=self.content, anchor='nw')
        self.bind('<Configure>', self.redraw)

    def redraw(self, event):
        self.delete('border')
        w, h, r = event.width - 1, event.height - 1, 13
        points = [r,1,w-r,1,w,1,w,r,w,h-r,w,h,w-r,h,r,h,1,h,1,h-r,1,r,1,1]
        self.create_polygon(points, smooth=True, fill=PANEL, outline=LINE, tags='border')
        self.tag_lower('border')
        self.coords(self.item, 14, 14)
        self.itemconfigure(self.item, width=max(1,w-27), height=max(1,h-27))

class Button(tk.Canvas):
    def __init__(self, parent, text, command, primary=False, width=160):
        super().__init__(parent, width=width, height=42, bg=parent.cget('bg'), highlightthickness=0, takefocus=1)
        self.text, self.command, self.primary = text, command, primary
        self.enabled, self.hover, self.focused = True, False, False
        self.bind('<Configure>', lambda e:self.draw())
        self.bind('<Enter>', lambda e:self.change(hover=True))
        self.bind('<Leave>', lambda e:self.change(hover=False))
        self.bind('<FocusIn>', lambda e:self.change(focused=True))
        self.bind('<FocusOut>', lambda e:self.change(focused=False))
        self.bind('<Button-1>', self.click)
        self.bind('<space>', self.click)
        self.bind('<Return>', self.click)
        self.draw()

    def change(self, **kw):
        for key,value in kw.items():setattr(self,key,value)
        self.draw()

    def config(self, **kw):
        if 'state' in kw:self.enabled=kw.pop('state')!='disabled'
        if 'text' in kw:self.text=kw.pop('text')
        if kw:super().config(**kw)
        self.draw()

    def click(self, event=None):
        if self.enabled:
            self.focus_set()
            self.command()
        return 'break'

    def draw(self):
        self.delete('all')
        w,h=max(self.winfo_width(),int(self.cget('width')))-2,40
        fill=('#dedede' if self.hover else '#f5f5f5') if self.primary else ('#303030' if self.hover else '#292929')
        fg='#202020' if self.primary else TEXT
        if not self.enabled:fill,fg='#262626','#727272'
        line='#d5d1e8' if self.focused else (fill if self.primary else '#414141')
        self.create_polygon([9,1,w-9,1,w,1,w,9,w,h-9,w,h,w-9,h,9,h,1,h,1,h-9,1,9,1,1],smooth=True,fill=fill,outline=line)
        self.create_text(w/2,h/2,text=self.text,fill=fg,font=('Segoe UI',11))
        self.configure(cursor='hand2' if self.enabled else 'arrow')

def run(convert, save_atomic):
    from tkinterdnd2 import TkinterDnD, DND_FILES
    root=TkinterDnD.Tk()
    root.title('RHM to SSPM')
    root.iconbitmap(str(Path(__file__).resolve().parent / 'assets' / 'app.ico'))
    root.geometry('560x300')
    root.minsize(440,280)
    root.configure(bg=BG)
    state={'data':None,'path':None,'busy':False}
    queue=Queue()
    body=tk.Frame(root,bg=BG)
    body.pack(fill='both',expand=True,padx=22,pady=22)
    area=Panel(body,height=177)
    area.pack(fill='both',expand=True)
    title=tk.Label(area.content,text='Drop .rhm here',bg=PANEL,fg=TEXT,font=('Segoe UI',16),wraplength=430)
    title.pack(pady=(18,13))
    def choose_file():
        if state['busy']:return
        path=filedialog.askopenfilename(parent=root,title='Choose RHM file',filetypes=[('Rhythia map','*.rhm')])
        if path:load(path)
    choose=Button(area.content,'Choose file',choose_file,primary=True,width=145)
    choose.pack()
    def save_file():
        if state['data'] is None or state['busy']:return
        path=filedialog.asksaveasfilename(parent=root,title='Save SSPM file',initialfile=state['path'].with_suffix('.sspm').name,defaultextension='.sspm',filetypes=[('Sound Space+ map','*.sspm')],confirmoverwrite=True)
        if not path:return
        try:
            save_atomic(path,state['data'])
            title.config(text='Saved .sspm',fg=TEXT)
        except Exception as error:messagebox.showerror('Save failed',english_error(error),parent=root)
    save=Button(body,'Save .sspm',save_file,width=175)
    save.pack(pady=(16,0))
    save.config(state='disabled')
    def load(path):
        if state['busy']:return
        path=Path(path)
        if path.suffix.lower()!='.rhm':
            messagebox.showerror('Invalid file','Please choose a .rhm file.',parent=root)
            return
        state.update(data=None,path=path,busy=True)
        choose.config(state='disabled');save.config(state='disabled')
        title.config(text='Converting…',fg=MUTED)
        def worker():
            try:
                if path.stat().st_size>200*1024*1024:raise ValueError('File exceeds the 200 MB limit.')
                data,details=convert(path.read_bytes())
                queue.put(('ok',(data,details)))
            except Exception as error:queue.put(('error',english_error(error)))
        threading.Thread(target=worker,daemon=True).start()
    def dropped(event):
        if state['busy']:return
        paths=root.tk.splitlist(event.data)
        if len(paths)!=1:
            messagebox.showerror('Choose one file','Drop one .rhm file at a time.',parent=root)
        else:load(paths[0])
    for widget in (root,area,area.content,title,choose):
        widget.drop_target_register(DND_FILES)
        widget.dnd_bind('<<Drop>>',dropped)
    def poll():
        try:
            kind,result=queue.get_nowait()
            state['busy']=False;choose.config(state='normal')
            if kind=='ok':
                data,details=result;state['data']=data
                title.config(text=state['path'].name,fg=TEXT)
                save.config(state='normal')
            else:
                title.config(text='Drop .rhm here',fg=TEXT)
                messagebox.showerror('Conversion failed',result,parent=root)
        except Empty:pass
        root.after(100,poll)
    root.bind('<Control-o>',lambda e:choose_file())
    root.bind('<Control-s>',lambda e:save_file())
    root.after(100,poll)
    root.mainloop()

def english_error(error):
    text = str(error)
    if any("\u0400" <= char <= "\u04ff" for char in text):
        return 'The operation failed. Please check the file and destination folder.'
    return text or 'The operation could not be completed.'
