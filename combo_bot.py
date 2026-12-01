"""Auto-combo pour How They Built the Pyramids.

Clique (LMB) quand l'aiguille passe dans la zone dorée de la barre COMBO.
  F8  : démarrer / mettre en pause
  F10 : quitter
Le bot ne clique que si la fenêtre du jeu (pyramid.exe) est au premier plan.
"""
import ctypes
import ctypes.wintypes as wt
import time

import mss
import numpy as np
from pynput import keyboard

# --- Réglages -------------------------------------------------------------
TOLERANCE_PX = 16      # écart max aiguille/centre de zone (en px à 2560 de large)
LEAD_S = 0.015        # anticipation de latence (s) : augmente si tu cliques trop tard
COOLDOWN_S = 0.25      # pause après un clic
AUTO_RACK_AFTER = 0    # >0 : appuie sur Espace après N clics réussis (0 = jamais)

# Position de la barre mesurée en 2560x1440, mise à l'échelle automatiquement
REF_W = 2560
BAR_Y, BAR_X0, BAR_X1 = 1215, 890, 1672

user32 = ctypes.windll.user32
user32.SetProcessDPIAware()
SCALE = user32.GetSystemMetrics(0) / REF_W
ROW = {"left": int(BAR_X0 * SCALE), "top": int(BAR_Y * SCALE),
       "width": int((BAR_X1 - BAR_X0) * SCALE), "height": 1}
TOL = TOLERANCE_PX * SCALE

# --- Entrées --------------------------------------------------------------
class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD),
                ("dwFlags", wt.DWORD), ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

class _U(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("pad", ctypes.c_byte * 32)]

class INPUT(ctypes.Structure):
    _fields_ = [("type", wt.DWORD), ("u", _U)]

def _send(*inputs):
    arr = (INPUT * len(inputs))(*inputs)
    user32.SendInput(len(inputs), arr, ctypes.sizeof(INPUT))

def click():
    down, up = INPUT(type=0), INPUT(type=0)
    down.u.mi.dwFlags, up.u.mi.dwFlags = 0x0002, 0x0004
    _send(down, up)

def press_space():
    down, up = INPUT(type=1), INPUT(type=1)
    down.u.ki.wScan = up.u.ki.wScan = 0x39
    down.u.ki.dwFlags, up.u.ki.dwFlags = 0x0008, 0x0008 | 0x0002
    _send(down, up)

def game_in_front():
    hwnd = user32.GetForegroundWindow()
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid.value)
    if not h:
        return False
    buf = ctypes.create_unicode_buffer(260)
    size = wt.DWORD(260)
    ctypes.windll.kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
    ctypes.windll.kernel32.CloseHandle(h)
    return buf.value.lower().endswith("pyramid.exe")

# --- Détection ------------------------------------------------------------
def read_bar(sct):
    """Renvoie (x_aiguille, x_centre_zone) ou None si la barre n'est pas visible."""
    px = np.asarray(sct.grab(ROW))[0, :, :3].astype(int)  # BGRA -> BGR
    b, g, r = px[:, 0], px[:, 1], px[:, 2]
    needle = (r > 235) & (g > 225) & (b > 205)
    zone = (r > 120) & (r - b > 30) & ~needle
    dark = r < 75
    if dark.mean() < 0.5 or not needle.any() or zone.sum() < 20 * SCALE:
        return None
    nx = np.flatnonzero(needle).mean()
    zx = np.flatnonzero(zone)
    return nx, (zx.min() + zx.max()) / 2

# --- Boucle ---------------------------------------------------------------
running = True
active = False

def on_key(key):
    global running, active
    if key == keyboard.Key.f8:
        active = not active
        print("ACTIF" if active else "pause")
    elif key == keyboard.Key.f10:
        running = False
        return False

def main():
    print("F8 = démarrer/pause, F10 = quitter")
    keyboard.Listener(on_press=on_key).start()
    hits, last_click = 0, 0.0
    prev = None  # (t, x)
    with mss.MSS() if hasattr(mss, "MSS") else mss.mss() as sct:
        while running:
            if not active or not game_in_front():
                prev = None
                time.sleep(0.05)
                continue
            t = time.perf_counter()
            res = read_bar(sct)
            if res is None:
                prev = None
                time.sleep(0.01)
                continue
            nx, cx = res
            if not (prev and t - prev[0] < 0.05):
                prev = (t, nx)
                continue
            dt = t - prev[0]
            v = (nx - prev[1]) / dt
            prev = (t, nx)
            # distance signée au centre dans le sens du mouvement (>0 = dépassé)
            d = (nx + v * LEAD_S - cx) * (1 if v >= 0 else -1)
            step = abs(v) * dt  # px parcourus entre deux images
            if t - last_click > COOLDOWN_S and -step / 2 <= d <= TOL:
                click()
                last_click = t
                hits += 1
                print(f"clic #{hits}  aiguille={nx:.0f} centre={cx:.0f} v={v:.0f}px/s")
                if AUTO_RACK_AFTER and hits % AUTO_RACK_AFTER == 0:
                    time.sleep(0.3)
                    press_space()
                    print("rack (Espace)")

if __name__ == "__main__":
    main()
