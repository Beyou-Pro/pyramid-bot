"""Auto-tapis (BELT) pour How They Built the Pyramids.

Tapote S pour garder la barre jaune (ta vitesse) devant le repère rouge (vitesse du tapis).
  F8  : démarrer / mettre en pause
  F10 : quitter
Ne tape que si la fenêtre du jeu (pyramid.exe) est au premier plan.
"""
import time

import mss
import numpy as np
from pynput import keyboard

from combo_bot import INPUT, SCALE, _send, game_in_front

# --- Réglages -------------------------------------------------------------
MARGIN_PX = 45     # on tape quand le jaune est à moins de ça devant le rouge (px à 2560)
MIN_GAP_S = 0.09   # délai mini entre deux appuis
HOLD_S = 0.03      # durée d'un appui
KEY_SCAN = 0x1F    # touche S (scan code)

# Barre mesurée en 2560x1440
BAR_Y, BAR_X0, BAR_X1 = 1195, 1176, 1676
ROW = {"left": int(BAR_X0 * SCALE), "top": int(BAR_Y * SCALE),
       "width": int((BAR_X1 - BAR_X0) * SCALE), "height": 1}
FILL_START = (1206 - BAR_X0) * SCALE  # le jaune démarre toujours ici
MARGIN = MARGIN_PX * SCALE


def key(down):
    i = INPUT(type=1)
    i.u.ki.wScan = KEY_SCAN
    i.u.ki.dwFlags = 0x0008 | (0 if down else 0x0002)
    _send(i)


def read_bar(sct):
    """(x_rouge, x_fin_jaune) ou None si la barre BELT n'est pas affichée."""
    px = np.asarray(sct.grab(ROW))[0, :, :3].astype(int)
    b, g, r = px[:, 0], px[:, 1], px[:, 2]
    red = np.flatnonzero((r > 170) & (g < 90) & (b < 60))
    yel = np.flatnonzero((r > 180) & (g > 140) & (b < 120))
    if not (2 <= red.size <= 12 * SCALE):
        return None
    if yel.size and abs(yel.min() - FILL_START) > 4 * SCALE:
        return None  # pas la barre (autre chose de jaune à l'écran)
    return red.mean(), (yel.max() if yel.size else FILL_START)


running, active = True, False


def on_key(k):
    global running, active
    if k == keyboard.Key.f8:
        active = not active
        print("ACTIF" if active else "pause")
    elif k == keyboard.Key.f10:
        running = False
        return False


def main():
    print("F8 = démarrer/pause, F10 = quitter")
    keyboard.Listener(on_press=on_key).start()
    last_tap, taps = 0.0, 0
    with mss.MSS() if hasattr(mss, "MSS") else mss.mss() as sct:
        while running:
            if not active or not game_in_front():
                time.sleep(0.05)
                continue
            res = read_bar(sct)
            t = time.perf_counter()
            if res and res[1] - res[0] < MARGIN and t - last_tap > MIN_GAP_S:
                key(True)
                time.sleep(HOLD_S)
                key(False)
                last_tap = t
                taps += 1
                if taps % 20 == 0:
                    print(f"{taps} appuis, avance={res[1] - res[0]:.0f}px")
            time.sleep(0.005)


if __name__ == "__main__":
    main()
