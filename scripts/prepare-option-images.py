"""
Draws the illustrations of the game options for the platform (app/public/options/*.webp + images.json),
from the images of the game:

    python scripts/prepare-option-images.py

The site shows them in tiles cropped to cover, from 16:9 down to about 2.7:1: the images are 800 x 450 and
everything that matters stays in the middle band (y 85 to 365), the part a 2.7:1 tile keeps.
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / 'app' / 'src' / 'images'
OUT = ROOT / 'app' / 'public' / 'options'
W, H = 800, 450
SS = 2  # supersampling, for clean edges on rotated cards

INK = (12, 12, 20)
INK_LIGHT = (34, 34, 54)
CYAN = (0, 229, 255)
MAGENTA = (220, 0, 200)


def background():
    """The dark studio of the game's theme, lighter in the middle."""
    canvas = Image.new('RGBA', (W * SS, H * SS), INK + (255,))
    glow = Image.new('L', canvas.size, 0)
    ImageDraw.Draw(glow).ellipse((W * SS * 0.1, H * SS * 0.05, W * SS * 0.9, H * SS * 0.95), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(120 * SS))
    canvas.paste(Image.new('RGBA', canvas.size, INK_LIGHT + (255,)), (0, 0), glow)
    return canvas


def card(path, size, radius=0.06):
    """A square card of the game, `size` px wide, with rounded corners."""
    image = Image.open(IMAGES / path).convert('RGBA').resize((size * SS, size * SS), Image.LANCZOS)
    mask = Image.new('L', image.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, image.width - 1, image.height - 1), radius=round(image.width * radius), fill=255)
    image.putalpha(mask)
    return image


def objective(number, size):
    return card(f'objectifs/objectif_{number:02d}.jpg', size)


def objective_back(size):
    return card('objectifs/objectif_dos.jpg', size)


def quadri(number, size):
    """A Quadri card, edged in light grey so its black squares stand out from the dark background."""
    image = card(f'cartes_quadri/cartes_quadri_{number:02d}.jpg', size, radius=0.04)
    ImageDraw.Draw(image).rounded_rectangle((0, 0, image.width - 1, image.height - 1), radius=round(image.width * 0.04),
                                            outline=(200, 200, 215, 255), width=2 * SS)
    return image


def paste(canvas, image, center, angle=0, shadow=True, glow=None):
    """Pastes a supersampled image centred on `center` (output pixels), rotated by `angle` degrees, with a drop shadow."""
    rotated = image.rotate(angle, resample=Image.BICUBIC, expand=True)
    x = round(center[0] * SS - rotated.width / 2)
    y = round(center[1] * SS - rotated.height / 2)
    alpha = rotated.getchannel('A')
    if glow:
        halo = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
        halo.paste(Image.new('RGBA', rotated.size, glow), (x, y), alpha.filter(ImageFilter.MaxFilter(1 + 8 * SS * 2)))
        halo = halo.filter(ImageFilter.GaussianBlur(12 * SS))
        canvas.alpha_composite(halo)
        canvas.alpha_composite(halo)
    if shadow:
        layer = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
        layer.paste(Image.new('RGBA', rotated.size, (0, 0, 0, 200)), (x + 4 * SS, y + 8 * SS), alpha)
        canvas.alpha_composite(layer.filter(ImageFilter.GaussianBlur(8 * SS)))
    canvas.alpha_composite(rotated, (max(x, 0), max(y, 0)), (max(-x, 0), max(-y, 0)))


def fan(canvas, images, center, spread, step, radius_y=0.0, glow_index=None, glow=CYAN + (255,)):
    """Cards fanned around `center`: `spread` degrees between two cards, `step` px between their centres."""
    n = len(images)
    for i, image in enumerate(images):
        k = i - (n - 1) / 2
        paste(canvas, image, (center[0] + k * step, center[1] + radius_y * k * k), -k * spread,
              glow=glow if i == glow_index else None)


def save(canvas, name):
    image = canvas.resize((W, H), Image.LANCZOS).convert('RGB')
    image.save(OUT / f'{name}.webp', lossless=False, quality=90, method=6)
    return {'src': f'/options/{name}.webp', 'width': W, 'height': H}


def competitive():
    """A grid of Quadri cards where a magenta square is completed, the matching objective of the player, and its points."""
    canvas = background()
    cell = 64
    origin = (95, 97)  # top left corner of the grid, 5 x 4 cells
    # Every Quadri card has magenta in its top left corner: turned so the four magenta corners meet in the middle
    placed = [(1, 0, 0, 180), (3, 2, 0, 90), (4, 0, 2, -90), (6, 2, 2, 0), (2, 3, 1, 180)]
    for number, cx, cy, angle in placed:
        paste(canvas, quadri(number, cell * 2), (origin[0] + (cx + 1) * cell, origin[1] + (cy + 1) * cell), angle)
    # The pattern of the objective, outlined
    outline = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
    box = [(origin[0] + cell) * SS, (origin[1] + cell) * SS, (origin[0] + 3 * cell) * SS, (origin[1] + 3 * cell) * SS]
    draw = ImageDraw.Draw(outline)
    draw.rounded_rectangle(box, radius=6 * SS, outline=(255, 255, 255, 255), width=5 * SS)
    halo = outline.filter(ImageFilter.GaussianBlur(6 * SS))
    canvas.alpha_composite(halo)
    canvas.alpha_composite(outline)
    # The objective it completes, and the points it scores
    paste(canvas, objective(4, 200), (600, 215), -6, glow=(255, 255, 255, 200))
    star = Image.open(IMAGES / 'star.png').convert('RGBA')
    star = star.resize((110 * SS, round(110 * SS * star.height / star.width)), Image.LANCZOS)
    paste(canvas, star, (700, 320), 0)
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 52 * SS)
    draw.text((700 * SS, 326 * SS), '4', font=font, fill=(90, 40, 0, 255), anchor='mm')
    return save(canvas, 'mode-competitive')


def cooperative():
    """The 10 common objectives, most of them already turned over."""
    canvas = background()
    size, step = 118, 134
    turned = {0, 2, 3, 6, 7, 9}
    numbers = [14, 22, 5, 31, 9, 26, 12, 33, 19, 37]
    for i, number in enumerate(numbers):
        row, col = divmod(i, 5)
        image = objective_back(size) if i in turned else objective(number, size)
        paste(canvas, image, (400 + (col - 2) * step, 225 + (row - 0.5) * step), ((i * 7) % 5 - 2) * 1.2)
    return save(canvas, 'mode-cooperative')


def crosshair(canvas, center, radius, color):
    """The sight of a gun, with a dark outline so it reads on the white of a card."""
    layer = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    cx, cy, r = center[0] * SS, center[1] * SS, radius * SS

    def sight(fill, width):
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=fill, width=width)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            draw.line((cx + dx * r * 0.62, cy + dy * r * 0.62, cx + dx * r * 1.18, cy + dy * r * 1.18), fill=fill, width=width)

    sight((10, 10, 20, 230), 11 * SS)
    sight(color, 6 * SS)
    shadow = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
    shadow.paste(Image.new('RGBA', canvas.size, (0, 0, 0, 150)), (3 * SS, 5 * SS), layer.getchannel('A'))
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(5 * SS)))
    canvas.alpha_composite(layer)


def ball_trap():
    """An opponent's objective in the sight, between hands held backwards."""
    canvas = background()
    back = objective_back(150)
    fan(canvas, [back] * 3, (150, 235), 10, 36, radius_y=4)
    fan(canvas, [back] * 3, (650, 235), 10, 36, radius_y=4)
    paste(canvas, objective(16, 200), (400, 225), 0, glow=MAGENTA + (255,))
    crosshair(canvas, (400, 225), 128, MAGENTA + (255,))
    return save(canvas, 'mode-ball-trap')


# One objective per value, from 3 to 8 points
BY_VALUE = {3: 40, 4: 8, 5: 15, 6: 9, 8: 1}
DIFFICULTIES = {'easy': [3, 4, 5], 'medium': [3, 4, 5, 6], 'hard': [3, 4, 5, 6, 8]}


def difficulty(name):
    """The objectives in the pool, from 3 points to the highest the difficulty allows, which glows."""
    canvas = background()
    values = DIFFICULTIES[name]
    images = [objective(BY_VALUE[value], 190) for value in values]
    fan(canvas, images, (400, 235), 7, 120, radius_y=5, glow_index=len(images) - 1)
    return save(canvas, f'difficulty-{name}')


def main():
    images = {
        'option.mode.1': competitive(),
        'option.mode.2': cooperative(),
        'option.mode.3': ball_trap(),
    }
    for index, name in enumerate(DIFFICULTIES):
        images[f'option.difficulty.{index + 1}'] = difficulty(name)
    (OUT / 'images.json').write_text(json.dumps(images, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
