"""Auto-polissage (Scrub) pour How They Built the Pyramids.

Bouge la souris de gauche à droite en continu pour frotter les briques.
  F8  : démarrer / mettre en pause
  F10 : quitter
Ne bouge que si la fenêtre du jeu (pyramid.exe) est au premier plan.
"""
import time

from pynput import keyboard

from combo_bot import INPUT, _send, game_in_front

# --- Réglages -------------------------------------------------------------
AMPLITUDE = 300    # distance d'un aller (px souris)
STEPS = 6          # petits pas par aller (mouvement plus "naturel")
STEP_SLEEP = 0.01  # pause entre deux pas (s) -> ~8 allers-retours / s


def nudge(dx):
    i = INPUT(type=0)
    i.u.mi.dx = int(dx)
    i.u.mi.dwFlags = 0x0001  # MOVE relatif
    _send(i)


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
    direction = 1
    while running:
        if not active or not game_in_front():
            time.sleep(0.05)
            continue
        for _ in range(STEPS):
            nudge(direction * AMPLITUDE / STEPS)
            time.sleep(STEP_SLEEP)
        direction = -direction


if __name__ == "__main__":
    main()
