# Usage: python3 Tools/ui/preview/compose_preview.py world.png docs/images/home_menu_preview.jpg
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import build_home_ui as B
from PIL import Image, ImageDraw
R = os.path.abspath(os.path.join(HERE, "..", "..", "..")); S = R + "/Assets/Resources/MiniSubwayUI/"
W, H = 1080, 1920
img = Image.open(S + "sky.png").convert("RGBA").resize((W, H), Image.LANCZOS)
world = Image.open(sys.argv[1]).convert("RGBA").resize((W, H), Image.LANCZOS)
img.alpha_composite(world)
for name, (x, y, w, h) in B.LAYOUT.items():
    img.alpha_composite(Image.open(S + name + ".png").convert("RGBA"), (x, y))
img.alpha_composite(Image.open(S + "portrait.png").convert("RGBA"), (48, 66))
img.alpha_composite(Image.open(S + "bar_back.png").convert("RGBA"), (210, 170))
img.alpha_composite(Image.open(S + "plus_button.png").convert("RGBA"), (812, 82))
d = ImageDraw.Draw(img)
f = lambda s: B.text_font("LilitaOne-Regular.ttf", s)
def t(text, xy, size, stroke_fill=B.NAVY_DARK, anchor="mm", align="center", stroke=4):
    d.multiline_text(xy, text, font=f(size), fill=(240, 247, 255), anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill, align=align, spacing=2)
t("Joueur", (212, 95), 44, anchor="lm"); t("Niveau 1", (212, 141), 34, anchor="lm"); t("0", (735, 120), 52)
t("Apprendre\nles commandes", (180, 1158), 34, (20, 60, 140), stroke=3)
t("Défi Réflexes\n20 secondes", (180, 1408), 34, (60, 30, 130), stroke=3)
t("Mes résultats", (180, 1665), 34, (150, 80, 10), stroke=3)
t("JOUER", (863, 1295), 92, B.NAVY, stroke=6)
t("Évite les obstacles,\ncollecte les pièces et\ndépasse ton record !", (608, 1690), 34, anchor="lm", align="left", stroke=3)
d.rectangle((0, H - 44, W, H), fill=(0, 0, 0, 150))
d.text((W / 2, H - 22), "Aperçu approximatif (réplique Blender du décor + sprites) — pas une capture Unity", font=f(24), fill=(255, 255, 255), anchor="mm")
img.convert("RGB").save(sys.argv[2], quality=90)
