# pyramid-bot

Scripts Python qui jouent automatiquement les mini-jeux de **How They Built the Pyramids** (Steam).
Chaque script lit l'écran (capture de pixels), décide quoi faire et envoie la souris/le clavier au jeu.

| Script | Mini-jeu | Ce qu'il fait |
|---|---|---|
| `combo_bot.py` | **COMBO** (fabrication de briques) | Clique quand l'aiguille passe au centre de la zone dorée |
| `belt_bot.py` | **BELT** (tapis roulant) | Tapote `S` pour garder ta vitesse au maximum |
| `carve_bot.py` | **Carve the …** (gravure) | Suit les lignes blanches du motif à la souris, finit le bloc et enchaîne |
| `scrub_bot.py` | **Scrub** (polissage) | Bouge la souris de gauche à droite en continu |

## Installation

Prérequis : **Windows 10/11** et **Python 3.12+** ([python.org](https://www.python.org/downloads/), coche « Add Python to PATH »).

```powershell
git clone https://github.com/Beyou-Pro/pyramid-bot.git
cd pyramid-bot
python -m pip install -r requirements.txt
```

## Utilisation

1. Lance le jeu en **plein écran** et ouvre le mini-jeu voulu.
2. Dans un terminal, lance le script correspondant, par exemple :
   ```powershell
   python combo_bot.py
   ```
3. Reviens dans le jeu et appuie sur **F8** pour démarrer / mettre en pause. **F10** quitte le script.

Les scripts n'envoient rien quand la fenêtre du jeu (`pyramid.exe`) n'est pas au premier plan : tu peux passer sur une autre fenêtre sans risque.

## Détail de chaque script

### `combo_bot.py` — COMBO
- Lit une ligne de pixels de la barre ~160 fois par seconde : repère l'aiguille (blanche) et le centre de la zone dorée.
- Calcule la vitesse de l'aiguille et clique un peu **avant** qu'elle atteigne le centre, pour compenser la latence du jeu (~15 ms).
- Résultat testé : aucun raté, coups notés « GOOD ».
- Réglages : `LEAD_S` (augmente si les clics arrivent trop tard, baisse s'ils arrivent trop tôt), `TOLERANCE_PX`, `AUTO_RACK_AFTER` (appuie sur Espace tous les N clics ; 0 = jamais).

### `belt_bot.py` — BELT
- La barre jaune = ta vitesse (monte à chaque appui sur `S`, redescend seule) ; le repère rouge = vitesse du tapis, qui suit le jaune avec du retard.
- Tapote `S` dès que le jaune n'est plus assez devant le rouge → les deux finissent au bout de la barre (≈14 m/s).
- Ne fait pas le « hop off » (Espace / Q), c'est à toi de descendre.
- Réglages : `MARGIN_PX`, `MIN_GAP_S`, `KEY_SCAN` (touche utilisée, scan code de `S` par défaut).

### `carve_bot.py` — Gravure
- Détecte les lignes blanches du motif (et les deux bordures haut/bas), calcule leur trait central (squelette) et le suit clic gauche enfoncé, **en un seul passage**, puis repasse uniquement sur les vrais restes.
- Utilise de vrais mouvements de souris (`SendInput`) : le jeu ignore les déplacements « téléportés » pendant la gravure.
- Le jeu limite la quantité de gravure par face (« No room for more on this face ») : graver hors des lignes fait chuter le score.
- **Passe en ciseau fin** (molette) avant de lancer : si l'aide en bas affiche « [Wheel] fine chisel », tu es en ciseau large.
- Touches : **F8** grave le bloc affiché puis appuie sur Entrée ; **F9** mode continu (grave, finit, attend le bloc suivant, recommence ; s'arrête si le bac est vide) ; **F10** quitte.
- Résultat testé : 97 % « masterful » (×2,5 à ×2,8), ~4 s par bloc.
- Réglages : `STEP_SLEEP` (augmente si des bouts de ligne sont sautés), `AUTO_FINISH`, `PASSES`.

### `scrub_bot.py` — Polissage
- Envoie des allers-retours de souris (~8 par seconde).
- Mets-le en pause (F8) avant de prendre les briques ou de partir avec `E`, sinon la caméra continue de bouger.
- Réglages : `AMPLITUDE`, `STEP_SLEEP`.

## Limites

- Les positions et couleurs ont été mesurées en **2560×1440 plein écran**. Elles sont mises à l'échelle automatiquement selon la largeur de l'écran, mais une autre résolution ou un autre ratio peut demander de réajuster les constantes en haut des scripts (`BAR_Y`, `BAR_X0`, `REF`, …).
- Un seul écran est lu : le jeu doit être sur l'écran principal.
- `belt_bot.py`, `carve_bot.py` et `scrub_bot.py` réutilisent des fonctions de `combo_bot.py` : garde les fichiers dans le même dossier.
