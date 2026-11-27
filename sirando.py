#!/usr/bin/env python3
"""SIRANDO — finds free names and sends them to a webhook."""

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
DISCORD_ACCOUNT_URL = "https://discord.com/api/v9/users/@me/pomelo-attempt"
DISCORD_ME_URL = "https://discord.com/api/v9/users/@me"
DISCORD_SUGGEST_URLS = (
    "https://discord.com/api/v9/unique-username/username-suggestions-unauthed",
    "https://discord.com/api/v10/unique-username/username-suggestions-unauthed",
    "https://canary.discord.com/api/v9/unique-username/username-suggestions-unauthed",
    "https://canary.discord.com/api/v10/unique-username/username-suggestions-unauthed",
    "https://ptb.discord.com/api/v9/unique-username/username-suggestions-unauthed",
    "https://ptb.discord.com/api/v10/unique-username/username-suggestions-unauthed",
    "https://discordapp.com/api/v9/unique-username/username-suggestions-unauthed",
    "https://discordapp.com/api/v10/unique-username/username-suggestions-unauthed",
)
ROBLOX_URL = "https://auth.roblox.com/v1/usernames/validate"
FORTNITE_URL = "https://www.epicgames.com/id/api/account/displayName/validate"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)
DELAYS = {
    "guns": 0.15,
    "discord": 0.75,
    "fortnite": 0.15,
    "roblox": 0.15,
    "minecraft": 0.05,
    "github": 0.05,
    "telegram": 0.1,
    "chess": 0.05,
    "twitch": 0.05,
    "kick": 0.05,
}
MIN_LENGTH = {
    "guns": 2,
    "discord": 2,
    "fortnite": 3,
    "roblox": 3,
    "minecraft": 3,
    "github": 1,
    "telegram": 5,
    "chess": 3,
    "twitch": 4,
    "kick": 4,
}
PLACES = {
    "guns": "guns.lol",
    "discord": "Discord",
    "fortnite": "Fortnite",
    "roblox": "Roblox",
    "minecraft": "Minecraft",
    "github": "GitHub",
    "telegram": "Telegram",
    "chess": "Chess.com",
    "twitch": "Twitch",
    "kick": "Kick",
}
PLACE_ORDER = list(PLACES)
WEBHOOK_HOSTS = {
    "discord.com",
    "discordapp.com",
    "canary.discord.com",
    "ptb.discord.com",
}

BANNER = """\
███████╗██╗██████╗  █████╗ ███╗   ██╗██████╗  ██████╗ 
██╔════╝██║██╔══██╗██╔══██╗████╗  ██║██╔══██╗██╔═══██╗
███████╗██║██████╔╝███████║██╔██╗ ██║██║  ██║██║   ██║
╚════██║██║██╔══██╗██╔══██║██║╚██╗██║██║  ██║██║   ██║
███████║██║██║  ██║██║  ██║██║ ╚████║██████╔╝╚██████╔╝
╚══════╝╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═══╝╚═════╝  ╚═════╝ """

BOLD = "\033[1m"
DIM = "\033[2m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
BG = "\033[48;2;6;12;24m"
RESET = "\033[0m" + BG


def rgb(red: int, green: int, blue: int) -> str:
    return f"\033[38;2;{red};{green};{blue}m"


PURPLE = rgb(37, 99, 235)
PURPLE_DEEP = rgb(18, 42, 92)
PURPLE_SOFT = rgb(147, 197, 253)
PURPLE_HOT = rgb(96, 165, 250)
INK = rgb(226, 236, 255)
MUTED = rgb(126, 152, 186)
MINT = rgb(45, 212, 191)
ROSE = rgb(251, 146, 168)

LANG = "da"
COPY = {
    "da": {
        "webhook_label": "Webhook",
        "webhook_hint": "Indsæt din Discord-webhook",
        "webhook_bad": "Det skal være en https-webhook fra discord.com.",
        "count_label": "Antal",
        "count_hint": "Hvor mange ledige navne vil du have?",
        "count_bad": "Skriv et helt tal over 0.",
        "names_label": "Navne",
        "names_hint": "2 bogstaver    3 bogstaver    4 bogstaver    5 andre navne",
        "names_bad": "Skriv 2, 3, 4 eller 5.",
        "place_label": "Sted",
        "place_hint": "0 alle, eller flere numre som 1 5 9",
        "place_bad": "Skriv et nummer fra listen, eller 0 for alle.",
        "place_menu": "1 guns.lol    2 discord    3 fortnite   4 roblox\n5 minecraft  6 github     7 telegram   8 chess\n9 twitch     10 kick       0 alle",
        "tagline": "finder ledige navne på mange sider",
        "subtitle": "ledige navne",
        "too_short": "{place} tillader ikke navne under {minimum} bogstaver, så det sted springes over.",
        "platform_blocked": "{place} svarede ikke, så det sted stoppes.",
        "cooldown": "{place} hviler et øjeblik. De andre steder kører videre.",
        "rest_long": "{place} hviler, fordi siden bad om en lang pause. Start den igen senere, eller brug din token.",
        "board": "overblik",
        "hits": "seneste fund",
        "live": "live",
        "resting": "hviler",
        "ready": "færdig",
        "short": "for kort",
        "preparing": "bygger listerne...",
        "token_help": "Discord lukker den offentlige søgning efter få navne. Din egen token tjekker navnene på din konto i stedet. Den skifter ikke navn og tilføjer ingen.",
        "token_hint": "Indsæt token, eller tryk Enter for at springe over",
        "token_bad": "Den token virkede ikke. Prøv igen, eller tryk Enter.",
        "token_ok": "tjekker navne på kontoen {name}",
        "token_skip": "bruger Discords offentlige navnetjek og skifter adresse, når en er brugt op",
        "mixing_letters": "blander {count} {place}-navne på {length} bogstaver...",
        "mixing_other": "laver andre {place}-navne...",
        "searching": "leder efter {target} ledige {place}-navne",
        "searching_one": "leder efter {target} ledigt {place}-navn",
        "none_left": "Der er ikke flere nye {place}-navne tilbage.",
        "free": "ledig",
        "sent": "sendt til webhook",
        "webhook_status": "webhook svarede {status} {detail}",
        "webhook_silent": "webhook svarede ikke",
        "checking": "tjekker",
        "checked": "tjekket",
        "free_of": "ledige",
        "wait": "discord siger vent",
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
            "starter sirando",
            "åbner session",
            "forbinder til siderne",
            "klargør webhook",
            "bygger navne",
            "sidste detaljer",
        ],
    },
    "en": {
        "webhook_label": "Webhook",
        "webhook_hint": "Paste your Discord webhook",
        "webhook_bad": "It has to be an https webhook from discord.com.",
        "count_label": "Amount",
        "count_hint": "How many free names do you want?",
        "count_bad": "Enter a whole number above 0.",
        "names_label": "Names",
        "names_hint": "2 letters    3 letters    4 letters    5 other names",
        "names_bad": "Enter 2, 3, 4 or 5.",
        "place_label": "Where",
        "place_hint": "0 all, or several numbers like 1 5 9",
        "place_bad": "Enter a number from the list, or 0 for all.",
        "place_menu": "1 guns.lol    2 discord    3 fortnite   4 roblox\n5 minecraft  6 github     7 telegram   8 chess\n9 twitch     10 kick       0 all",
        "tagline": "finds free names on a lot of sites",
        "subtitle": "free names",
        "too_short": "{place} does not allow names under {minimum} letters, so that site is skipped.",
        "platform_blocked": "{place} did not answer, so that site is stopped.",
        "cooldown": "{place} rests for a moment. The other sites keep going.",
        "rest_long": "{place} is resting because the site asked for a long pause. Start it again later, or use your token.",
        "board": "board",
        "hits": "latest finds",
        "live": "live",
        "resting": "resting",
        "ready": "done",
        "short": "too short",
        "preparing": "building the lists...",
        "token_help": "Discord closes the public search after a few names. Your own token checks names on your account instead. It does not change your name and it does not add anyone.",
        "token_hint": "Paste a token, or press Enter to skip",
        "token_bad": "That token did not work. Try again, or press Enter.",
        "token_ok": "checking names on the account {name}",
        "token_skip": "using Discord's public name check and switching address when one is used up",
        "mixing_letters": "shuffling {count} {place} names of {length} letters...",
        "mixing_other": "making other {place} names...",
        "searching": "looking for {target} free {place} names",
        "searching_one": "looking for {target} free {place} name",
        "none_left": "No new {place} names left.",
        "free": "free",
        "sent": "sent to webhook",
        "webhook_status": "webhook replied {status} {detail}",
        "webhook_silent": "webhook did not reply",
        "checking": "checking",
        "checked": "checked",
        "free_of": "free",
        "wait": "discord says wait",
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
            "opening session",
            "connecting to the sites",
            "preparing webhook",
            "building names",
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


def terminal_width() -> int:
    return max(40, shutil.get_terminal_size((100, 30)).columns)


def center(text: str) -> str:
    pad = max(0, (terminal_width() - len(text)) // 2)
    return " " * pad + text


def write(text: str = "") -> None:
    sys.stdout.write(text + "\n")
    sys.stdout.flush()


def write_centered(plain: str, color: str) -> None:
    pad = max(0, (terminal_width() - len(plain)) // 2)
    sys.stdout.write(f"{' ' * pad}{color}{plain}{RESET}\n")


def paint_watermark() -> int:
    """Print the dark blue SIRANDO watermark. Returns how many rows it used."""
    raw_lines = BANNER.splitlines()
    art_width = max(len(line) for line in raw_lines)
    lines = [line.ljust(art_width) for line in raw_lines]
    sys.stdout.write("\n")
    for line in lines:
        write_centered(line, BOLD + PURPLE)
    write_centered("━" * art_width, PURPLE_DEEP)
    write_centered(t("subtitle"), PURPLE_SOFT + DIM)
    sys.stdout.flush()
    return len(lines) + 3


def clear_screen() -> None:
    sys.stdout.write(BG + "\033[2J\033[H")
    sys.stdout.flush()


def ease(progress: float) -> float:
    progress = min(1.0, max(0.0, progress))
    return progress * progress * (3 - 2 * progress)


def banner_cells() -> tuple[list[tuple[int, int, str]], int, int]:
    source = BANNER.splitlines()
    width = max(len(item) for item in source)
    raw = [item.ljust(width) for item in source]
    cells = []
    for row, line in enumerate(raw):
        for col, char in enumerate(line):
            if char != " ":
                cells.append((col, row, char))
    return cells, len(raw[0]), len(raw)


def fall_offset(progress: float, column: int, drop: int) -> int:
    """How many rows a glyph still has to fall. 0 means it has landed."""
    lag = (column % 6) * 0.07
    span = max(0.25, 1 - lag)
    local = min(1.0, max(0.0, (progress - lag) / span))
    landed = 1 - (1 - local) ** 3
    return int(round((1 - landed) * drop))


def loading_frame(percent: int, message: str) -> list[tuple[str, str]]:
    bar_width = 32
    filled = round(bar_width * percent / 100)
    bar = "█" * filled + "░" * (bar_width - filled)
    inner = 42

    def fit(value: str) -> str:
        value = value[:inner]
        return value + " " * (inner - len(value))

    rows = [
        ("┌" + "─" * (inner + 2) + "┐", PURPLE),
        ("│ " + fit("SIRANDO") + " │", BOLD + PURPLE_HOT),
        ("│ " + fit(f"{bar}  {percent:3d}%") + " │", PURPLE),
        ("│ " + fit(message) + " │", PURPLE_SOFT),
        ("└" + "─" * (inner + 2) + "┘", PURPLE),
    ]
    return rows


def paint_grid(grid: list[list[tuple[str, str]]]) -> None:
    sys.stdout.write("\033[H")
    for row in grid:
        line = []
        for char, color in row:
            line.append(f"{color}{char}" if color else char)
        sys.stdout.write("".join(line) + RESET + "\033[K\n")
    sys.stdout.flush()


def put(grid: list[list[tuple[str, str]]], row: int, col: int, char: str, color: str) -> None:
    if row < 0 or col < 0 or row >= len(grid) or col >= len(grid[0]) or char == " ":
        return
    grid[row][col] = (char, color)


def loading_screen() -> None:
    cells, art_width, art_height = banner_cells()
    drop = 11
    fall_frames = 26
    bar_frames = 28
    rest_row = 1
    pad = max(0, (terminal_width() - art_width) // 2)
    box_slot = rest_row + art_height + 2
    screen_rows = box_slot + 7
    screen_cols = max(terminal_width(), art_width + pad + 2)
    messages = COPY[LANG]["load"]
    sys.stdout.write(HIDE_CURSOR)
    clear_screen()
    try:
        total = fall_frames + bar_frames
        for frame in range(total + 1):
            grid = [[(" ", "")] * screen_cols for _ in range(screen_rows)]
            fall_progress = min(1.0, frame / fall_frames)
            for col, row, char in cells:
                offset = fall_offset(fall_progress, col, drop)
                y = rest_row + row - offset
                put(grid, y, pad + col, char, BOLD + PURPLE)
                if offset > 0:
                    put(grid, y - 1, pad + col, char, PURPLE_DEEP)
                    put(grid, y - 2, pad + col, "·", DIM + PURPLE_DEEP)
            if fall_progress >= 0.92:
                rule = "━" * art_width
                for index, char in enumerate(rule):
                    put(grid, rest_row + art_height, pad + index, char, PURPLE_DEEP)
                subtitle = t("subtitle")
                sub_pad = pad + max(0, (art_width - len(subtitle)) // 2)
                for index, char in enumerate(subtitle):
                    put(grid, rest_row + art_height + 1, sub_pad + index, char, DIM + PURPLE_SOFT)
            if frame >= fall_frames:
                bar_progress = (frame - fall_frames) / bar_frames
                percent = int(ease(bar_progress) * 100)
                message = messages[min(len(messages) - 1, int(bar_progress * len(messages)))]
                box = loading_frame(percent, message)
                box_drop = int(round((1 - ease(bar_progress)) * 5))
                box_width = len(box[0][0])
                box_pad = max(0, (screen_cols - box_width) // 2)
                for line_index, (text, color) in enumerate(box):
                    y = box_slot + line_index - box_drop
                    for index, char in enumerate(text):
                        put(grid, y, box_pad + index, char, color)
            paint_grid(grid)
            if frame == total:
                break
            time.sleep(0.04)
        time.sleep(0.28)
    finally:
        sys.stdout.write(SHOW_CURSOR)
        sys.stdout.flush()


def ask(label: str, hint: str) -> str:
    write()
    write(f"  {PURPLE}{label}{RESET}")
    write(f"  {MUTED}{hint}{RESET}")
    sys.stdout.write(f"  {PURPLE_HOT}›{RESET} ")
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
    write_centered("SIRANDO", BOLD + PURPLE)
    write()
    write(f"  {PURPLE}Sprog / Language{RESET}")
    write(f"  {MUTED}1 Dansk    2 English{RESET}")
    while True:
        sys.stdout.write(f"  {PURPLE_HOT}›{RESET} ")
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


def prompt_mode() -> str:
    while True:
        value = ask(t("names_label"), t("names_hint")).lower()
        if value in {"2", "two", "to"}:
            return "2"
        if value in {"3", "three", "tre"}:
            return "3"
        if value in {"4", "four", "fire"}:
            return "4"
        if value in {"5", "other", "others", "andre", "andre navne", "names", "other names"}:
            return "other"
        write(f"  {ROSE}{t('names_bad')}{RESET}")


def prompt_discord_token() -> str:
    write()
    write(f"  {MUTED}{t('token_help')}{RESET}")
    while True:
        write(f"  {MUTED}{t('token_hint')}{RESET}")
        sys.stdout.write(f"  {PURPLE_HOT}›{RESET} ")
        sys.stdout.flush()
        value = input().strip()
        if not value:
            write(f"  {MUTED}{t('token_skip')}{RESET}")
            return ""
        account = discord_account_name(value)
        if account:
            write(f"  {MINT}{t('token_ok', name=account)}{RESET}")
            return value
        write(f"  {ROSE}{t('token_bad')}{RESET}")


def prompt_places() -> list[str]:
    words = {
        "1": "guns",
        "guns": "guns",
        "guns.lol": "guns",
        "2": "discord",
        "discord": "discord",
        "dc": "discord",
        "3": "fortnite",
        "fortnite": "fortnite",
        "fn": "fortnite",
        "4": "roblox",
        "roblox": "roblox",
        "5": "minecraft",
        "minecraft": "minecraft",
        "mc": "minecraft",
        "6": "github",
        "github": "github",
        "gh": "github",
        "7": "telegram",
        "telegram": "telegram",
        "tg": "telegram",
        "8": "chess",
        "chess": "chess",
        "9": "twitch",
        "twitch": "twitch",
        "10": "kick",
        "kick": "kick",
    }
    while True:
        write()
        for line in t("place_menu").splitlines():
            write(f"  {MUTED}{line}{RESET}")
        value = ask(t("place_label"), t("place_hint")).lower()
        if value in {"0", "alle", "all", "begge", "both"}:
            return list(PLACE_ORDER)
        chosen = []
        valid = True
        for part in value.replace(",", " ").split():
            place = words.get(part)
            if place is None:
                valid = False
                break
            if place not in chosen:
                chosen.append(place)
        if valid and chosen:
            return chosen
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


def build_letter_names(length: int, skip: set[str]) -> list[str]:
    alphabet = string.ascii_lowercase
    names = []
    for chars in itertools.product(alphabet, repeat=length):
        name = "".join(chars)
        if name not in skip:
            names.append(name)
    random.shuffle(names)
    return names


def build_other_names(skip: set[str]) -> list[str]:
    """Pronounceable names, not a full 3- or 4-letter sweep."""
    consonants = "bcdfghjklmnpqrstvwxyz"
    vowels = "aeiou"
    patterns = ("cvc", "cvcv", "cvcc", "vcv", "cvvc", "cvcvc")
    names: set[str] = set()
    tries = 0
    while len(names) < 6000 and tries < 20000:
        tries += 1
        pattern = random.choice(patterns)
        name = "".join(random.choice(vowels if kind == "v" else consonants) for kind in pattern)
        if name not in skip:
            names.add(name)
    pool = list(names)
    random.shuffle(pool)
    return pool


def build_names(mode: str, skip: set[str]) -> list[str]:
    if mode == "other":
        return build_other_names(skip)
    return build_letter_names(int(mode), skip)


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
                time.sleep(0.4)
                continue

            status = response.status_code
            if status in {301, 302, 307, 308}:
                if attempt >= 2 and resets == 0:
                    self.session = self._new_session()
                    resets += 1
                continue
            if status == 429:
                return "cooldown"
            if status == 404:
                return "free"
            if status != 200:
                time.sleep(0.4)
                continue

            text = response.text
            if "Username not found" in text and "Claim this username" in text:
                return "free"
            return "taken"
        return "error"


def limit_seconds(response: requests.Response) -> float | None:
    try:
        payload = response.json()
        if "retry_after" in payload:
            return float(payload["retry_after"])
    except (TypeError, ValueError):
        pass
    header = response.headers.get("Retry-After")
    if header:
        try:
            return float(header)
        except ValueError:
            return None
    return None


def discord_account_name(token: str) -> str | None:
    """Confirm a token belongs to an account. The token is not stored."""
    try:
        response = requests.get(
            DISCORD_ME_URL,
            headers={"Authorization": token, "User-Agent": USER_AGENT, "Accept": "application/json"},
            timeout=20,
        )
    except requests.RequestException:
        return None
    if response.status_code != 200:
        return None
    try:
        return str(response.json().get("username") or "")
    except ValueError:
        return None


class DiscordChecker:
    """Looks up whether a person already has the name. It does not claim it or add anyone."""

    def __init__(self, token: str = "") -> None:
        self.token = token.strip()
        self.public = requests.Session()
        self.public.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
        self.account = requests.Session()
        self.account.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
                "Content-Type": "application/json",
            }
        )
        if self.token:
            self.account.headers["Authorization"] = self.token
        self.quiet_until = {url: 0.0 for url in DISCORD_SUGGEST_URLS}
        self.cursor = 0

    def seconds_until_ready(self) -> float:
        now = time.monotonic()
        waiting = [until - now for until in self.quiet_until.values() if until > now]
        if len(waiting) < len(self.quiet_until):
            return 0.0
        return min(waiting) if waiting else 0.0

    def check(self, name: str) -> str:
        if self.token:
            result = self._account(name)
            if result != "cooldown":
                return result
        return self._public(name)

    def _account(self, name: str) -> str:
        """Dry-run on the account. It does not change the username."""
        for _attempt in range(2):
            try:
                response = self.account.post(
                    DISCORD_ACCOUNT_URL, json={"username": name}, timeout=20
                )
            except requests.RequestException:
                return "error"
            if response.status_code == 200:
                try:
                    taken = response.json().get("taken")
                except ValueError:
                    return "error"
                if taken is True:
                    return "taken"
                if taken is False:
                    return "free"
                return "error"
            if response.status_code == 429:
                wait = limit_seconds(response)
                if wait is not None and wait <= 4:
                    time.sleep(wait)
                    continue
                return "cooldown"
            return "error"
        return "cooldown"

    def _public(self, name: str) -> str:
        """One suggestion lookup. A long limit parks that address and tries the next."""
        limited = False
        for _step in range(len(DISCORD_SUGGEST_URLS)):
            now = time.monotonic()
            url = DISCORD_SUGGEST_URLS[self.cursor % len(DISCORD_SUGGEST_URLS)]
            self.cursor += 1
            if self.quiet_until[url] > now:
                limited = True
                continue
            host = urlparse(url).netloc
            try:
                response = self.public.get(
                    url,
                    params={"global_name": name},
                    headers={
                        "Origin": f"https://{host}",
                        "Referer": f"https://{host}/register",
                    },
                    timeout=20,
                )
            except requests.RequestException:
                continue
            if response.status_code == 429:
                wait = limit_seconds(response)
                if wait is not None and wait <= 3:
                    time.sleep(wait)
                else:
                    self.quiet_until[url] = time.monotonic() + (wait if wait is not None else 60)
                limited = True
                continue
            if response.status_code != 200:
                continue
            try:
                suggested = str(response.json().get("username", "")).lower()
            except ValueError:
                continue
            if not suggested:
                continue
            if suggested == name.lower():
                return "free"
            return "taken"
        return "cooldown" if limited else "error"


class RobloxChecker:
    """Uses Roblox's public signup check. It does not create an account."""

    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
                "Content-Type": "application/json",
            }
        )

    def _body(self, name: str) -> dict[str, str]:
        return {
            "username": name,
            "birthday": "2000-01-01T00:00:00.000Z",
            "context": "Signup",
        }

    def check(self, name: str) -> str:
        for _attempt in range(4):
            try:
                response = self.session.post(ROBLOX_URL, json=self._body(name), timeout=20)
            except requests.RequestException:
                time.sleep(0.4)
                continue
            if response.status_code == 403:
                token = response.headers.get("x-csrf-token")
                if token:
                    self.session.headers["x-csrf-token"] = token
                    continue
            if response.status_code == 429:
                return "cooldown"
            if response.status_code != 200:
                time.sleep(0.4)
                continue
            try:
                code = response.json().get("code")
            except ValueError:
                return "error"
            if code == 0:
                return "free"
            return "taken"
        return "error"


class FortniteChecker:
    """Uses Epic's display-name check from the signup page. It does not create an account."""

    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept": "application/json, text/plain, */*",
                "Content-Type": "application/json",
                "Origin": "https://www.epicgames.com",
                "Referer": "https://www.epicgames.com/id/register",
            }
        )
        self.ready = False

    def _prepare(self) -> None:
        if self.ready:
            return
        self.session.get("https://www.epicgames.com/id/api/location", timeout=20)
        token = self.session.cookies.get("XSRF-TOKEN")
        if token:
            self.session.headers["X-XSRF-TOKEN"] = token
        self.ready = True

    def check(self, name: str) -> str:
        for attempt in range(3):
            try:
                self._prepare()
                response = self.session.post(
                    FORTNITE_URL, json={"displayName": name}, timeout=20
                )
            except requests.RequestException:
                time.sleep(0.4)
                continue
            if response.status_code == 204:
                return "free"
            if response.status_code == 400:
                return "taken"
            if response.status_code == 429:
                return "cooldown"
            return "error"
        return "error"


class MinecraftChecker:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT

    def check(self, name: str) -> str:
        try:
            response = self.session.get(
                f"https://api.mojang.com/users/profiles/minecraft/{name}",
                timeout=20,
            )
        except requests.RequestException:
            return "error"
        if response.status_code == 200:
            return "taken"
        if response.status_code in {204, 404}:
            return "free"
        if response.status_code == 429:
            return "cooldown"
        return "error"


class GitHubChecker:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update(
            {"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"}
        )

    def check(self, name: str) -> str:
        try:
            response = self.session.get(f"https://api.github.com/users/{name}", timeout=20)
        except requests.RequestException:
            return "error"
        if response.status_code == 200:
            return "taken"
        if response.status_code == 404:
            return "free"
        if response.status_code in {403, 429}:
            return "cooldown"
        return "error"


class TelegramChecker:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT

    def check(self, name: str) -> str:
        try:
            response = self.session.get(f"https://t.me/{name}", timeout=20)
        except requests.RequestException:
            return "error"
        if response.status_code == 429:
            return "cooldown"
        if response.status_code != 200:
            return "error"
        if f"Contact @{name}" in response.text:
            return "free"
        return "taken"


class ChessChecker:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT

    def check(self, name: str) -> str:
        try:
            response = self.session.get(
                f"https://api.chess.com/pub/player/{name}", timeout=20
            )
        except requests.RequestException:
            return "error"
        if response.status_code == 200:
            return "taken"
        if response.status_code == 404:
            return "free"
        if response.status_code == 429:
            return "cooldown"
        return "error"


class TwitchChecker:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Client-Id": "kimne78kx3ncx6brgo4mv6wki5h1ko",
                "Content-Type": "application/json",
            }
        )

    def check(self, name: str) -> str:
        query = {
            "query": "query($login:String!){user(login:$login){login}}",
            "variables": {"login": name},
        }
        try:
            response = self.session.post("https://gql.twitch.tv/gql", json=query, timeout=20)
        except requests.RequestException:
            return "error"
        if response.status_code == 429:
            return "cooldown"
        if response.status_code != 200:
            return "error"
        try:
            user = response.json().get("data", {}).get("user")
        except ValueError:
            return "error"
        if user:
            return "taken"
        return "free"


class KickChecker:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update(
            {"User-Agent": USER_AGENT, "Accept": "application/json"}
        )

    def check(self, name: str) -> str:
        try:
            response = self.session.get(
                f"https://kick.com/api/v2/channels/{name}", timeout=20
            )
        except requests.RequestException:
            return "error"
        if response.status_code == 200:
            return "taken"
        if response.status_code == 404:
            return "free"
        if response.status_code == 429:
            return "cooldown"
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
            time.sleep(min(wait, 2))
            continue
        detail = response.text.strip().replace("\n", " ")[:140]
        return False, t("webhook_status", status=response.status_code, detail=detail).strip()
    return False, t("webhook_silent")


CHECKERS = {
    "guns": Checker,
    "discord": DiscordChecker,
    "fortnite": FortniteChecker,
    "roblox": RobloxChecker,
    "minecraft": MinecraftChecker,
    "github": GitHubChecker,
    "telegram": TelegramChecker,
    "chess": ChessChecker,
    "twitch": TwitchChecker,
    "kick": KickChecker,
}


def paint_board(
    lanes: list[dict[str, object]],
    hits: list[tuple[str, str]],
    started: float,
    target: int,
) -> None:
    clear_screen()
    write_centered("SIRANDO", BOLD + PURPLE)
    write_centered(t("tagline"), MUTED)
    elapsed = int(time.monotonic() - started)
    mins, secs = divmod(elapsed, 60)
    running = [lane for lane in lanes if lane["state"] != "short"]
    total = sum(len(lane["found"]) for lane in running)
    goal = target * len(running)
    write()
    write(
        f"  {PURPLE}{t('board')}{RESET}  {INK}{total}/{goal}{RESET}"
        f"  {MUTED}{mins:02d}:{secs:02d}{RESET}"
    )
    write(f"  {PURPLE_DEEP}{'─' * 56}{RESET}")
    for lane in lanes:
        state = str(lane["state"])
        label = {
            "run": t("live"),
            "rest": t("resting"),
            "done": t("ready"),
            "short": t("short"),
            "empty": t("ready"),
        }.get(state, state)
        found = lane["found"]
        width = 14
        filled = 0 if target == 0 or state == "short" else round(width * min(1, len(found) / target))
        bar = "█" * filled + "░" * (width - filled)
        current = str(lane["current"])
        count = f"{len(found)}/{target}" if state != "short" else "—"
        write(
            f"  {PURPLE}{PLACES[str(lane['platform'])]:<12}{RESET} {PURPLE_HOT}{bar}{RESET}"
            f"  {INK}{count:<7}{RESET} {MUTED}{label:<8}{RESET} {INK}{current:<8}{RESET}"
        )
    write(f"  {PURPLE_DEEP}{'─' * 56}{RESET}")
    write(f"  {MUTED}{t('hits')}{RESET}")
    if not hits:
        write(f"  {MUTED}…{RESET}")
    for platform, name in hits[-6:]:
        write(f"  {MINT}{name:<10}{RESET} {MUTED}{PLACES[platform]}{RESET}")
    sys.stdout.flush()


def scan(
    webhook: str, target: int, mode: str, places: list[str], token: str
) -> tuple[list[tuple[str, str]], list[dict[str, object]]]:
    write()
    write(f"  {MUTED}{t('preparing')}{RESET}")
    lanes: list[dict[str, object]] = []
    for platform in places:
        if mode != "other" and int(mode) < MIN_LENGTH[platform]:
            lanes.append(
                {
                    "platform": platform,
                    "names": [],
                    "index": 0,
                    "checker": None,
                    "found": [],
                    "checked": 0,
                    "errors": 0,
                    "state": "short",
                    "current": "",
                    "wait_until": 0.0,
                }
            )
            continue
        names = build_names(mode, load_known(platform))
        checker = DiscordChecker(token) if platform == "discord" else CHECKERS[platform]()
        lanes.append(
            {
                "platform": platform,
                "names": names,
                "index": 0,
                "checker": checker,
                "found": [],
                "checked": 0,
                "errors": 0,
                "state": "run" if names else "empty",
                "current": "",
                "wait_until": 0.0,
            }
        )

    hits: list[tuple[str, str]] = []
    started = time.monotonic()
    sys.stdout.write(HIDE_CURSOR)
    try:
        while True:
            now = time.monotonic()
            for lane in lanes:
                if lane["state"] == "rest" and float(lane["wait_until"]) <= now:
                    lane["state"] = "run"
            runnable = [
                lane
                for lane in lanes
                if lane["state"] == "run"
                and len(lane["found"]) < target
                and lane["index"] < len(lane["names"])
            ]
            if not runnable:
                pending = [
                    lane
                    for lane in lanes
                    if lane["state"] == "rest"
                    and lane["index"] < len(lane["names"])
                    and len(lane["found"]) < target
                ]
                if not pending:
                    break
                gap = min(float(lane["wait_until"]) for lane in pending) - time.monotonic()
                paint_board(lanes, hits, started, target)
                if gap > 25:
                    break
                time.sleep(min(max(gap, 0.05), 1.0))
                continue

            for lane in runnable:
                names = lane["names"]
                name = names[lane["index"]]
                lane["current"] = name
                paint_board(lanes, hits, started, target)
                result = lane["checker"].check(name)
                if result == "cooldown":
                    lane["errors"] = 0
                    lane["state"] = "rest"
                    ready = 2.0
                    seconds = getattr(lane["checker"], "seconds_until_ready", None)
                    if seconds is not None:
                        ready = max(seconds(), 1.0)
                    lane["wait_until"] = time.monotonic() + ready
                    continue
                lane["index"] = int(lane["index"]) + 1
                lane["checked"] = int(lane["checked"]) + 1
                if result == "error":
                    lane["errors"] = int(lane["errors"]) + 1
                    if int(lane["errors"]) >= 4:
                        lane["state"] = "rest"
                        lane["wait_until"] = time.monotonic() + 2
                        lane["errors"] = 0
                    time.sleep(DELAYS[str(lane["platform"])])
                    continue
                lane["errors"] = 0
                if result == "free":
                    platform = str(lane["platform"])
                    remember(platform, name)
                    lane["found"].append((platform, name))
                    hits.append((platform, name))
                    send_webhook(webhook, platform, name)
                    if len(lane["found"]) >= target:
                        lane["state"] = "done"
                if lane["index"] >= len(names):
                    lane["state"] = "done"
                time.sleep(DELAYS[str(lane["platform"])])
            paint_board(lanes, hits, started, target)
    except KeyboardInterrupt:
        paint_board(lanes, hits, started, target)
        return hits, lanes
    finally:
        sys.stdout.write(SHOW_CURSOR)
        sys.stdout.flush()
    return hits, lanes


def show_menu() -> None:
    clear_screen()
    paint_watermark()
    write()
    write_centered(t("tagline"), MUTED)
    sys.stdout.write(f"\033]0;SIRANDO\007")
    sys.stdout.flush()


def finish(found: list[tuple[str, str]], target: int, lanes: list[dict[str, object]]) -> None:
    write()
    write(f"  {PURPLE}{'━' * 42}{RESET}")
    if found and len(found) >= target:
        saved_key = "saved_one" if len(found) == 1 else "saved"
        write(f"  {MINT}{t('done')}{RESET} {INK}{t(saved_key, count=len(found))}{RESET}")
    elif found:
        write(f"  {PURPLE_SOFT}{t('partial', count=len(found), target=target)}{RESET}")
        write(f"  {MUTED}{t('partial_note')}{RESET}")
    else:
        write(f"  {ROSE}{t('none')}{RESET}")
    for platform, name in found:
        write(f"    {PURPLE_HOT}{name}{RESET}  {MUTED}{PLACES[platform]}{RESET}")
    for lane in lanes:
        if lane["state"] == "rest":
            write(f"  {MUTED}{t('rest_long', place=PLACES[str(lane['platform'])])}{RESET}")
        if lane["state"] == "short":
            write(
                f"  {MUTED}{t('too_short', place=PLACES[str(lane['platform'])], minimum=MIN_LENGTH[str(lane['platform'])])}{RESET}"
            )
    write()


def main() -> None:
    setup_console()
    clear_screen()
    prompt_language()
    loading_screen()
    show_menu()
    webhook = prompt_webhook()
    target = prompt_count()
    mode = prompt_mode()
    places = prompt_places()
    token = prompt_discord_token() if "discord" in places else ""
    found: list[tuple[str, str]] = []
    lanes: list[dict[str, object]] = []
    try:
        found, lanes = scan(webhook, target, mode, places, token)
    except KeyboardInterrupt:
        pass
    active = sum(1 for lane in lanes if lane["state"] != "short")
    finish(found, target * active if active else target, lanes)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.stdout.write(SHOW_CURSOR + "\n")
        write(f"{ROSE}{t('stopped')}{RESET}")
    finally:
        sys.stdout.write(SHOW_CURSOR)
        sys.stdout.flush()
