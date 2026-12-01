"""Auto-gravure (Carve the ...) pour How They Built the Pyramids.

Repère les lignes blanches du motif sur la pierre et les suit au clic gauche.
  F8  : graver le bloc affiché (puis Entrée pour finir si AUTO_FINISH)
  F9  : mode continu on/off (grave, finit, prend le bloc suivant, etc.)
  F10 : quitter
"""
import ctypes
import time

import mss
import numpy as np
from pynput import keyboard
from skimage.measure import label
from skimage.morphology import remove_small_objects, skeletonize

from combo_bot import INPUT, SCALE, _send, game_in_front

# --- Réglages -------------------------------------------------------------
STEP_PX = 5          # pas du tracé (px écran)
STEP_SLEEP = 0.004   # pause entre deux pas (s) : augmente si des bouts sont ratés
PASSES = 2           # 1 passage + 1 repasse sur les vrais restes
MIN_BLOB = 150       # ignore les taches blanches plus petites (px²)
MIN_STROKE = 15      # ignore les traits plus courts (px)
AUTO_FINISH = True   # appuie sur Entrée quand c'est fini
NEW_BLOCK_MIN = 15000  # px blancs mini pour reconnaître un bloc neuf

# Zone de la face de la pierre, mesurée en 2560x1440
REF = (712, 230, 1858, 1120)  # x0, y0, x1, y1
X0, Y0, X1, Y1 = (int(v * SCALE) for v in REF)
REGION = {"left": X0, "top": Y0, "width": X1 - X0, "height": Y1 - Y0}

user32 = ctypes.windll.user32


# --- Souris ---------------------------------------------------------------
VX, VY = user32.GetSystemMetrics(76), user32.GetSystemMetrics(77)  # bureau virtuel
VW, VH = user32.GetSystemMetrics(78), user32.GetSystemMetrics(79)


def move(x, y):
    # vrai mouvement souris (absolu, bureau virtuel) : le jeu l'ignore avec SetCursorPos
    i = INPUT(type=0)
    i.u.mi.dx = int((x - VX) * 65535 / (VW - 1))
    i.u.mi.dy = int((y - VY) * 65535 / (VH - 1))
    i.u.mi.dwFlags = 0x0001 | 0x8000 | 0x4000  # MOVE | ABSOLUTE | VIRTUALDESK
    _send(i)


def mouse(down):
    i = INPUT(type=0)
    i.u.mi.dwFlags = 0x0002 if down else 0x0004
    _send(i)


def press_enter():
    for up in (0, 0x0002):
        i = INPUT(type=1)
        i.u.ki.wScan = 0x1C
        i.u.ki.dwFlags = 0x0008 | up
        _send(i)
        time.sleep(0.03)


# --- Vision ---------------------------------------------------------------
def white_mask(sct):
    img = np.asarray(sct.grab(REGION))[:, :, :3].astype(int)
    b, g, r = img[:, :, 0], img[:, :, 1], img[:, :, 2]
    m = (r > 195) & (g > 185) & (b > 150) & (r - b < 60)
    return remove_small_objects(m, max_size=int(MIN_BLOB * SCALE * SCALE))


NB = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def strokes(mask):
    """Squelette du masque -> liste de tracés [(x, y), ...] en coordonnées écran."""
    sk = skeletonize(mask)
    left = set(zip(*np.nonzero(sk)))

    def neigh(p):
        return [(p[0] + dy, p[1] + dx) for dy, dx in NB if (p[0] + dy, p[1] + dx) in left]

    paths = []
    while left:
        # démarre sur une extrémité si possible (sinon boucle fermée)
        start = next((p for p in left if len(neigh(p)) == 1), next(iter(left)))
        path, p = [start], start
        left.discard(start)
        while True:
            n = neigh(p)
            if not n:
                break
            # préfère continuer tout droit
            if len(path) > 1:
                dy, dx = p[0] - path[-2][0], p[1] - path[-2][1]
                n.sort(key=lambda q: -((q[0] - p[0]) * dy + (q[1] - p[1]) * dx))
            p = n[0]
            left.discard(p)
            path.append(p)
        if len(path) >= MIN_STROKE * SCALE:
            paths.append([(x + X0, y + Y0) for y, x in path])
    return paths


def trace(path):
    pts = path[::max(1, int(STEP_PX * SCALE))] + [path[-1]]
    move(*pts[0])
    time.sleep(0.03)
    mouse(True)
    time.sleep(0.02)
    for x, y in pts[1:]:
        if stop_now:
            break
        move(x, y)
        time.sleep(STEP_SLEEP)
    mouse(False)
    time.sleep(0.02)


def wait_new_block(sct, timeout=8.0):
    """Attend qu'un bloc neuf (beaucoup de blanc) soit arrivé et immobile."""
    end, prev = time.time() + timeout, None
    while time.time() < end and not stop_now:
        m = white_mask(sct)
        if m.sum() > NEW_BLOCK_MIN * SCALE * SCALE:
            if prev is not None and (m ^ prev).sum() < 0.02 * m.sum():
                return True
            prev = m
        time.sleep(0.25)
    return False


def carve_block(sct):
    total = 0
    for _ in range(PASSES):
        if stop_now or not game_in_front():
            return False
        m = white_mask(sct)
        if m.sum() < 50 * SCALE:
            break
        ps = strokes(m)
        total += len(ps)
        for p in ps:
            if stop_now or not game_in_front():
                return False
            trace(p)
        time.sleep(0.15)
    print(f"bloc gravé ({total} traits)")
    return True


# --- Contrôle -------------------------------------------------------------
running, request, continuous, stop_now = True, False, False, False


def on_key(k):
    global running, request, continuous, stop_now
    if k == keyboard.Key.f8:
        request = True
    elif k == keyboard.Key.f9:
        continuous = not continuous
        stop_now = not continuous
        print("continu ON" if continuous else "continu OFF")
    elif k == keyboard.Key.f10:
        running, stop_now = False, True
        return False


def main():
    global request, stop_now
    print("F8 = graver ce bloc, F9 = mode continu, F10 = quitter")
    keyboard.Listener(on_press=on_key).start()
    with mss.MSS() if hasattr(mss, "MSS") else mss.mss() as sct:
        while running:
            if (request or continuous) and game_in_front():
                request, stop_now = False, False
                if carve_block(sct) and AUTO_FINISH:
                    press_enter()
                    if continuous and not wait_new_block(sct):
                        print("pas de nouveau bloc (bac vide ?) -> mode continu OFF")
                        globals()["continuous"] = False
            time.sleep(0.05)


if __name__ == "__main__":
    main()
