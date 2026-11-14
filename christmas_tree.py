#!/usr/bin/env python3
"""
실행: python3 christmas_tree.py
조작: Space 일시정지, R 다시 만들기, S PNG 저장, Esc 종료
완성 화면: python3 christmas_tree.py --no-intro
이미지 저장: python3 christmas_tree.py --screenshot preview.png --time 17
영상 저장: python3 christmas_tree.py --video christmas_tree.mp4 --duration 20
"""

from __future__ import annotations

import argparse
from datetime import datetime
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
try:
    import numpy as np
    import pygame
except ImportError as exc:
    raise SystemExit(
        "필요한 패키지를 설치해 주세요:\n"
        "  python3 -m pip install -r requirements.txt\n"
        "가상환경 사용법은 README.md에 있습니다."
    ) from exc


COLS, ROWS = 88, 74
CW, CH = 9, 14
WIDTH, HEIGHT = COLS * CW, ROWS * CH
TAU = math.tau
BOTTOM, TOP = 0.25, 2.85
GREEN = (47, 181, 88)
GOLD = (255, 208, 88)
RED = (235, 61, 65)
BLUE = (75, 112, 245)
WHITE = (218, 237, 255)
BG = (3, 7, 15)
NEEDLE, GARLAND, BALL, LIGHT, GIFT, STAR, TRUNK = range(7)
GLYPHS = (".,-vxX%&W#", "~-:=*#@", ".oO0@#", "+*#", ":x%X#@", "*#@", ":|x#")


def smooth(value):
    value = np.clip(value, 0.0, 1.0)
    return value * value * (3.0 - 2.0 * value)


def envelope(y):
    u = np.clip((np.asarray(y) - BOTTOM) / (TOP - BOTTOM), 0, 1)
    return 0.99 * (1 - u) ** 0.88 + 0.012


def sphere(count):
    i = np.arange(count)
    y = 1 - 2 * (i + 0.5) / count
    r = np.sqrt(1 - y * y)
    a = i * 2.3999632297
    return np.column_stack((np.cos(a) * r, y, np.sin(a) * r))


class Scene:
    """고정된 난수로 만든 점 구름과 각 점의 등장 시각."""

    def __init__(self, seed=2026):
        self.rng = rng = np.random.default_rng(seed)
        self.parts = []

        # 줄기와 내부 잎이 가지 사이의 빈틈을 채운다.
        n = 2200
        a = rng.uniform(0, TAU, n)
        y = rng.uniform(0, 0.60, n)
        self.add(np.column_stack((0.075 * np.cos(a), y, 0.075 * np.sin(a))),
                 np.column_stack((np.cos(a), y * 0, np.sin(a))),
                 (116, 74, 41), TRUNK, 0.2)
        n = 20000
        y = rng.uniform(BOTTOM, TOP, n)
        a = rng.uniform(0, TAU, n)
        r = envelope(y) * rng.uniform(0.66, 0.89, n)
        self.add(np.column_stack((r * np.cos(a), y, r * np.sin(a))),
                 np.column_stack((np.cos(a), np.full(n, 0.35), np.sin(a))),
                 GREEN, NEEDLE, self.grow_time(y))

        # 24단의 가지: 끝으로 갈수록 퍼지고 아래로 처지는 솔잎.
        tips = []
        for i, y in enumerate(np.linspace(BOTTOM + 0.04, TOP - 0.025, 24)):
            u = (y - BOTTOM) / (TOP - BOTTOM)
            branches = int(7 + 12 * (1 - u))
            for b in range(branches):
                a = TAU * (b + rng.uniform(-0.15, 0.15)) / branches + i * 0.77
                length = float(envelope(y)) * rng.uniform(0.91, 1.08)
                n = int(80 + 210 * length)
                s = rng.random(n) ** 0.63
                distance = s * length
                spread = (0.010 + 0.064 * s) * rng.normal(size=n)
                p = np.column_stack((
                    np.cos(a) * distance - np.sin(a) * spread,
                    y + 0.045 * distance - 0.16 * distance**2 + rng.normal(0, 0.016, n),
                    np.sin(a) * distance + np.cos(a) * spread,
                ))
                normals = np.column_stack((
                    np.cos(a) + rng.normal(0, 0.3, n),
                    rng.uniform(0.25, 0.95, n),
                    np.sin(a) + rng.normal(0, 0.3, n),
                ))
                color = np.array(GREEN) * rng.uniform(0.65, 1.20, (n, 1))
                self.add(p, normals, color, NEEDLE, self.grow_time(p[:, 1]))
                tips.append((np.cos(a) * length, y - 0.11 * length**2, np.sin(a) * length))

        # 끝이 살짝 늘어진 금색 나선 장식.
        n = 10500
        u = np.linspace(0.02, 0.96, n)
        a = u * TAU * 6.0 + 0.8
        y = TOP - 0.13 - u * (TOP - BOTTOM - 0.08)
        y -= 0.065 * np.sin(a * 3) ** 2
        r = envelope(y) * 1.025
        p = np.column_stack((r * np.cos(a), y, r * np.sin(a)))
        p += rng.normal(0, 0.009, p.shape)
        normals = np.column_stack((np.cos(a), np.full(n, 0.5), np.sin(a)))
        self.add(p, normals, GOLD, GARLAND, 5.0 + u * 2.4)

        # 빨강/금색 구형 장식.
        ball = sphere(180)
        for k in range(40):
            u = (k + 0.5) / 40
            y = BOTTOM + 0.15 + u * (TOP - BOTTOM - 0.38)
            a = k * 2.39996
            center = np.array((np.cos(a) * envelope(y), y, np.sin(a) * envelope(y)))
            radius = 0.035 + 0.035 * (1 - u)
            self.add(center + ball * radius, ball,
                     RED if k % 2 == 0 else GOLD, BALL, 6.8 + 1.3 * u)

        tips = np.asarray(tips)
        pick = rng.choice(len(tips), 170, replace=False)
        bulb = sphere(18)
        for tip in tips[pick]:
            self.add(tip + bulb * 0.022, bulb,
                     (255, 223, 157) if rng.random() < 0.85 else WHITE,
                     LIGHT, rng.uniform(7.8, 10.0))

        # 트리 둘레에 놓인 리본 달린 선물 여섯 개.
        for k in range(6):
            a = k * TAU / 6 + 0.3
            center = np.array((1.12 * np.cos(a), 0.0, 1.12 * np.sin(a)))
            self.gift(center, (0.28 + (k % 2) * 0.06, 0.28 + (k % 3) * 0.045, 0.28),
                      a * 0.45, (RED, BLUE, GREEN, RED, GOLD, RED)[k],
                      GOLD if k != 4 else RED, 9.4 + k * 0.25)

        self.points, self.normals, self.colors, self.kinds, self.starts = (
            np.concatenate([part[i] for part in self.parts]) for i in range(5)
        )
        self.normals /= np.maximum(np.linalg.norm(self.normals, axis=1, keepdims=True), 1e-8)
        self.phase = rng.uniform(0, TAU, len(self.points))
        self.ids = np.arange(len(self.points))
        self.parts.clear()
        self.snow = np.column_stack((rng.uniform(0, COLS, 360),
                                     rng.uniform(0, ROWS, 360),
                                     rng.uniform(0.3, 1, 360), rng.uniform(0, TAU, 360)))
        self.sparkles = np.column_stack((rng.integers(1, COLS - 1, 240),
                                         rng.integers(1, ROWS - 7, 240),
                                         rng.uniform(0.65, 1.65, 240),
                                         rng.uniform(0, TAU, 240)))
        self.sparkle_colors = np.asarray((WHITE, (255, 231, 183), (180, 211, 255)))[
            rng.integers(0, 3, len(self.sparkles))]

        # 문자 칸의 가로/세로 비율을 보정한 오각별. 항상 정면을 향한다.
        yy, xx = np.mgrid[-6:7, -10:11]
        px, py = xx * CW, yy * CH
        inside = np.zeros(xx.shape, dtype=bool)
        vertices = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            radius = 73 if i % 2 == 0 else 29
            vertices.append((math.cos(a) * radius, math.sin(a) * radius))
        for (ax, ay), (bx, by) in zip(vertices, vertices[1:] + vertices[:1]):
            inside ^= ((ay > py) != (by > py)) & (px < (bx - ax) * (py - ay) / (by - ay) + ax)
        self.star_x, self.star_y = xx[inside], yy[inside]

    @staticmethod
    def grow_time(y):
        return 0.3 + 4.5 * np.clip((y - BOTTOM) / (TOP - BOTTOM), 0, 1)

    def add(self, p, n, color, kind, start):
        size = len(p)
        self.parts.append((np.asarray(p), np.asarray(n),
                           np.broadcast_to(color, (size, 3)).copy(),
                           np.full(size, kind), np.broadcast_to(start, (size,)).copy()))

    def gift(self, center, size, angle, body, ribbon, start):
        rng = self.rng
        size = np.asarray(size)
        n = 3500
        face = rng.integers(0, 6, n)
        axes = face // 2
        p = rng.uniform(-0.5, 0.5, (n, 3)) * size
        p[np.arange(n), axes] = np.where(face % 2, 0.5, -0.5) * size[axes]
        normals = np.zeros((n, 3))
        normals[np.arange(n), axes] = np.where(face % 2, 1, -1)
        stripe = np.where(axes == 1, (np.abs(p[:, 0]) < 0.026) | (np.abs(p[:, 2]) < 0.026),
                          np.where(axes == 0, np.abs(p[:, 2]) < 0.026, np.abs(p[:, 0]) < 0.026))
        color = np.where(stripe[:, None], ribbon, body)
        rotation = np.array(((np.cos(angle), 0, -np.sin(angle)), (0, 1, 0),
                             (np.sin(angle), 0, np.cos(angle))))
        self.add(p @ rotation + center + (0, size[1] / 2, 0),
                 normals @ rotation, color, GIFT, start)
        a = np.linspace(0, TAU, 240)
        for sign in (-1, 1):
            bow = np.column_stack((sign * (0.045 + 0.045 * np.cos(a)),
                                   size[1] + 0.018 + 0.035 * np.sin(a), 0.027 * np.sin(a)))
            self.add(bow @ rotation + center, np.tile((0, 1, 0), (len(a), 1)),
                     ribbon, GIFT, start)

    @staticmethod
    def project(points, angle):
        c, s = math.cos(angle), math.sin(angle)
        x = points[:, 0] * c + points[:, 2] * s
        z = -points[:, 0] * s + points[:, 2] * c
        y = points[:, 1]
        pitch = 0.10
        screen_x = np.rint(COLS / 2 + x * 17.0 * CH / CW).astype(int)
        screen_y = np.rint(62 - (y * math.cos(pitch) - z * math.sin(pitch)) * 17).astype(int)
        depth = z * math.cos(pitch) + y * math.sin(pitch)
        return screen_x, screen_y, depth

    def frame(self, t):
        chars = np.full((ROWS, COLS), " ", dtype="<U1")
        colors = np.zeros((ROWS, COLS, 3), dtype=np.uint8)
        # 눈 덮인 바닥도 문자로 그린다.
        for row in range(39, ROWS - 4):
            for col in range(COLS):
                if (col * 7 + row * 11) % 5 < 2:
                    chars[row, col] = "." if (row + col) % 3 else "-"
                    colors[row, col] = (27 + row // 3, 38 + row // 3, 57 + row // 3)
        # 위치마다 다른 주기로 천천히 밝아졌다가 사라지는 배경 별빛.
        for i, (x, y, frequency, phase) in enumerate(self.sparkles):
            row, col = int(y), int(x)
            pulse = (0.5 + 0.5 * math.sin(t * frequency + phase)) ** 6
            brightness = 0.10 + 0.90 * pulse
            tint = self.sparkle_colors[i]
            chars[row, col] = "+" if pulse > 0.65 else ("*" if pulse > 0.28 else ".")
            colors[row, col] = tint * brightness
            if pulse > 0.85 and i % 4 == 0:
                for dx, dy, char in ((-1, 0, "-"), (1, 0, "-"), (0, -1, ":"), (0, 1, ":")):
                    chars[row + dy, col + dx] = char
                    colors[row + dy, col + dx] = tint * (pulse - 0.70) * 1.6
        for x, y, speed, phase in self.snow:
            row = int((y + t * (0.35 + speed * 0.7)) % (ROWS - 4))
            col = int((x + 0.65 * math.sin(t * 0.4 + phase)) % COLS)
            light = (0.20 + 0.80 * (0.5 + 0.5 * math.sin(t * (0.9 + speed) + phase)) ** 3) * speed
            chars[row, col] = "." if speed < 0.53 else ("+" if speed > 0.8 else "*")
            colors[row, col] = np.array(WHITE) * light

        angle = t * math.radians(18)
        active = t >= self.starts
        ids = self.ids[active]
        p, n = self.points[active], self.normals[active]
        kind = self.kinds[active]
        x, y, depth = self.project(p, angle)
        valid = (x >= 0) & (x < COLS) & (y >= 0) & (y < ROWS - 5)
        x, y, depth, ids, n, kind = (v[valid] for v in (x, y, depth, ids, n, kind))
        # 각 문자 칸에는 카메라에서 가장 가까운 점을 남긴다.
        cells = y * COLS + x
        order = np.lexsort((depth, cells))
        if len(order):
            ordered_cells = cells[order]
            chosen = order[np.r_[ordered_cells[1:] != ordered_cells[:-1], True]]
            x, y, ids, n, kind = (v[chosen] for v in (x, y, ids, n, kind))
            c, s = math.cos(angle), math.sin(angle)
            nx = n[:, 0] * c + n[:, 2] * s
            nz = -n[:, 0] * s + n[:, 2] * c
            diffuse = np.clip(-0.42 * nx + 0.70 * n[:, 1] + 0.57 * nz, 0, 1)
            shade = 0.38 + 0.62 * diffuse
            shade *= 0.82 + 0.18 * np.sin(self.phase[ids]) ** 2
            lit = (kind == LIGHT) | (kind == STAR)
            shade[lit] = 0.76 + 0.24 * np.sin(t * 3 + self.phase[ids[lit]]) ** 2
            col = self.colors[ids] * shade[:, None]
            # 자라나는 끝의 흰 띠가 조금 뒤에 초록색으로 변한다.
            new = (kind == NEEDLE) & (t - self.starts[ids] < 0.22)
            col[new] = WHITE
            for k, alphabet in enumerate(GLYPHS):
                mask = kind == k
                level = np.clip((shade[mask] * (len(alphabet) - 2)).astype(int)
                                + (ids[mask] % 3) - 1, 0, len(alphabet) - 1)
                chars[y[mask], x[mask]] = np.array(list(alphabet))[level]
            colors[y, x] = np.clip(col, 0, 255).astype(np.uint8)

        if t > 11.8:
            # 트리가 회전해도 다섯 갈래의 윤곽은 항상 또렷하게 유지한다.
            sx, sy, _ = self.project(np.array(((0, TOP + 0.24, 0),)), 0)
            strength = float(smooth((t - 11.8) / 0.8))
            pulse = 0.62 + 0.38 * (0.5 + 0.5 * math.sin(t * 2.6)) ** 2
            # 별 뒤쪽의 눈을 지워 오목한 부분과 뾰족한 끝을 구분한다.
            left, right = int(sx[0]) - 9, int(sx[0]) + 10
            top, bottom = int(sy[0]) - 6, int(sy[0]) + 5
            chars[top:bottom, left:right] = " "
            for dx, dy in zip(self.star_x, self.star_y):
                xx, yy = int(sx[0]) + int(dx), int(sy[0]) + int(dy)
                center = max(0, 1 - math.hypot(dx * CW, dy * CH) / 60)
                chars[yy, xx] = "@" if center > 0.55 else ("#" if center > 0.15 else "*")
                # 밝은 빛이 표면을 비스듬히 훑고 지나간다.
                shimmer = (0.5 + 0.5 * math.sin(t * 4.3 - dx * 0.55 + dy * 0.8)) ** 14
                white = min(1.0, center * 0.55 + shimmer * 0.85)
                tint = np.array(GOLD) * (1 - white) + np.array((255, 251, 230)) * white
                colors[yy, xx] = np.clip(tint * strength * (pulse + shimmer * 0.32), 0, 255)
            # 다섯 꼭짓점 바깥의 작은 섬광이 차례로 반짝인다.
            for i, (dx, dy) in enumerate(((0, -7), (10, -2), (7, 4), (-7, 4), (-10, -2))):
                xx, yy = int(sx[0]) + dx, int(sy[0]) + dy
                flare = (0.5 + 0.5 * math.sin(t * 3.1 - i * TAU / 5)) ** 12
                if 0 <= xx < COLS and 0 <= yy < ROWS:
                    chars[yy, xx] = "+" if flare > 0.5 else "."
                    colors[yy, xx] = np.array((255, 245, 203)) * strength * (0.08 + 0.92 * flare)
                    if flare > 0.65:
                        for ox, oy, char in ((-1, 0, "-"), (1, 0, "-"), (0, -1, ":"), (0, 1, ":")):
                            rx, ry = xx + ox, yy + oy
                            if 0 <= rx < COLS and 0 <= ry < ROWS:
                                chars[ry, rx] = char
                                colors[ry, rx] = np.array(GOLD) * strength * (flare - 0.55)
        if t > 12.7:
            message = "M E R R Y   C H R I S T M A S   2 0 2 6"
            count = min(len(message), int((t - 12.7) * 12))
            left = (COLS - len(message)) // 2
            chars[64:67] = " "
            for i, char in enumerate(message[:count]):
                chars[65, left + i] = char
                colors[65, left + i] = (GOLD, GREEN, RED)[(i // 2) % 3]
        info = {"rotation": math.degrees(angle) % 360,
                "lights": int(np.count_nonzero((self.kinds == LIGHT) & active) // 18),
                "letters": int(np.count_nonzero(chars != " "))}
        return chars, colors, info


class Renderer:
    def __init__(self):
        self.surface = pygame.Surface((WIDTH, HEIGHT))
        self.glow = pygame.Surface((WIDTH, HEIGHT))
        self.font = pygame.font.SysFont("menlo,consolas,dejavusansmono,couriernew", 13)
        self.small = pygame.font.SysFont("menlo,consolas,dejavusansmono,couriernew", 11)
        self.cache = {}

    def glyph(self, char, color):
        color = tuple(int(c) // 12 * 12 for c in color)
        key = (char, color)
        if key not in self.cache:
            self.cache[key] = self.font.render(char, True, color)
        return self.cache[key]

    def draw(self, scene, t, paused=False):
        chars, colors, info = scene.frame(t)
        self.surface.fill(BG)
        self.glow.fill((0, 0, 0))
        blits, glow_blits = [], []
        yy, xx = np.nonzero(chars != " ")
        for y, x in zip(yy.tolist(), xx.tolist()):
            glyph = self.glyph(chars[y, x], colors[y, x])
            pos = (x * CW + (CW - glyph.get_width()) // 2, y * CH)
            blits.append((glyph, pos))
            if int(colors[y, x].max()) > 125:
                glow_blits.append((glyph, pos))
        self.surface.blits(blits)
        self.glow.blits(glow_blits)
        blur = pygame.transform.smoothscale(self.glow, (WIDTH // 4, HEIGHT // 4))
        blur = pygame.transform.smoothscale(blur, (WIDTH, HEIGHT))
        blur.set_alpha(85)
        self.surface.blit(blur, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        def text(label, x, y, color=(126, 139, 160)):
            self.surface.blit(self.small.render(label, True, color), (x, y))

        pygame.draw.rect(self.surface, BG, (0, 68 * CH, WIDTH, 6 * CH))
        text("ASCII CHRISTMAS TREE", 16, 68 * CH, (180, 190, 208))
        text(f"rotation {info['rotation']:06.2f} deg   lights {info['lights']:3d}   letters {info['letters']:,}",
             16, 70 * CH)
        text(f"t {t:05.2f}s", WIDTH - 90, 16, GOLD)
        pygame.draw.rect(self.surface, (15, 22, 37), (0, 72 * CH, WIDTH, 2 * CH))
        text("Space pause  |  R restart  |  S screenshot  |  Esc quit", 16, 72 * CH + 8)
        text("PAUSED" if paused else "30 fps", WIDTH - 66, 72 * CH + 8, GOLD)
        return self.surface


def save_video(scene, renderer, path, duration, fps, start):
    """일정한 시간 간격으로 렌더링해 무음 H.264 MP4를 만든다."""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise SystemExit("영상 저장에는 FFmpeg가 필요합니다: brew install ffmpeg")
    if path.suffix.lower() != ".mp4":
        raise SystemExit("영상 파일 이름은 .mp4로 끝나야 합니다.")
    if path.exists():
        raise SystemExit(f"이미 존재하는 파일입니다. 다른 이름을 지정해 주세요: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = math.ceil(duration * fps)
    # 인코딩이 성공했을 때만 완성된 파일을 지정한 경로로 옮긴다.
    with tempfile.TemporaryDirectory(prefix=".christmas_video_", dir=path.parent) as folder:
        temporary = Path(folder) / "video.mp4"
        command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin",
                   "-f", "rawvideo", "-pixel_format", "rgb24",
                   "-video_size", f"{WIDTH}x{HEIGHT}", "-framerate", str(fps),
                   "-i", "pipe:0", "-an", "-c:v", "libx264", "-preset", "fast",
                   "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(temporary)]
        with tempfile.TemporaryFile() as errors:
            with subprocess.Popen(command, stdin=subprocess.PIPE, stderr=errors) as encoder:
                try:
                    for i in range(frames):
                        frame = renderer.draw(scene, start + i / fps)
                        encoder.stdin.write(pygame.image.tobytes(frame, "RGB"))
                        if (i + 1) % (fps * 5) == 0:
                            print(f"영상 저장 중: {i + 1}/{frames} 프레임", flush=True)
                    encoder.stdin.close()
                    if encoder.wait() != 0:
                        raise BrokenPipeError("FFmpeg 인코딩 실패")
                except BrokenPipeError:
                    encoder.wait()
                    errors.seek(0)
                    raise SystemExit("영상 저장 실패:\n" + errors.read().decode(errors="replace"))
                except BaseException:
                    encoder.kill()
                    encoder.wait()
                    raise
        temporary.replace(path)
    print(f"영상 저장됨: {path.resolve()} ({frames / fps:g}초, {fps}fps, 무음)")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--no-intro", action="store_true", help="완성된 트리부터 시작")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--screenshot", type=Path, metavar="PNG", help="창 없이 PNG 한 장 저장")
    output.add_argument("--video", type=Path, metavar="MP4", help="창 없이 MP4 영상 저장 (FFmpeg 필요)")
    parser.add_argument("--duration", type=float, default=20.0, help="영상 길이 (초, 기본 20)")
    parser.add_argument("--fps", type=int, default=30, help="영상 프레임 속도 (1~60, 기본 30)")
    parser.add_argument("--time", type=float, default=17.0, help="이미지로 저장할 시각 (기본 17초)")
    parser.add_argument("--seed", type=int, default=2026, help="트리 모양을 결정하는 난수 시드")
    args = parser.parse_args()
    if not math.isfinite(args.time) or args.time < 0:
        parser.error("--time은 0 이상의 유한한 숫자여야 합니다.")
    if not math.isfinite(args.duration) or args.duration <= 0:
        parser.error("--duration은 0보다 큰 유한한 숫자여야 합니다.")
    if not 1 <= args.fps <= 60:
        parser.error("--fps는 1~60 사이의 정수여야 합니다.")
    if args.screenshot or args.video:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
    pygame.display.init()
    pygame.font.init()
    try:
        scene, renderer = Scene(args.seed), Renderer()
        if args.video:
            save_video(scene, renderer, args.video, args.duration, args.fps,
                       17.0 if args.no_intro else 0.0)
            return
        if args.screenshot:
            args.screenshot.parent.mkdir(parents=True, exist_ok=True)
            pygame.image.save(renderer.draw(scene, args.time), str(args.screenshot))
            print(f"저장됨: {args.screenshot.resolve()}")
            return
        window = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
        pygame.display.set_caption("ASCII Christmas Tree")
        clock = pygame.time.Clock()
        t = 17.0 if args.no_intro else 0.0
        paused, running = False, True
        while running:
            dt = min(clock.tick(30) / 1000, 0.1)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        paused = not paused
                    elif event.key == pygame.K_r:
                        t, paused = 0.0, False
                    elif event.key == pygame.K_s:
                        path = Path(__file__).resolve().parent / (
                            "christmas_tree_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".png")
                        pygame.image.save(renderer.draw(scene, t, paused), str(path))
                        print(f"저장됨: {path}")
            if not paused:
                t += dt
            frame = renderer.draw(scene, t, paused)
            # 창 크기를 바꿔도 문자와 트리의 비율을 유지한다.
            ww, wh = window.get_size()
            scale = min(ww / WIDTH, wh / HEIGHT)
            size = (max(1, int(WIDTH * scale)), max(1, int(HEIGHT * scale)))
            window.fill(BG)
            window.blit(pygame.transform.smoothscale(frame, size),
                        ((ww - size[0]) // 2, (wh - size[1]) // 2))
            pygame.display.flip()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
