"""Original fan-made NorseLine-inspired instrument-panel palette and native controls."""
BG='#071522'
PANEL='#0d2336'
PLATE='#122e46'
RECESS='#040d18'
ACCENT='#71c9ff'
BLUE='#278bc6'
TEXT='#edf6ff'
MUTED='#9db9d1'
LINE='#254e6e'
GRID='#17334a'
READY='#8adecb'
WARNING='#ecc77c'
CRITICAL='#ff7c88'
PORTRAIT_BG='#091b2c'

def colorref(hex_color):
    r,g,b=(int(hex_color[i:i+2],16) for i in (1,3,5))
    return r|(g<<8)|(b<<16)

def install_styles(root,font,small,bold):
    from tkinter import ttk
    style=ttk.Style(root);style.theme_use('clam')
    for option,value in (('background',RECESS),('foreground',TEXT),('selectBackground',ACCENT),('selectForeground',RECESS),('font',font)):
        root.option_add('*TCombobox*Listbox.'+option,value)
    style.configure('.',font=font,background=BG,foreground=TEXT)
    style.configure('TFrame',background=BG)
    style.configure('TLabel',background=BG,foreground=TEXT,font=font)
    style.configure('TButton',background=PLATE,foreground=TEXT,font=small,padding=(11,7),borderwidth=1,bordercolor=LINE,lightcolor=LINE,darkcolor=RECESS,focuscolor=ACCENT,relief='raised')
    style.map('TButton',background=[('disabled',PANEL),('pressed',BLUE),('active',ACCENT)],foreground=[('disabled',MUTED),('pressed',RECESS),('active',RECESS)])
    style.configure('Primary.TButton',background=BLUE,foreground=RECESS,bordercolor=ACCENT,lightcolor=ACCENT,darkcolor=BLUE,font=bold)
    style.map('Primary.TButton',background=[('pressed',BLUE),('active',ACCENT)],foreground=[('active',RECESS)])
    style.configure('TCheckbutton',background=BG,foreground=TEXT,font=small,indicatorbackground=RECESS,indicatorforeground=ACCENT)
    style.map('TCheckbutton',background=[('active',BG)],foreground=[('active',ACCENT)],indicatorbackground=[('selected',ACCENT)],indicatorforeground=[('selected',RECESS),('!selected',ACCENT)])
    style.configure('TCombobox',fieldbackground=RECESS,background=PLATE,foreground=TEXT,arrowcolor=ACCENT,bordercolor=LINE,lightcolor=LINE,darkcolor=RECESS,font=small,padding=5)
    style.map('TCombobox',fieldbackground=[('readonly',RECESS)],foreground=[('readonly',TEXT)],selectbackground=[('readonly',RECESS)],selectforeground=[('readonly',TEXT)])
    style.configure('TEntry',fieldbackground=RECESS,foreground=TEXT,insertcolor=ACCENT,bordercolor=LINE,padding=6)
    style.configure('Settings.TEntry',fieldbackground=RECESS,foreground=TEXT,insertcolor=ACCENT,bordercolor=LINE,padding=6)
    style.configure('Treeview',background=RECESS,fieldbackground=RECESS,foreground=TEXT,font=font,rowheight=29,bordercolor=LINE)
    style.configure('Treeview.Heading',background=PLATE,foreground=ACCENT,font=bold,bordercolor=LINE)
    style.map('Treeview',background=[('selected',ACCENT)],foreground=[('selected',RECESS)])
    style.map('Treeview.Heading',background=[('active',PLATE)],foreground=[('active',TEXT)])
    style.configure('Vertical.TScrollbar',background=PLATE,troughcolor=RECESS,arrowcolor=ACCENT,bordercolor=LINE,lightcolor=LINE,darkcolor=RECESS)
    style.configure('Horizontal.TScale',background=BG,troughcolor=RECESS,bordercolor=LINE,lightcolor=LINE,darkcolor=PLATE)
    return style

def rail(parent,height=8):
    """Thin NorseLine-blue navigation strip, purely native canvas geometry."""
    import tkinter as tk
    c=tk.Canvas(parent,height=height,bg=BLUE,highlightthickness=0,bd=0)
    def paint(event):
        w=event.width;h=event.height;c.delete('rail')
        for x in range(0,w,64):
            c.create_line(x,0,x+24,h,fill=ACCENT,width=1,tags='rail')
        c.create_line(0,0,w,0,fill=ACCENT,tags='rail')
        c.create_line(0,h-1,w,h-1,fill=RECESS,tags='rail')
    c.bind('<Configure>',paint)
    return c

def portrait_mount(canvas,size):
    """Blue instrument bezel and corner details outside the sprite artwork."""
    canvas.delete('mount')
    canvas.create_rectangle(2,2,size-3,size-3,outline=LINE,width=2,tags='mount')
    canvas.create_rectangle(7,7,size-8,size-8,outline=RECESS,width=1,tags='mount')
    for x,y in ((8,8),(size-9,8),(8,size-9),(size-9,size-9)):
        canvas.create_oval(x-3,y-3,x+3,y+3,fill=PLATE,outline=MUTED,tags='mount')
        canvas.create_line(x-2,y+1,x+2,y-1,fill=RECESS,tags='mount')
    for side in (1,-1):
        x=14 if side==1 else size-15
        for y in range(32,size-30,13):
            canvas.create_line(x,y,x+side*6,y,fill=LINE,tags='mount')

def gauge_color(index,value):
    """Presentation only: retain the original string and unknown marker."""
    if value=='—':return MUTED
    if index<3 and isinstance(value,str) and value.endswith('%'):
        try:
            level=int(value[:-1])
            return CRITICAL if level<=(25 if index==0 else 30) else WARNING if level<50 else READY
        except ValueError:pass
    return ACCENT
