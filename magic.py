import sys
import random
import tkinter as tk
from tkinter import filedialog

import numpy as np
import pygame
from PIL import Image


MAX_SIZE        = 1080     # longest edge of the display window (px)
TARGET_DURATION = 10.0    # how many seconds the morph animation takes
FPS             = 60
PAUSE_BEFORE    = 2.0     # seconds to show the scrambled source before morphing


def pick_image(title: str) -> str:
    root = tk.Tk()
    root.withdraw()
    root.wm_attributes("-topmost", 1)
    path = filedialog.askopenfilename(
        title=title,
        filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff *.webp")],
    )
    root.destroy()
    return path


def load_and_resize(path: str, size: tuple):
    """Load image and resize to exactly (w, h)."""
    img = Image.open(path).convert("RGB").resize(size, Image.LANCZOS)
    return np.array(img).reshape(-1, 3)


def fit_size(path: str) -> tuple:
    """Return (w, h) with longest edge ≤ MAX_SIZE."""
    img = Image.open(path)
    img.thumbnail((MAX_SIZE, MAX_SIZE), Image.LANCZOS)
    return img.size          # (width, height)


def build_color_mapping(src_flat: np.ndarray, dst_flat: np.ndarray) -> np.ndarray:
    
    def luminance(flat):
        return (0.299 * flat[:, 0] +
                0.587 * flat[:, 1] +
                0.114 * flat[:, 2])

    n = len(src_flat)
    sorted_src_idx = np.argsort(luminance(src_flat))   # src pixels ordered light→dark
    sorted_dst_pos = np.argsort(luminance(dst_flat))   # dst positions ordered light→dark

    # Pair rank-k source pixel with rank-k destination position
    target_arrangement = np.empty(n, dtype=np.int32)
    target_arrangement[sorted_dst_pos] = sorted_src_idx
    return target_arrangement


def build_state(n: int):
  
    indices = np.arange(n, dtype=np.int32)   # indices[pos] = which src pixel is there
    pos_of  = np.arange(n, dtype=np.int32)   # pos_of[pixel] = where that pixel sits
    visit_order = list(range(n))
    random.shuffle(visit_order)
    return indices, pos_of, visit_order, 0, False, False, 0.0


def render(screen, src_flat, indices, w, h):
    pixels = src_flat[indices].reshape(h, w, 3).astype(np.uint8)
    surf = pygame.surfarray.make_surface(pixels.transpose(1, 0, 2))
    screen.blit(surf, (0, 0))
    pygame.display.flip()


def draw_text(screen, text, w, h):
    font = pygame.font.SysFont("monospace", 16, bold=True)
    surf = font.render(text, True, (255, 255, 255), (0, 0, 0))
    screen.blit(surf, (8, h - surf.get_height() - 8))
    pygame.display.flip()


def main():
    #pick images
    print("Select the SOURCE image (pixels to rearrange)…")
    src_path = pick_image("Select SOURCE image")
    if not src_path:
        print("No source image — exiting.")
        sys.exit(0)

    print("Select the DESTINATION image (target appearance)…")
    dst_path = pick_image("Select DESTINATION image")
    if not dst_path:
        print("No destination image — exiting.")
        sys.exit(0)

    #load & match sizes
    w, h = fit_size(src_path)
    n    = w * h

    src_flat = load_and_resize(src_path, (w, h))
    dst_flat = load_and_resize(dst_path, (w, h))   # stretched to same size

    #colour-rank matching: which src pixel belongs at each dst position
    target_arrangement = build_color_mapping(src_flat, dst_flat)

    swaps_per_frame = max(1, int(n / (TARGET_DURATION * FPS)))

    pygame.init()
    screen = pygame.display.set_mode((w, h))
    pygame.display.set_caption("Pixel Morpher")
    clock = pygame.time.Clock()

    def reset():
        return build_state(n)

    indices, pos_of, visit_order, visit_ptr, done, paused, pause_timer = reset()

    while True:
        dt = clock.tick(FPS) / 1000.0

        #events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    pygame.quit(); sys.exit()
                if event.key == pygame.K_r:
                    indices, pos_of, visit_order, visit_ptr, done, paused, pause_timer = reset()
                    pygame.display.set_caption("Pixel Morpher")
                if event.key == pygame.K_SPACE and not done:
                    paused = not paused

       
        if pause_timer < PAUSE_BEFORE:
            pause_timer += dt
            render(screen, src_flat, indices, w, h)
            draw_text(screen, "Source image — morphing soon…", w, h)
            continue

        
        if not done and not paused:
            swapped = 0
            while swapped < swaps_per_frame and visit_ptr < n:
                pos = visit_order[visit_ptr]
                visit_ptr += 1

                desired_pixel = target_arrangement[pos]
                if indices[pos] == desired_pixel:   # already correct
                    continue

                # Swap: put desired_pixel at `pos`
                current_pixel  = indices[pos]          # pixel currently squatting at pos
                other_pos      = pos_of[desired_pixel] # where desired_pixel actually lives

                indices[pos]        = desired_pixel
                indices[other_pos]  = current_pixel
                pos_of[desired_pixel] = pos
                pos_of[current_pixel] = other_pos
                swapped += 1

            if visit_ptr >= n:
                # Force-correct any cycle remnants
                for pos in range(n):
                    dp = target_arrangement[pos]
                    if indices[pos] != dp:
                        cp = indices[pos]
                        op = pos_of[dp]
                        indices[pos], indices[op] = dp, cp
                        pos_of[dp], pos_of[cp]    = pos, op
                done = True
                pygame.display.set_caption(
                    "Pixel Morpher — Done!   R = restart  Q = quit"
                )

        render(screen, src_flat, indices, w, h)

        if not done:
            pct   = int(100 * visit_ptr / n)
            label = f"{'PAUSED' if paused else 'Morphing…'}  {pct}%   SPACE=pause  R=reset"
            draw_text(screen, label, w, h)


if __name__ == "__main__":
    main()


