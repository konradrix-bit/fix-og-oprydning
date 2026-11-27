#!/usr/bin/env python3
"""SIRANDO — finder ledige navne på guns.lol og Discord og venter tiden ud."""

from __future__ import annotations

import itertools
import os
import random
import string
import sys
import time
import shutil
from pathlib import Path
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parent
FOUND_FILE = ROOT / "fundet.txt"
GUNS_URL = "https://guns.lol/{name}"
CLAIM_URL = "https://guns.lol/register?claim={name}&ref=claim_user_page"
DISCORD_URL = "https://discord.com/api/v9/unique-username/username-attempt-unauthed"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)
GUNS_DELAY = 0.35
DISCORD_DELAY = 1.2
PLACES = {"guns": "guns.lol", "discord": "Discord"}
WEBHOOK_HOSTS = {
    "discord.com",
    "discordapp.com",
    "canary.discord.com",
    "ptb.discord.com",
}

_ART = """\
███████╗██╗██████╗  █████╗ ███╗   ██╗██████╗  ██████╗
██╔════╝██║██╔══██╗██╔══██╗████╗  ██║██╔══██╗██╔═══██╗
███████╗██║██████╔╝███████║██╔██╗ ██║██║  ██║██║   ██║
╚════██║██║██╔══██╗██╔══██║██║╚██╗██║██║  ██║██║   ██║
███████║██║██║  ██║██║  ██║██║ ╚████║██████╔╝╚██████╔╝
╚══════╝╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═══╝╚═════╝  ╚═════╝"""
_ART_WIDTH = max(len(line) for line in _ART.splitlines())
BANNER = "\n".join(line.ljust(_ART_WIDTH) for line in _ART.splitlines())

BOLD = "\033[1m"
DIM = "\033[2m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
BG = "\033[48;2;4;10;22m"
RESET = "\033[0m" + BG


def rgb(red: int, green: int, blue: int) -> str:
    return f"\033[38;2;{red};{green};{blue}m"


BLUE = rgb(37, 99, 235)
BLUE_DEEP = rgb(14, 42, 96)
BLUE_SOFT = rgb(147, 197, 253)
BLUE_HOT = rgb(186, 220, 255)
INK = rgb(226, 236, 255)
MUTED = rgb(120, 148, 184)
MINT = rgb(45, 212, 191)
ROSE = rgb(251, 146, 168)

LANG = "da"
COPY = {
    "da": {
        "subtitle": "guns.lol   ·   discord",
        "tagline": "finder ledige navne på guns.lol og discord",
        "webhook_label": "Webhook",
        "webhook_hint": "Indsæt din Discord-webhook",
        "webhook_bad": "Det skal være en https-webhook fra discord.com.",
        "count_label": "Antal",
        "count_hint": "Hvor mange ledige navne vil du have?",
        "count_bad": "Skriv et helt tal over 0.",
        "letters_label": "Bogstaver",
        "letters_hint": "Vælg 3 eller 4",
        "letters_bad": "Skriv 3 eller 4.",
        "place_label": "Sted",
        "place_hint": "1 guns.lol    2 discord    3 begge",
        "place_bad": "Skriv 1, 2 eller 3.",
        "mixing": "blander {count} {place}-navne på {length} bogstaver...",
        "searching": "leder efter {target} ledige {place}-navne",
        "none_left": "Der er ikke flere nye {place}-navne tilbage i den længde.",
        "free": "ledig",
        "sent": "sendt til webhook",
        "webhook_status": "webhook svarede {status} {detail}",
        "webhook_silent": "webhook svarede ikke",
        "checked": "tjekket",
        "free_of": "ledige",
        "wait_title": "SIRANDO venter",
        "wait_note": "fortsætter når tiden er gået",
        "stopped": "stoppet.",
        "done": "færdig.",
        "saved": "{count} navne er gemt i fundet.txt",
        "saved_one": "{count} navn er gemt i fundet.txt",
        "partial": "færdig med {count} af {target}.",
        "partial_note": "de fundne navne ligger i fundet.txt",
        "none": "ingen ledige navne fundet.",
        "field_letters": "Bogstaver",
        "field_place": "Sted",
        "title": "Ledigt {place} navn",
        "load": [
            "tænder sirando",
            "åbner den blå session",
            "forbinder til guns.lol og discord",
            "klargør webhook",
            "bygger bogstavrum",
            "sidste detaljer",
        ],
    },
    "en": {
        "subtitle": "guns.lol   ·   discord",
        "tagline": "finds free names on guns.lol and discord",
        "webhook_label": "Webhook",
        "webhook_hint": "Paste your Discord webhook",
        "webhook_bad": "It has to be an https webhook from discord.com.",
        "count_label": "Amount",
        "count_hint": "How many free names do you want?",
        "count_bad": "Enter a whole number above 0.",
        "letters_label": "Letters",
        "letters_hint": "Choose 3 or 4",
        "letters_bad": "Enter 3 or 4.",
        "place_label": "Where",
        "place_hint": "1 guns.lol    2 discord    3 both",
        "place_bad": "Enter 1, 2 or 3.",
        "mixing": "shuffling {count} {place} names of {length} letters...",
        "searching": "looking for {target} free {place} names",
        "none_left": "No new {place} names left at that length.",
        "free": "free",
        "sent": "sent to webhook",
        "webhook_status": "webhook replied {status} {detail}",
        "webhook_silent": "webhook did not reply",
        "checked": "checked",
        "free_of": "free",
        "wait_title": "SIRANDO is waiting",
        "wait_note": "continues when the time is up",
        "stopped": "stopped.",
        "done": "done.",
        "saved": "{count} names saved in fundet.txt",
        "saved_one": "{count} name saved in fundet.txt",
        "partial": "finished with {count} of {target}.",
        "partial_note": "found names are in fundet.txt",
        "none": "no free names found.",
        "field_letters": "Letters",
        "field_place": "Where",
        "title": "Free {place} name",
        "load": [
            "starting sirando",
            "opening the blue session",
            "connecting to guns.lol and discord",
            "preparing webhook",
            "building the letter space",
            "last details",
        ],
    },
}


def t(key: str, **kwargs: object) -> str:
    return str(COPY[LANG][key]).format(**kwargs)


def format_count(value: int) -> str:
    text = f"{value:,}"
    return text.replace(",", ".") if LANG == "da" else text


def setup_console() -> None:
    if os.name == "nt":
        try:
            import ctypes

            handle = ctypes.windll.kernel32.GetStdHandle(-11)
            mode = ctypes.c_uint()
            if ctypes.windll.kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                ctypes.windll.kernel32.SetConsoleMode(handle, mode.value | 0x0004)
        except Exception:
            pass
    for stream in (sys.stdout, sys.stdin):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8")
        except Exception:
            pass
    sys.stdout.write("\033]0;SIRANDO\007")
    sys.stdout.flush()


def terminal_width() -> int:
    return max(40, shutil.get_terminal_size((100, 30)).columns)


def write(text: str = "") -> None:
    sys.stdout.write(text + "\n")
    sys.stdout.flush()


def write_centered(plain: str, color: str) -> None:
    pad = max(0, (terminal_width() - len(plain)) // 2)
    sys.stdout.write(f"{' ' * pad}{color}{plain}{RESET}\n")


def clear_screen() -> None:
    sys.stdout.write(BG + "\033[2J\033[H")
    sys.stdout.flush()


def ease(progress: float) -> float:
    progress = min(1.0, max(0.0, progress))
    return progress * progress * (3 - 2 * progress)


def banner_cells() -> tuple[list[tuple[int, int, str]], int, int]:
    source = BANNER.splitlines()
    width = max(len(item) for item in source)
    cells = []
    for row, line in enumerate(source):
        for col, char in enumerate(line.ljust(width)):
            if char != " ":
                cells.append((col, row, char))
    return cells, width, len(source)


def paint_watermark() -> int:
    raw_lines = BANNER.splitlines()
    art_width = max(len(line) for line in raw_lines)
    sys.stdout.write("\n")
    for line in raw_lines:
        write_centered(line.ljust(art_width), BOLD + BLUE)
    write_centered("━" * art_width, BLUE_DEEP)
    write_centered(t("subtitle"), BLUE_SOFT + DIM)
    sys.stdout.flush()
    return len(raw_lines) + 3


def blank(rows: int, cols: int) -> list[list[tuple[str, str]]]:
    return [[(" ", "")] * cols for _ in range(rows)]


def put(grid: list[list[tuple[str, str]]], row: int, col: int, char: str, color: str) -> None:
    if row < 0 or col < 0 or row >= len(grid) or col >= len(grid[0]) or char == " ":
        return
    grid[row][col] = (char, color)


def paint_grid(grid: list[list[tuple[str, str]]]) -> None:
    sys.stdout.write("\033[H")
    for row in grid:
        parts = []
        for char, color in row:
            parts.append(f"{color}{char}" if color else char)
        sys.stdout.write("".join(parts) + RESET + "\033[K\n")
    sys.stdout.flush()


def opening() -> None:
    """A blue beam sweeps the word into place, then a light runs through the loader."""
    cells, art_width, art_height = banner_cells()
    pad = max(0, (terminal_width() - art_width) // 2)
    screen_cols = max(terminal_width(), art_width + pad + 2)
    rest_row = 2
    box_slot = rest_row + art_height + 3
    screen_rows = box_slot + 8
    sweep_frames = 34
    hold_frames = 8
    bar_frames = 28
    messages = COPY[LANG]["load"]
    inner = 42
    sys.stdout.write(HIDE_CURSOR)
    clear_screen()
    try:
        total = sweep_frames + hold_frames + bar_frames
        for frame in range(total + 1):
            grid = blank(screen_rows, screen_cols)
            beam = int((min(frame, sweep_frames) / sweep_frames) * (art_width + 8)) - 4
            for col, row, char in cells:
                distance = col - beam
                if distance > 1:
                    continue
                if distance == 1:
                    color = DIM + BLUE_DEEP
                elif distance >= -2:
                    color = BOLD + BLUE_HOT
                elif distance >= -6:
                    color = BOLD + BLUE
                else:
                    color = BLUE_SOFT
                put(grid, rest_row + row, pad + col, char, color)
                if -1 <= distance <= 1:
                    put(grid, rest_row - 1, pad + col, "▔", BLUE_HOT)
                    put(grid, rest_row + art_height, pad + col, "▁", BLUE_DEEP)
            if frame >= sweep_frames:
                rule = "━" * art_width
                glow = min(1.0, (frame - sweep_frames) / hold_frames)
                rule_color = BOLD + BLUE_HOT if glow < 1 else BLUE_DEEP
                for index, char in enumerate(rule):
                    if index / art_width <= max(glow, 0.15):
                        put(grid, rest_row + art_height + 1, pad + index, char, rule_color)
                subtitle = t("subtitle")
                sub_pad = pad + max(0, (art_width - len(subtitle)) // 2)
                if frame >= sweep_frames + hold_frames // 2:
                    for index, char in enumerate(subtitle):
                        put(grid, rest_row + art_height + 2, sub_pad + index, char, DIM + BLUE_SOFT)
            if frame >= sweep_frames + hold_frames:
                bar_progress = (frame - sweep_frames - hold_frames) / bar_frames
                percent = int(ease(bar_progress) * 100)
                message = messages[min(len(messages) - 1, int(bar_progress * len(messages)))]
                filled = round(32 * percent / 100)
                shine = filled - 1 - (frame % 4) if filled else -1
                bar = []
                for index in range(32):
                    if index == shine:
                        bar.append("▓")
                    elif index < filled:
                        bar.append("█")
                    else:
                        bar.append("░")
                label = "SIRANDO"
                percent_text = f"{''.join(bar)}  {percent:3d}%"

                def fit(value: str) -> str:
                    value = value[:inner]
                    return value + " " * (inner - len(value))

                box = [
                    ("┌" + "─" * (inner + 2) + "┐", BLUE),
                    ("│ " + fit(label) + " │", BOLD + BLUE_HOT),
                    ("│ " + fit(percent_text) + " │", BLUE),
                    ("│ " + fit(message) + " │", BLUE_SOFT),
                    ("└" + "─" * (inner + 2) + "┘", BLUE),
                ]
                box_width = len(box[0][0])
                box_pad = max(0, (screen_cols - box_width) // 2)
                rise = int(round((1 - ease(bar_progress)) * 3))
                for line_index, (text, color) in enumerate(box):
                    y = box_slot + line_index + rise
                    for index, char in enumerate(text):
                        put(grid, y, box_pad + index, char, color)
            paint_grid(grid)
            if frame == total:
                break
            time.sleep(0.035)
        time.sleep(0.35)
    finally:
        sys.stdout.write(SHOW_CURSOR)
        sys.stdout.flush()


def ask(label: str, hint: str) -> str:
    write()
    write(f"  {BLUE}┌─ {label}{RESET}")
    write(f"  {MUTED}│  {hint}{RESET}")
    sys.stdout.write(f"  {BLUE_HOT}└›{RESET} ")
    sys.stdout.flush()
    return input().strip()


def valid_webhook(url: str) -> bool:
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower()
    return (
        parsed.scheme == "https"
        and host in WEBHOOK_HOSTS
        and "/api/webhooks/" in parsed.path
    )


def prompt_language() -> None:
    global LANG
    clear_screen()
    write()
    write_centered("SIRANDO", BOLD + BLUE)
    write()
    write(f"  {BLUE}Sprog / Language{RESET}")
    write(f"  {MUTED}1 Dansk    2 English{RESET}")
    while True:
        sys.stdout.write(f"  {BLUE_HOT}›{RESET} ")
        sys.stdout.flush()
        value = input().strip().lower()
        if value in {"1", "da", "dansk", "danish"}:
            LANG = "da"
            return
        if value in {"2", "en", "engelsk", "english"}:
            LANG = "en"
            return
        write(f"  {ROSE}1 eller 2  /  1 or 2{RESET}")


def prompt_webhook() -> str:
    while True:
        value = ask(t("webhook_label"), t("webhook_hint"))
        if valid_webhook(value):
            return value.strip()
        write(f"  {ROSE}{t('webhook_bad')}{RESET}")


def prompt_count() -> int:
    while True:
        value = ask(t("count_label"), t("count_hint"))
        if value.isdigit() and int(value) > 0:
            return int(value)
        write(f"  {ROSE}{t('count_bad')}{RESET}")


def prompt_length() -> int:
    while True:
        value = ask(t("letters_label"), t("letters_hint"))
        if value in {"3", "4"}:
            return int(value)
        write(f"  {ROSE}{t('letters_bad')}{RESET}")


def prompt_places() -> list[str]:
    while True:
        value = ask(t("place_label"), t("place_hint")).lower()
        if value in {"1", "guns", "guns.lol"}:
            return ["guns"]
        if value in {"2", "discord", "dc"}:
            return ["discord"]
        if value in {"3", "begge", "alle", "both", "boths"}:
            return ["guns", "discord"]
        write(f"  {ROSE}{t('place_bad')}{RESET}")


def load_known(platform: str) -> set[str]:
    if not FOUND_FILE.exists():
        return set()
    names = set()
    for line in FOUND_FILE.read_text(encoding="utf-8").splitlines():
        raw = line.strip().lower()
        if not raw:
            continue
        if ":" in raw:
            place, _, user = raw.partition(":")
            if place == platform and user:
                names.add(user)
        elif platform == "guns":
            names.add(raw)
    return names


def remember(platform: str, name: str) -> None:
    with FOUND_FILE.open("a", encoding="utf-8") as handle:
        handle.write(f"{platform}:{name}\n")


def build_names(length: int, skip: set[str]) -> list[str]:
    alphabet = string.ascii_lowercase
    names = []
    for chars in itertools.product(alphabet, repeat=length):
        name = "".join(chars)
        if name not in skip:
            names.append(name)
    random.shuffle(names)
    return names


class Checker:
    def __init__(self) -> None:
        self.session = self._new_session()

    def _new_session(self) -> requests.Session:
        session = requests.Session()
        session.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
            }
        )
        return session

    def check(self, name: str) -> str:
        """Return 'free', 'taken', or 'error'."""
        url = GUNS_URL.format(name=name)
        resets = 0
        for attempt in range(6):
            try:
                response = self.session.get(url, allow_redirects=False, timeout=20)
            except requests.RequestException:
                time.sleep(1.2 + attempt)
                continue

            status = response.status_code
            if status in {301, 302, 307, 308}:
                if attempt >= 2 and resets == 0:
                    self.session = self._new_session()
                    resets += 1
                continue
            if status == 429:
                time.sleep(2.5 + attempt)
                continue
            if status == 404:
                return "free"
            if status != 200:
                time.sleep(0.8 + attempt)
                continue

            text = response.text
            if "Username not found" in text and "Claim this username" in text:
                return "free"
            return "taken"
        return "error"


def clock(seconds: float) -> str:
    whole = max(0, int(seconds) + (1 if seconds > int(seconds) else 0))
    mins, secs = divmod(whole, 60)
    hours, mins = divmod(mins, 60)
    if hours:
        return f"{hours:02d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


def wait_block(left: float, total: float) -> list[str]:
    inner = 36
    done = 0 if total <= 0 else min(1.0, 1 - (left / total))
    width = 24
    filled = round(width * done)
    shine = max(0, filled - 1)
    bar = []
    for index in range(width):
        if index == shine and filled:
            bar.append("▓")
        elif index < filled:
            bar.append("█")
        else:
            bar.append("░")
    timer = clock(left)

    def row(text: str, color: str) -> str:
        text = text[:inner]
        text = text + " " * (inner - len(text))
        return f"  {color}│ {text} │{RESET}"

    line = "─" * (inner + 2)
    return [
        f"  {BLUE}┌{line}┐{RESET}",
        row(t("wait_title"), BOLD + BLUE_HOT),
        row(timer.center(inner), BOLD + BLUE),
        row("".join(bar).center(inner), BLUE_SOFT),
        row(t("wait_note"), MUTED),
        f"  {BLUE}└{line}┘{RESET}",
    ]


def wait_out(seconds: float) -> None:
    """Count the limit down, then keep going. The hunt does not stop."""
    seconds = max(0.0, seconds)
    if seconds < 1.2:
        time.sleep(seconds)
        return
    sys.stdout.write("\r" + " " * 90 + "\r")
    end = time.perf_counter() + seconds
    lines = 6
    first = True
    while True:
        left = end - time.perf_counter()
        if left <= 0:
            break
        if not first:
            sys.stdout.write(f"\033[{lines}A")
        first = False
        for line in wait_block(left, seconds):
            sys.stdout.write(line + "\033[K\n")
        sys.stdout.flush()
        time.sleep(min(0.2, left))
    sys.stdout.write(f"\033[{lines}A")
    for _ in range(lines):
        sys.stdout.write("\033[K\n")
    sys.stdout.write(f"\033[{lines}A")
    sys.stdout.flush()


class DiscordChecker:
    """Checks Discord's public signup name. It does not claim the name."""

    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Origin": "https://discord.com",
                "Referer": "https://discord.com/register",
            }
        )

    def check(self, name: str) -> str:
        """Return 'free', 'taken', or 'error'. A rate limit is waited out."""
        for attempt in range(3):
            try:
                response = self.session.post(DISCORD_URL, json={"username": name}, timeout=20)
            except requests.RequestException:
                time.sleep(1.2 + attempt)
                continue

            if response.status_code == 429:
                wait_out(retry_after(response))
                continue
            if response.status_code == 400:
                return "taken"
            if response.status_code != 200:
                time.sleep(1.0 + attempt)
                continue
            try:
                taken = response.json().get("taken")
            except ValueError:
                return "error"
            if taken is True:
                return "taken"
            if taken is False:
                return "free"
            return "error"
        return "error"


def retry_after(response: requests.Response) -> float:
    try:
        payload = response.json()
        if "retry_after" in payload:
            return float(payload["retry_after"])
    except (ValueError, TypeError):
        pass
    header = response.headers.get("Retry-After")
    if header:
        try:
            return float(header)
        except ValueError:
            pass
    return 5.0


def claim_url(name: str) -> str:
    return CLAIM_URL.format(name=name)


def send_webhook(webhook: str, platform: str, name: str) -> tuple[bool, str]:
    place = PLACES[platform]
    fields = [
        {"name": "Username", "value": f"`{name}`", "inline": True},
        {"name": t("field_letters"), "value": str(len(name)), "inline": True},
        {"name": t("field_place"), "value": place, "inline": True},
    ]
    embed: dict[str, object] = {
        "title": t("title", place=place),
        "description": f"```\n{name}\n```",
        "color": 0x2563EB,
        "fields": fields,
        "footer": {"text": "SIRANDO"},
    }
    if platform == "guns":
        embed["url"] = claim_url(name)
        fields.append({"name": "Claim", "value": claim_url(name)})
    payload = {"username": "SIRANDO", "embeds": [embed]}
    for attempt in range(3):
        try:
            response = requests.post(webhook, json=payload, timeout=15)
        except requests.RequestException as exc:
            if attempt == 2:
                return False, str(exc)
            time.sleep(1)
            continue
        if response.status_code in {200, 204}:
            return True, t("sent")
        if response.status_code == 429:
            try:
                wait = float(response.json().get("retry_after", 1))
            except Exception:
                wait = 1
            time.sleep(min(wait, 5))
            continue
        detail = response.text.strip().replace("\n", " ")[:140]
        return False, t("webhook_status", status=response.status_code, detail=detail).strip()
    return False, t("webhook_silent")


def status_line(platform: str, current: str, checked: int, found: int, target: int) -> None:
    width = 10
    filled = 0 if target <= 0 else round(width * min(1, found / target))
    bar = "█" * filled + "░" * (width - filled)
    line = (
        f"  {BLUE}{PLACES[platform]:<10}{RESET} {INK}{current:<8}{RESET}"
        f"  {MUTED}{t('checked')} {checked:<5}{RESET}"
        f"  {BLUE_HOT}{bar}{RESET}"
        f"  {BLUE}{t('free_of')} {found}/{target}{RESET}"
    )
    sys.stdout.write("\r" + line + " " * 6)
    sys.stdout.flush()


def clear_status() -> None:
    sys.stdout.write("\r" + " " * 96 + "\r")
    sys.stdout.flush()


def hunt(webhook: str, target: int, length: int, platform: str) -> list[tuple[str, str]]:
    known = load_known(platform)
    place = PLACES[platform]
    delay = DISCORD_DELAY if platform == "discord" else GUNS_DELAY
    write()
    write(f"  {MUTED}{t('mixing', count=format_count(26 ** length), place=place, length=length)}{RESET}")
    names = build_names(length, known)
    checker: Checker | DiscordChecker = DiscordChecker() if platform == "discord" else Checker()
    found: list[tuple[str, str]] = []
    checked = 0

    write()
    write(f"  {BLUE_SOFT}{t('searching', target=target, place=place)}{RESET}")
    write()

    if not names:
        write(f"  {ROSE}{t('none_left', place=place)}{RESET}")
        return found

    try:
        for name in names:
            if len(found) >= target:
                break
            checked += 1
            status_line(platform, name, checked, len(found), target)
            result = checker.check(name)
            if result != "free":
                time.sleep(delay)
                continue

            clear_status()
            remember(platform, name)
            found.append((platform, name))
            ok, note = send_webhook(webhook, platform, name)
            color = MINT if ok else ROSE
            write(f"  {MINT}{t('free')}{RESET}  {BOLD}{BLUE_HOT}{name}{RESET}  {MUTED}{place}{RESET}")
            if platform == "guns":
                write(f"         {MUTED}{claim_url(name)}{RESET}")
            write(f"         {color}{note}{RESET}")
            write()
            time.sleep(delay)
    except KeyboardInterrupt:
        clear_status()
        write()
        write(f"  {ROSE}{t('stopped')}{RESET}")
        raise

    clear_status()
    return found


def show_menu() -> None:
    clear_screen()
    paint_watermark()
    write()
    write_centered(t("tagline"), MUTED)


def finish(found: list[tuple[str, str]], target: int) -> None:
    write()
    write(f"  {BLUE}{'━' * 42}{RESET}")
    if found and len(found) >= target:
        saved_key = "saved_one" if len(found) == 1 else "saved"
        write(f"  {MINT}{t('done')}{RESET} {INK}{t(saved_key, count=len(found))}{RESET}")
    elif found:
        write(f"  {BLUE_SOFT}{t('partial', count=len(found), target=target)}{RESET}")
        write(f"  {MUTED}{t('partial_note')}{RESET}")
    else:
        write(f"  {ROSE}{t('none')}{RESET}")
    for platform, name in found:
        write(f"    {BLUE_HOT}{name}{RESET}  {MUTED}{PLACES[platform]}{RESET}")
    write()


def main() -> None:
    setup_console()
    prompt_language()
    opening()
    show_menu()
    webhook = prompt_webhook()
    target = prompt_count()
    length = prompt_length()
    places = prompt_places()
    found: list[tuple[str, str]] = []
    try:
        for platform in places:
            found.extend(hunt(webhook, target, length, platform))
    except KeyboardInterrupt:
        pass
    finish(found, target * len(places))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.stdout.write(SHOW_CURSOR + "\n")
        write(f"{ROSE}{t('stopped')}{RESET}")
    finally:
        sys.stdout.write(SHOW_CURSOR)
        sys.stdout.flush()
