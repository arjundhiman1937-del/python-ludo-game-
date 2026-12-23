import math
import random
import tkinter as tk
 
FONT = "Segoe UI"
S = 46                     
OX = OY = 15               
BG = "#141824"
PANEL = "#1f2433"
BOARD_BG = "#eef0f6"
 
COL = {"red": "#e5484d", "green": "#30a46c", "yellow": "#f5b912", "blue": "#3e63dd"}
NAME = {c: c.capitalize() for c in COL}
ORDER = ["red", "green", "yellow", "blue"]           
START = {"red": 0, "green": 13, "yellow": 26, "blue": 39}
SAFE = {0, 13, 26, 39, 8, 21, 34, 47}              
YARD = {"red": (0, 0), "green": (9, 0), "yellow": (9, 9), "blue": (0, 9)}
DIRS = {"red": (-1, 0), "green": (0, -1), "yellow": (1, 0), "blue": (0, 1)}
HOME_COL = {
    "red": [(1 + k, 7) for k in range(5)],
    "green": [(7, 1 + k) for k in range(5)],
    "yellow": [(13 - k, 7) for k in range(5)],
    "blue": [(7, 13 - k) for k in range(5)],
}
 
 
def build_ring():
    r = []
    r += [(c, 6) for c in range(1, 6)]
    r += [(6, y) for y in range(5, -1, -1)]
    r += [(7, 0), (8, 0)]
    r += [(8, y) for y in range(1, 6)]
    r += [(c, 6) for c in range(9, 15)]
    r += [(14, 7), (14, 8)]
    r += [(c, 8) for c in range(13, 8, -1)]
    r += [(8, y) for y in range(9, 15)]
    r += [(7, 14), (6, 14)]
    r += [(6, y) for y in range(13, 8, -1)]
    r += [(c, 8) for c in range(5, -1, -1)]
    r += [(0, 7), (0, 6)]
    assert len(r) == 52
    return r
 
 
RING = build_ring()
 

def mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))
 
 
def tint(c, t):
    return mix(c, "#ffffff", t)
 
 
def shade(c, t):
    return mix(c, "#000000", t)
 
 
def fg_for(c):
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return "#1b1f2a" if (0.299 * r + 0.587 * g + 0.114 * b) > 170 else "#ffffff"
 
 
def cell_xy(c, r):
    return OX + (c + 0.5) * S, OY + (r + 0.5) * S
 
 
def pt(ux, uy):
    return OX + ux * S, OY + uy * S
 
 
def rr(cv, x1, y1, x2, y2, r, **kw):
    """Rounded rectangle."""
    p = [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
         x2, y1 + r, x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2,
         x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r,
         x1, y1 + r, x1, y1]
    return cv.create_polygon(p, smooth=True, **kw)
 
 
def star(cv, cx, cy, R, r, **kw):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rad = R if k % 2 == 0 else r
        pts += [cx + rad * math.cos(a), cy + rad * math.sin(a)]
    return cv.create_polygon(pts, **kw)
 
 
class FlatButton(tk.Label):
    """Simple modern-looking button (Label based, so colours work on every OS)."""
 
    def __init__(self, master, text, command, bg, size=13, padx=22, pady=10, width=None):
        kw = {"width": width} if width else {}
        super().__init__(master, text=text, bg=bg, fg=fg_for(bg),
                         font=(FONT, size, "bold"), padx=padx, pady=pady,
                         cursor="hand2", **kw)
        self.command, self.base, self.fg, self.enabled = command, bg, fg_for(bg), True
        self.bind("<Enter>", lambda e: self._paint(True))
        self.bind("<Leave>", lambda e: self._paint(False))
        self.bind("<Button-1>", self._click)
 
    def _paint(self, hover=False):
        if not self.enabled:
            self.config(bg="#3a4055", fg="#7c849c", cursor="arrow")
        else:
            self.config(bg=tint(self.base, 0.15) if hover else self.base,
                        fg=self.fg, cursor="hand2")
 
    def _click(self, _e):
        if self.enabled and self.command:
            self.command()
 
    def set_color(self, c):
        self.base, self.fg = c, fg_for(c)
        self._paint()
 
    def set_enabled(self, on):
        self.enabled = on
        self._paint()
 
    def set_text(self, t):
        self.config(text=t)
 
 
#  Game
class Ludo:
    def __init__(self, root):
        self.root = root
        root.title("Ludo")
        root.geometry("1000x720")
        root.resizable(False, False)
        root.configure(bg=BG)
 
        self.players, self.cpu, self.pos = [], set(), {}
        self.cur, self.sixes, self.dice = 0, 0, None
        self.state = "menu"           # menu | roll | rolling | choose | moving | over
        self.movable, self.hits = [], []
        self.anim = None
        self.fx, self.confetti = [], []
        self.gen, self.tickn, self.winner = 0, 0, None
 
        self.cv = tk.Canvas(root, width=720, height=720, bg=BG, highlightthickness=0)
        self.cv.pack(side="left")
        self.cv.bind("<Button-1>", self.on_click)
        self.cv.bind("<Motion>", self.on_motion)
        root.bind("<space>", lambda e: self.do_roll())
        root.bind("<Return>", lambda e: self.do_roll())
 
        self.build_panel()
        self.draw_board()
        self.build_menu()
        self.show_menu()
        self.tick()
 
    #  UI
    def build_panel(self):
        p = tk.Frame(self.root, bg=PANEL, width=280)
        p.pack(side="right", fill="y")
        p.pack_propagate(False)
        tk.Label(p, text="LUDO", font=(FONT, 36, "bold"), fg="#ffffff", bg=PANEL).pack(pady=(20, 0))
        tk.Label(p, text="classic board game", font=(FONT, 10), fg="#8b93ad", bg=PANEL).pack()
        self.turn_lbl = tk.Label(p, text="", font=(FONT, 16, "bold"), fg="#fff",
                                 bg=PANEL, width=18, pady=8)
        self.turn_lbl.pack(pady=(16, 6))
        self.dice_cv = tk.Canvas(p, width=170, height=170, bg=PANEL, highlightthickness=0)
        self.dice_cv.pack()
        self.roll_btn = FlatButton(p, "ROLL DICE", self.do_roll, "#666666", size=15, width=14, pady=12)
        self.roll_btn.pack(pady=(4, 8))
        self.msg = tk.Label(p, text="", wraplength=240, font=(FONT, 11), fg="#c8cde0",
                            bg=PANEL, height=3, justify="center")
        self.msg.pack()
        self.score_cv = tk.Canvas(p, width=250, height=150, bg=PANEL, highlightthickness=0)
        self.score_cv.pack(pady=4)
        FlatButton(p, "NEW GAME", self.show_menu, "#3a4160", size=11, width=16, pady=8).pack(side="bottom", pady=18)
 
    def build_menu(self):
        m = tk.Frame(self.root, bg=BG)
        self.menu = m
        top = tk.Canvas(m, width=420, height=150, bg=BG, highlightthickness=0)
        top.pack(pady=(70, 0))
        for k, c in enumerate(ORDER):
            x = 105 + k * 70
            top.create_oval(x - 24, 100 - 24, x + 24, 100 + 24, fill=COL[c], outline=shade(COL[c], .3), width=3)
            top.create_oval(x - 12, 100 - 15, x - 4, 100 - 7, fill="#ffffff", outline="")
        top.create_text(210, 40, text="LUDO", font=(FONT, 54, "bold"), fill="#ffffff")
        tk.Label(m, text="choose a game mode", font=(FONT, 12), fg="#8b93ad", bg=BG).pack(pady=(6, 18))
        modes = [
            ("2 PLAYERS", ["red", "yellow"], []),
            ("3 PLAYERS", ["red", "green", "yellow"], []),
            ("4 PLAYERS", list(ORDER), []),
            ("YOU  vs  COMPUTER", ["red", "yellow"], ["yellow"]),
            ("YOU  vs  3 COMPUTERS", list(ORDER), ["green", "yellow", "blue"]),
        ]
        for i, (t, pl, cp) in enumerate(modes):
            FlatButton(m, t, lambda pl=pl, cp=cp: self.start_game(pl, cp),
                       COL[ORDER[i % 4]], size=14, width=24, pady=11).pack(pady=6)
        tk.Label(m, text="Space / Enter = roll dice   |   Click a glowing token to move it",
                 font=(FONT, 10), fg="#6b7390", bg=BG).pack(pady=(24, 0))
 
    def show_menu(self):
        self.gen += 1
        self.state = "menu"
        self.anim = None
        self.menu.place(x=0, y=0, relwidth=1, relheight=1)
        self.menu.lift()
 
    #  Board
    def draw_board(self):
        cv = self.cv
        rr(cv, OX - 10, OY - 10, OX + 15 * S + 10, OY + 15 * S + 10, 20,
           fill=BOARD_BG, outline="#0b0e16", width=3)
        for color, (ox, oy) in YARD.items():
            x1, y1 = pt(ox, oy)
            x2, y2 = pt(ox + 6, oy + 6)
            rr(cv, x1 + 1, y1 + 1, x2 - 1, y2 - 1, 16, fill=COL[color],
               outline=shade(COL[color], .25), width=2)
            a1, b1 = pt(ox + 1, oy + 1)
            a2, b2 = pt(ox + 5, oy + 5)
            rr(cv, a1, b1, a2, b2, 14, fill=tint(COL[color], .88),
               outline=shade(COL[color], .15), width=2)
            for k in range(4):
                x, y = pt(ox + 2 + 2 * (k % 2), oy + 2 + 2 * (k // 2))
                r = .42 * S
                cv.create_oval(x - r, y - r, x + r, y + r, fill=tint(COL[color], .55),
                               outline=COL[color], width=2)
        h = S / 2
        for idx, (c, r) in enumerate(RING):
            x, y = cell_xy(c, r)
            fill = "#ffffff"
            for color, s in START.items():
                if idx == s:
                    fill = COL[color]
            cv.create_rectangle(x - h, y - h, x + h, y + h, fill=fill, outline="#b9bfd0")
            if idx in SAFE:
                is_start = idx in START.values()
                star(cv, x, y, .34 * S, .15 * S, fill="#ffffff" if is_start else "#aab2c8", outline="")
        for color, cells in HOME_COL.items():
            for c, r in cells:
                x, y = cell_xy(c, r)
                cv.create_rectangle(x - h, y - h, x + h, y + h, fill=tint(COL[color], .35), outline="#b9bfd0")
            x, y = cell_xy(*cells[-1])
            dx, dy = DIRS[color]
            dx, dy = -dx, -dy
            cv.create_polygon(x + dx * 12, y + dy * 12,
                              x - dx * 6 - dy * 9, y - dy * 6 + dx * 9,
                              x - dx * 6 + dy * 9, y - dy * 6 - dx * 9,
                              fill="#ffffff", outline="")
        x1, y1 = pt(6, 6)
        x2, y2 = pt(9, 9)
        cx, cy = pt(7.5, 7.5)
        tri = {"red": (x1, y1, x1, y2), "green": (x1, y1, x2, y1),
               "yellow": (x2, y1, x2, y2), "blue": (x1, y2, x2, y2)}
        for color, (ax, ay, bx, by) in tri.items():
            cv.create_polygon(ax, ay, bx, by, cx, cy, fill=COL[color], outline=shade(COL[color], .25), width=2)
        cv.create_oval(cx - 11, cy - 11, cx + 11, cy + 11, fill="#ffffff", outline="#0b0e16", width=2)
 
    #  Tokens
    def slot_xy(self, color, i, rel):
        if rel == -1:
            ox, oy = YARD[color]
            x, y = pt(ox + 2 + 2 * (i % 2), oy + 2 + 2 * (i // 2))
            return x, y, "yard"
        if rel <= 50:
            x, y = cell_xy(*RING[(START[color] + rel) % 52])
            return x, y, "ring"
        if rel <= 55:
            x, y = cell_xy(*HOME_COL[color][rel - 51])
            return x, y, "col"
        dx, dy = DIRS[color]
        cx, cy = pt(7.5, 7.5)
        k = i - 1.5
        return (cx + dx * .62 * S + (-dy) * k * .28 * S,
                cy + dy * .62 * S + dx * k * .28 * S, "fin")
 
    def draw_token(self, x, y, r, color, lift=0):
        cv = self.cv
        cv.create_oval(x - r * .9, y + r * .35, x + r * .9, y + r * 1.05,
                       fill="#9aa1b5", outline="", tags="tok")
        cv.create_oval(x - r, y - r - lift, x + r, y + r - lift, fill=COL[color],
                       outline=shade(COL[color], .35), width=2, tags="tok")
        q = r * .62
        cv.create_oval(x - q, y - q - lift, x + q, y + q - lift,
                       fill=tint(COL[color], .3), outline="", tags="tok")
        cv.create_oval(x - r * .55, y - r * .65 - lift, x - r * .15, y - r * .3 - lift,
                       fill="#ffffff", outline="", tags="tok")
 
    def draw_tokens(self):
        cv = self.cv
        cv.delete("tok")
        cv.delete("fx")
        if not self.players:
            return
        self.hits = []
        cur = self.players[self.cur]
        choosing = self.state == "choose"
        items = []
        for color in self.players:
            for i, rel in enumerate(self.pos[color]):
                if self.anim and self.anim[0] == color and self.anim[1] == i:
                    continue
                x, y, kind = self.slot_xy(color, i, rel)
                items.append((color, i, x, y, kind))
 
        if choosing:
            for i in self.movable:
                rel = self.pos[cur][i]
                t = 0 if rel == -1 else rel + self.dice
                gx, gy, _ = self.slot_xy(cur, i, t)
                cv.create_oval(gx - 17, gy - 17, gx + 17, gy + 17, outline=COL[cur],
                               width=3, dash=(5, 3), tags="tok")
 
        groups = {}
        for it in items:
            key = (round(it[2]), round(it[3])) if it[4] in ("ring", "col") else ("u", it[0], it[1])
            groups.setdefault(key, []).append(it)
        pulse = math.sin(self.tickn * .35)
        for key in sorted(groups, key=lambda k: groups[k][0][3]):
            g = groups[key]
            n = len(g)
            base_r = .34 * S if g[0][4] != "fin" else .16 * S
            if n > 1:
                cols = math.ceil(math.sqrt(n))
                rows = math.ceil(n / cols)
                sp = (.26 if n <= 4 else .2) * S
                base_r = (.26 if n <= 4 else .19) * S
            for k, (color, i, x, y, kind) in enumerate(g):
                if n > 1:
                    cx_, cy_ = k % cols, k // cols
                    x += (cx_ - (cols - 1) / 2) * sp
                    y += (cy_ - (rows - 1) / 2) * sp
                if choosing and color == cur and i in self.movable:
                    rg = base_r + 5 + 2 * pulse
                    cv.create_oval(x - rg, y - rg, x + rg, y + rg, outline="#141824", width=4, tags="tok")
                    rg -= 2
                    cv.create_oval(x - rg, y - rg, x + rg, y + rg, outline="#ffffff", width=2, tags="tok")
                    self.hits.append((x, y, max(base_r, .3 * S), i))
                self.draw_token(x, y, base_r, color)
 
        if self.anim:
            color, i, x, y, hop = self.anim
            self.draw_token(x, y, .36 * S, color, lift=hop)
 
        for f in self.fx:                 
            t = f[2] / 10
            r = 8 + 40 * t
            cv.create_oval(f[0] - r, f[1] - r, f[0] + r, f[1] + r, outline=f[3],
                           width=max(1, int(6 * (1 - t))), tags="fx")
            for a in range(8):
                ang = a * math.pi / 4 + t
                d = 10 + 45 * t
                px, py = f[0] + d * math.cos(ang), f[1] + d * math.sin(ang)
                cv.create_oval(px - 3, py - 3, px + 3, py + 3, fill=f[3], outline="", tags="fx")
        for p in self.confetti:
            cv.create_rectangle(p[0], p[1], p[0] + p[5], p[1] + p[5] * .6, fill=p[4], outline="", tags="fx")
        if self.state == "over" and self.winner:
            w = self.winner
            rr(cv, 130, 300, 590, 420, 26, fill="#141824", outline=COL[w], width=5, tags="fx")
            cv.create_text(360, 345, text=f"{NAME[w].upper()} WINS!", font=(FONT, 36, "bold"),
                           fill=COL[w], tags="fx")
            cv.create_text(360, 393, text="press NEW GAME to play again", font=(FONT, 12),
                           fill="#c8cde0", tags="fx")
 
    #  Ticker / fx
    def tick(self):
        self.tickn += 1
        for f in self.fx:
            f[2] += 1
        self.fx = [f for f in self.fx if f[2] <= 10]
        for p in self.confetti:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += .18
        self.confetti = [p for p in self.confetti if p[1] < 730]
        if self.state == "choose" or self.fx or self.confetti or self.state == "over":
            self.draw_tokens()
        self.root.after(40, self.tick)
 
    def later(self, ms, fn):
        g = self.gen
 
        def run():
            if g == self.gen:
                fn()
        self.root.after(ms, run)
 
    #  Dice
    def draw_die(self, val, ang=0.0, scale=1.0, lift=0.0):
        c = self.dice_cv
        c.delete("all")
        color = COL[self.players[self.cur]] if self.players else "#888888"
        cx, cy = 85, 88 - lift
        sw = 44 * (1 - lift / 90)
        c.create_oval(85 - sw, 138, 85 + sw, 152, fill="#171a26", outline="")
        h = 46 * scale
        rad = h * .3
        pts = []
        corners = [(1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)]
        ca, sa = math.cos(ang), math.sin(ang)
        for sx, sy, a0 in corners:
            mx, my = sx * (h - rad), sy * (h - rad)
            for s in range(7):
                t = math.radians(a0 + s * 15)
                px, py = mx + rad * math.cos(t), my + rad * math.sin(t)
                pts += [cx + px * ca - py * sa, cy + px * sa + py * ca]
        c.create_polygon(pts, fill="#ffffff", outline=color, width=5)
        if val is None:
            c.create_text(cx, cy, text="?", font=(FONT, 40, "bold"), fill=color)
            return
        lay = {1: [(0, 0)], 2: [(-.5, -.5), (.5, .5)], 3: [(-.5, -.5), (0, 0), (.5, .5)],
               4: [(-.5, -.5), (.5, -.5), (-.5, .5), (.5, .5)],
               5: [(-.5, -.5), (.5, -.5), (0, 0), (-.5, .5), (.5, .5)],
               6: [(-.5, -.55), (.5, -.55), (-.5, 0), (.5, 0), (-.5, .55), (.5, .55)]}[val]
        pr = h * .13
        pc = shade(color, .25)
        for ux, uy in lay:
            px, py = ux * h * .9, uy * h * .9
            x, y = cx + px * ca - py * sa, cy + px * sa + py * ca
            c.create_oval(x - pr, y - pr, x + pr, y + pr, fill=pc, outline="")
 
    def anim_dice(self, v, done):
        n = 15
 
        def frame(f):
            t = f / (n - 1)
            val = v if f == n - 1 else random.randint(1, 6)
            ang = (1 - t) ** 2 * f * .8
            bounce = abs(math.sin(f * .85)) * 36 * (1 - t)
            self.draw_die(val, ang, 1.0, bounce)
            if f < n - 1:
                self.later(28 + int(t * t * 100), lambda: frame(f + 1))
            else:
                pop(0)
 
        def pop(k):
            sc = [1.16, 1.07, 1.0][k]
            self.draw_die(v, 0, sc, 0)
            if k < 2:
                self.later(55, lambda: pop(k + 1))
            else:
                self.later(200, done)
        frame(0)
 
    #  Game flow
    def start_game(self, players, cpu):
        self.menu.place_forget()
        self.gen += 1
        self.players = players
        self.cpu = set(cpu)
        self.pos = {c: [-1] * 4 for c in players}
        self.cur, self.sixes, self.dice = 0, 0, None
        self.anim, self.fx, self.confetti, self.winner = None, [], [], None
        self.movable = []
        self.draw_tokens()
        self.begin_turn()
 
    def cur_color(self):
        return self.players[self.cur]
 
    def begin_turn(self):
        color = self.cur_color()
        self.state = "roll"
        self.movable = []
        self.dice = None
        self.turn_lbl.config(text=f"{NAME[color]}'s turn" + ("  (CPU)" if color in self.cpu else ""),
                             bg=COL[color], fg=fg_for(COL[color]))
        self.roll_btn.set_color(COL[color])
        self.draw_die(None)
        self.update_score()
        self.draw_tokens()
        if color in self.cpu:
            self.roll_btn.set_enabled(False)
            self.msg.config(text=f"{NAME[color]} is thinking...")
            self.later(800, lambda: self.do_roll(True))
        else:
            self.roll_btn.set_enabled(True)
            self.msg.config(text=f"{NAME[color]}, roll the dice!")
 
    def next_turn(self):
        self.sixes = 0
        self.cur = (self.cur + 1) % len(self.players)
        self.begin_turn()
 
    def do_roll(self, auto=False):
        if self.state != "roll":
            return
        if not auto and self.cur_color() in self.cpu:
            return
        self.state = "rolling"
        self.roll_btn.set_enabled(False)
        v = random.randint(1, 6)
        self.msg.config(text="Rolling...")
        self.anim_dice(v, lambda: self.on_rolled(v))
 
    def can_move(self, color, i, v):
        rel = self.pos[color][i]
        return v == 6 if rel == -1 else rel + v <= 56
 
    def on_rolled(self, v):
        color = self.cur_color()
        self.dice = v
        self.sixes = self.sixes + 1 if v == 6 else 0
        if self.sixes == 3:
            self.msg.config(text="Three 6s in a row - turn lost!")
            self.later(1200, self.next_turn)
            return
        self.movable = [i for i in range(4) if self.can_move(color, i, v)]
        if not self.movable:
            self.msg.config(text=f"{NAME[color]} rolled {v} - no moves")
            self.later(1000, self.next_turn)
            return
        if color in self.cpu:
            i = self.cpu_pick(color, v)
            self.msg.config(text=f"{NAME[color]} rolled {v}")
            self.later(600, lambda: self.move_token(i))
        elif len(self.movable) == 1:
            self.msg.config(text=f"Rolled {v}")
            i = self.movable[0]
            self.later(450, lambda: self.move_token(i))
        else:
            self.state = "choose"
            self.msg.config(text=f"Rolled {v} - click a glowing token")
 
    def opp_at(self, color, ring_idx):
        out = {}
        for oc in self.players:
            if oc == color:
                continue
            at = [j for j, r in enumerate(self.pos[oc])
                  if 0 <= r <= 50 and (START[oc] + r) % 52 == ring_idx]
            if at:
                out[oc] = at
        return out
 
    def cpu_pick(self, color, v):
        best, best_s = self.movable[0], -1
        for i in self.movable:
            rel = self.pos[color][i]
            t = 0 if rel == -1 else rel + v
            s = t * .5 + random.random()
            if rel == -1:
                s += 60
            if t == 56:
                s += 80
            if 0 <= t <= 50:
                idx = (START[color] + t) % 52
                if idx in SAFE:
                    s += 30
                elif any(len(a) == 1 for a in self.opp_at(color, idx).values()):
                    s += 100
            elif 51 <= t < 56:
                s += 25
            if s > best_s:
                best, best_s = i, s
        return best
 
    def on_motion(self, e):
        over = self.state == "choose" and any((e.x - x) ** 2 + (e.y - y) ** 2 <= r * r for x, y, r, _ in self.hits)
        self.cv.config(cursor="hand2" if over else "")
 
    def on_click(self, e):
        if self.state != "choose":
            return
        best, bd = None, 1e9
        for x, y, r, i in self.hits:
            d = (e.x - x) ** 2 + (e.y - y) ** 2
            if d <= r * r and d < bd:
                best, bd = i, d
        if best is not None:
            self.move_token(best)
 
    #  Moving
    def move_token(self, i):
        color = self.cur_color()
        rel = self.pos[color][i]
        v = self.dice
        path = [0] if rel == -1 else list(range(rel + 1, rel + v + 1))
        self.state = "moving"
        self.movable = []
        self.cv.config(cursor="")
        self.step_anim(color, i, rel, path, 0)
 
    def step_anim(self, color, i, prev, path, k):
        if k == len(path):
            self.finish_move(color, i, path[-1])
            return
        x0, y0, _ = self.slot_xy(color, i, prev)
        x1, y1, _ = self.slot_xy(color, i, path[k])
        frames = 6
 
        def f(n):
            t = n / frames
            self.anim = (color, i, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                         math.sin(math.pi * t) * 12)
            self.draw_tokens()
            if n < frames:
                self.later(16, lambda: f(n + 1))
            else:
                self.step_anim(color, i, path[k], path, k + 1)
        f(0)
 
    def finish_move(self, color, i, rel):
        self.anim = None
        self.pos[color][i] = rel
        captured = False
        if 0 <= rel <= 50:
            idx = (START[color] + rel) % 52
            if idx not in SAFE:
                for oc, at in self.opp_at(color, idx).items():
                    if len(at) == 1:                  
                        x, y, _ = self.slot_xy(oc, at[0], self.pos[oc][at[0]])
                        self.fx.append([x, y, 0, COL[oc]])
                        self.pos[oc][at[0]] = -1
                        captured = True
        reached = rel == 56
        self.draw_tokens()
        self.update_score()
        if all(r == 56 for r in self.pos[color]):
            self.win(color)
            return
        extra = self.dice == 6 or captured or reached
        if captured:
            self.msg.config(text="Captured! Roll again")
        elif reached:
            self.msg.config(text="Home! Roll again")
        elif self.dice == 6:
            self.msg.config(text="You rolled a 6 - roll again")
        if extra:
            keep = self.sixes
            self.later(650, lambda: (self.begin_turn(), setattr(self, "sixes", keep)))
        else:
            self.later(250, self.next_turn)
 
    def win(self, color):
        self.state = "over"
        self.winner = color
        self.roll_btn.set_enabled(False)
        self.msg.config(text=f"{NAME[color]} wins the game!")
        for _ in range(110):
            self.confetti.append([random.uniform(0, 720), random.uniform(-300, 0),
                                  random.uniform(-1.5, 1.5), random.uniform(1, 4),
                                  random.choice(list(COL.values()) + ["#ffffff"]),
                                  random.randint(6, 11)])
 
    # --------------------------------------------------------- Scoreboard
    def update_score(self):
        c = self.score_cv
        c.delete("all")
        if not self.players:
            return
        for k, color in enumerate(self.players):
            y = 20 + k * 34
            if k == self.cur and self.state != "over":
                rr(c, 2, y - 15, 248, y + 15, 10, fill="#2d3450", outline="")
            c.create_oval(14, y - 9, 32, y + 9, fill=COL[color], outline=shade(COL[color], .3), width=2)
            c.create_text(44, y, anchor="w", text=NAME[color] + (" (CPU)" if color in self.cpu else ""),
                          font=(FONT, 11, "bold"), fill="#e6e9f5")
            done = sum(1 for r in self.pos[color] if r == 56)
            for j in range(4):
                x = 172 + j * 20
                c.create_oval(x - 6, y - 6, x + 6, y + 6,
                              fill=COL[color] if j < done else PANEL,
                              outline=COL[color], width=2)
 
 
if __name__ == "__main__":
    tk_root = tk.Tk()
    Ludo(tk_root)
    tk_root.mainloop()
 