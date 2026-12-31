#!/usr/bin/env python3
"""Builds the Peppi website from src/ into docs/ (what GitHub Pages serves).

    python3 build.py

Each page in src/pages/ starts with a JSON comment:
    <!--{"title": "...", "description": "...", "nav": "plans"}-->
and is wrapped in src/layout.html. Tokens such as {{garment:dress}} or
{{icon:heart}} are replaced with the inline SVGs below. Standard library only.
"""
import hashlib
from html import escape as html_escape
import json
import itertools
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

import guides

ROOT = Path(__file__).parent
SRC = ROOT / "src"
OUT = ROOT / "docs"
SITE = "https://peppi.style"
DOMAIN = "peppi.style"

# The six garments from the app's launch page, in their 60 x 60 boxes.
GARMENTS = {
    "tshirt": '<path pathLength="1" d="M22 8 9 14 4 27l9 3 1 24h32l1-24 9-3-5-13-13-6q-8 9-16 0Z"/>',
    "dress": '<path pathLength="1" d="M23 5l1 16-13 34q19 4 38 0L36 21l1-16"/><path pathLength="1" d="M23 5q7 8 14 0"/><path pathLength="1" d="M24 21q6 3 12 0"/>',
    "trousers": '<path pathLength="1" d="M15 6h30l4 49H35l-5-33-5 33H11Z"/><path pathLength="1" d="M15 12h30"/>',
    "heel": '<path pathLength="1" d="M3 49q1-8 12-8 12 0 21-11l9-6q8-2 8 7v6l-2 20h-3l-1-14q-16 4-31 10H7q-5 0-4-4Z"/><path pathLength="1" d="M16 50q15-6 31-10"/>',
    "handbag": '<path pathLength="1" d="M10 25h40l4 29H6Z"/><path pathLength="1" d="M20 25c0-17 20-17 20 0"/><path pathLength="1" d="M26 34h8"/>',
    "sunglasses": '<circle pathLength="1" cx="17" cy="33" r="11"/><circle pathLength="1" cx="43" cy="33" r="11"/><path pathLength="1" d="M28 31q2-4 4 0"/><path pathLength="1" d="M6 31 2 24"/><path pathLength="1" d="M54 31l4-7"/>',
}
# The user's own pieces in the hero's Outfit Ideas phone: flat garments,
# filled with their colour ({{piece:name:#hex}}), outlined in ink.
PIECES = {
    "tee": GARMENTS["tshirt"],
    "knit": '<path d="M22 8 10 13 5 50h8l4-27v31h26V23l4 27h8L50 13 38 8q-8 6-16 0Z"/><path class="piece-line" d="M17 50h26"/>',
    "shirt": '<path d="M22 8 10 13 5 50h8l4-27v31h26V23l4 27h8L50 13 38 8q-8 6-16 0Z"/><path class="piece-line" d="M22 8l8 9 8-9M30 17v37"/>',
    "coat": '<path d="M21 5 10 10 6 52h7l3-26v31h28V26l3 26h7L50 10 39 5l-9 14Z"/><path class="piece-line" d="M21 5l9 14 9-14M30 19v38M16 36h28"/>',
    "bomber": '<path d="M22 9 11 14 7 44h7l2-20v22h28V24l2 20h7L49 14 38 9q-8 5-16 0Z"/><path class="piece-line" d="M16 42h28M30 12v34"/>',
    "trousers": GARMENTS["trousers"],
    "dress": '<path d="M23 5l1 16-13 34q19 4 38 0L36 21l1-16q-7 8-14 0Z"/><path class="piece-line" d="M24 21q6 3 12 0"/>',
    "handbag": GARMENTS["handbag"],
    "loafer": '<path d="M5 41q0-7 8-7 10 0 18-6 8-2 14 2 9 4 9 12v3H5Z"/><path class="piece-line" d="M5 45h49M24 31q5 4 10 0"/>',
    "boot": '<path d="M20 6h16v27q0 4 6 6 12 3 12 10v5H18Z"/><path class="piece-line" d="M18 50h38"/>',
    "sneaker": '<path d="M5 42q0-8 8-8 6 0 12-6l6 3q6 4 14 5 10 1 10 8v4H5Z"/><path class="piece-line" d="M5 46h50M24 32l4 3M29 30l3 3"/>',
}
PIECE_NAMES = {"tee": "T-shirt", "knit": "Knit", "shirt": "Shirt", "coat": "Coat", "bomber": "Jacket", "trousers": "Trousers",
               "dress": "Dress", "handbag": "Handbag", "loafer": "Loafers", "boot": "Boots", "sneaker": "Sneakers"}


def piece(name, colour):
    return f'<svg class="piece" viewBox="0 0 60 60" style="--g:{colour}" aria-hidden="true">{PIECES[name]}</svg>'


GARMENT_NAMES = {"tshirt": "T-shirt", "dress": "Dress", "trousers": "Trousers", "heel": "Stiletto pump", "handbag": "Handbag", "sunglasses": "Sunglasses"}

# Line icons, 24 x 24, stroked with currentColor by the stylesheet.
ICONS = {
    "hanger": '<path d="M12 7.5V6.2a2.2 2.2 0 1 1 2.2-2.2"/><path d="M12 7.5 2.8 14.6c-.8.6-.4 1.9.6 1.9h17.2c1 0 1.4-1.3.6-1.9Z"/>',
    "camera": '<path d="M4 8h3l2-3h6l2 3h3a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1Z"/><circle cx="12" cy="13.5" r="3.5"/>',
    "person": '<circle cx="12" cy="5" r="2.5"/><path d="M12 8v7m0 0-3 6m3-6 3 6M7 11l5-3 5 3"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "palette": '<path d="M12 3a9 9 0 1 0 0 18c1.2 0 1.6-.9 1.3-1.8-.4-1.1.3-2.2 1.5-2.2H17a4 4 0 0 0 4-4c0-5.5-4-10-9-10Z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10" cy="7" r="1"/><circle cx="15" cy="7.5" r="1"/>',
    "heart": '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10Z"/>',
    "sparkle": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8Z"/><path d="M19 16l.7 1.8 1.8.7-1.8.7L19 21l-.7-1.8-1.8-.7 1.8-.7Z"/>',
    "refresh": '<path d="M20 11a8 8 0 0 0-14.3-4.9L4 8"/><path d="M4 3v5h5"/><path d="M4 13a8 8 0 0 0 14.3 4.9L20 16"/><path d="M20 21v-5h-5"/>',
    "photo": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="m21 16-5-5-9 9"/>',
    "lock": '<rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
    "ruler": '<path d="M3 17 17 3l4 4L7 21Z"/><path d="m7 13 2 2M10 10l2 2M13 7l2 2"/>',
    "face": '<circle cx="12" cy="12" r="9"/><path d="M9 10h.01M15 10h.01M8.5 15a5 5 0 0 0 7 0"/>',
    "mirror": '<rect x="6" y="2" width="12" height="20" rx="3"/><path d="M10 6l-2 2M13 6l-5 5"/>',
    "hat": '<path d="M4 17h16"/><path d="M6 17c0-6 2.5-10 6-10s6 4 6 10"/><path d="M3 4 21 20"/>',
    "light": '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2V16h5v-.1c0-.8.4-1.5 1-2A6 6 0 0 0 12 3Z"/>',
    "turn": '<path d="M12 4a8 8 0 1 1-7.4 5"/><path d="M4 4v5h5"/>',
    "shield": '<path d="M12 3 4 6v6c0 5 3.4 8.4 8 9 4.6-.6 8-4 8-9V6Z"/><path d="m9 12 2 2 4-4"/>',
    "trash": '<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "play": '<path d="M5 3.5v17l15-8.5Z"/>',
    "repeat": '<path d="M17 2l4 4-4 4"/><path d="M3 11V9a3 3 0 0 1 3-3h15"/><path d="M7 22l-4-4 4-4"/><path d="M21 13v2a3 3 0 0 1-3 3H3"/>',
}

# Store links. Placeholders until the listings are live: they keep the
# visitor on the page's app section. Replace them with the real listing
# URLs (and the stores' official badges) at launch.
PLAY_URL = "index.html#get"
APP_STORE_URL = "index.html#get"

# The launch sign-up: Brevo's subscription form (list "Peppi launch", double
# opt-in), sent by site.js with fetch so the visitor stays on the page; without
# JavaScript it posts as a plain form. email_address_check is Brevo's bot trap.
SIGNUP_URL = ("https://2c6b7a1a.sibforms.com/serve/MUIFAMsmIzZuRpb6InByKUFx8zRR9E_yAZD1WT4AFIygPHtLMCBeG9sN4zh5tjE_"
              "iMlz4D17W4FN_W4oOO_57lYlqs6gGUhC3IW6k2VEBeobauJseaUTfGw8Q9StB34ExTMlMHWNMcdYKQ54Fr9QjGyTop3cboBBHmN"
              "tvodMD3K4n9qJEXkbYcpfsi0YS49Vv96llzS092cy_aJv4Q==")


def signup(where):
    return (f'<form class="signup signup--{where}" action="{SIGNUP_URL}" method="post" data-signup>'
            f'<label class="signup-label" for="signup-{where}">Be the first to know when Peppi launches</label>'
            f'<div class="signup-row"><input id="signup-{where}" type="email" name="EMAIL" required autocomplete="email" '
            f'inputmode="email" placeholder="Your email">'
            f'<button class="btn" type="submit">Notify me</button></div>'
            f'<input class="signup-trap" type="text" name="email_address_check" value="" tabindex="-1" autocomplete="off" aria-hidden="true">'
            f'<input type="hidden" name="locale" value="en">'
            f'<p class="signup-note" role="status" data-signup-note>One email when the app is out, nothing else. '
            f'<a href="privacy.html#signup">Privacy</a></p></form>')


# The logo (2026-12-30, the new look): a rounded triangle of three folded
# ribbons in the rainbow from the owner's picture (blue to green, purple to
# teal, magenta to orange), with a triangle of space at its heart. The magenta-to-orange ribbon
# runs on down past the triangle as a stem, so the whole mark reads as a P. Drawn by
# geometry: each ribbon runs along one side and wraps the next corner; a soft
# shadow marks the folds. All three corners and the opening are rounded (a
# mask, so the seams stay crisp) and a soft shadow lies under it, as in the
# picture. Fixed colours, the same on paper and on ink.
LOGO = ('<svg class="logo" viewBox="4 2 100 126" aria-hidden="true">'
        '<defs><linearGradient id="pm0" gradientUnits="userSpaceOnUse" x1="56.1" y1="50.0" x2="14.0" y2="8.0"><stop offset="0.00" stop-color="#2F6FE8"/><stop offset="0.42" stop-color="#4E8BF0"/><stop offset="0.85" stop-color="#B28AF2"/></linearGradient><linearGradient id="pm1" gradientUnits="userSpaceOnUse" x1="22.5" y1="27.3" x2="22.5" y2="114.0"><stop offset="0" stop-color="#C43FD0"/><stop offset="0.45" stop-color="#E8283D"/><stop offset="0.9" stop-color="#F7931E"/></linearGradient><linearGradient id="pm2" gradientUnits="userSpaceOnUse" x1="31.0" y1="63.5" x2="92.0" y2="50.0"><stop offset="0.00" stop-color="#9B3FE6"/><stop offset="0.28" stop-color="#2F78EA"/><stop offset="0.57" stop-color="#18BFA0"/><stop offset="0.85" stop-color="#2CC84A"/></linearGradient><filter id="pm-fold" filterUnits="userSpaceOnUse" x="-10" y="-10" width="120" height="200"><feDropShadow dx="0" dy="0.6" stdDeviation="1.4" flood-color="#1a1030" flood-opacity="0.22"/></filter><radialGradient id="pm-floor"><stop offset="0" stop-color="#1a1030" stop-opacity="0.38"/><stop offset="0.6" stop-color="#1a1030" stop-opacity="0.12"/><stop offset="1" stop-color="#1a1030" stop-opacity="0"/></radialGradient><mask id="pm-shape" maskUnits="userSpaceOnUse" x="-10" y="-10" width="130" height="200"><path d="M66.7 50.0L26.0 28.1L26.0 71.9Z" fill="#fff" stroke="#fff" stroke-width="24.0" stroke-linejoin="round"/><rect x="14" y="60" width="17.0" height="54.0" rx="7.0" fill="#fff"/><path d="M47.7 50.0L35.0 43.2L35.0 56.8Z" fill="#000" stroke="#000" stroke-width="8" stroke-linejoin="round"/></mask></defs><ellipse class="logo-floor" cx="40" cy="121.0" rx="30" ry="3.4" fill="url(#pm-floor)"/><g mask="url(#pm-shape)"><g filter="url(#pm-fold)"><path d="M74.1 40.3L14.0 8.0L14.0 27.3L56.1 50.0Z" fill="url(#pm0)"/></g><g filter="url(#pm-fold)"><path d="M14.0 27.3L14.0 114.0L31.0 114.0L31.0 82.8L31.0 36.5Z" fill="url(#pm1)"/></g><g filter="url(#pm-fold)"><path d="M31.0 82.8L92.0 50.0L74.1 40.3L31.0 63.5Z" fill="url(#pm2)"/></g></g>'
        '</svg>')

# The home page's outfit photos (free Unsplash photos, full length),
# credited in the footer of the pages that show them.
PHOTOGRAPHERS = [
    ("McFollis", "thisismcfollis"), ("Shaikh Musaddik", "shaikhmusaddik_9420862_sink"), ("K Studios", "kstudios"),
    ("ALIREZA Pandkhahi", "kroba313"), ("Filip Rankovic Grobgaard", "filipgrobgaard"), ("Ramy Mamdouh", "romba100"),
    ("Salar Arif", "salararif28"), ("Look Studio", "lookphoto"), ("Anton Polidovets", "wrecker2281337"),
    ("Reza Shahriari", "officialthereza"), ("Jon Tyson", "jontyson"), ("Hong bz", "hongbz"),
    ("David Suarez", "davidprspctive"), ("Dion Martins", "dionmartins"), ("Babak Eshaghian", "babak22ir"),
    ("Marcel Strauß", "martzzl"), ("Megan Ruth", "meganruthphoto"), ("Anton K Wibowo", "antonkwibowo"),
    ("lhon karwan", "lhonkarwanhamasalih"), ("Allef Vinicius", "seteph"), ("avat fathiazar", "avatno"),
    ("Frames For Your Heart", "framesforyourheart"), ("Oswald Elsaboath", "ozzzyphotos"), ("Good Faces", "goodfacesagency"),
    ("Alekon pictures", "alekonpictures"), ("Brian Lundquist", "bwl667"), ("Olga Zhuravleva", "zabegina"),
    ("Muhammad Numan", "numaninsari"), ("Atiyeh Fathi", "atiyehfathi"), ("M. Brauer", "mebradus"),
    ("Khaled Ghareeb", "khaledkagii"), ("Hunter Moranville", "onehunna"), ("Fred Kloet", "5dworkspace"),
    ("litoon dev", "litoondev"), ("AllGo - An App For Plus Size People", "canweallgo"), ("Vishal Kampani", "vishalkampani"),
    ("Konstantin Mishchenko", "meduzakos"), ("MOHAMMAD AL JANNAT RAKIN", "aljannatrakin"), ("Filipp Romanovski", "filipp_roman_photography"),
    ("nicola dowie", "nickynoodles13"), ("Abdulhameed Al-ameri", "hamedo_ka"), ("Sou Jest", "soujest"),
    ("Oscar Omondi", "xodusdigitals"), ("Michael Kyule", "madness_leahcim_"), ("Devin Santiago", "ydcphotography"),
    ("Christian Agbede", "chriscreations__"), ("Gufran Mansuri", "gufran2001"), ("Navid Sohrabi", "navidsohrabi"),
    ("Rodrigo Rodrigues | WOLF Λ R T", "wolfart32"), ("Daria Trofimova", "da161"), ("Clem Onojeghuo", "clemono"),
    ("IMANA", "imanaindia"), ("Nadeem Choudhary", "hyper_nawab"), ("Mohamad Khosravi", "mohamadkhosravi"),
    ("Jason Tran", "jasonntran"), ("Asal Mshk", "asalmashkoori"), ("Юрий Баринов", "studentapk"),
]


def last_changed(page):
    """When a page last really changed, for the sitemap: today if its source
    has uncommitted edits, else the date of the last commit touching it."""
    path = str(page.relative_to(ROOT))
    try:
        if subprocess.run(["git", "status", "--porcelain", "--", path], cwd=ROOT,
                          capture_output=True, text=True, check=True).stdout.strip():
            return date.today().isoformat()
        day = subprocess.run(["git", "log", "-1", "--format=%cs", "--", path], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout.strip()
        return day or date.today().isoformat()
    except (OSError, subprocess.CalledProcessError):
        return date.today().isoformat()


def credits_html():
    links = [f'<a href="https://unsplash.com/@{user}">{name}</a>' for name, user in PHOTOGRAPHERS]
    names = ", ".join(links[:-1]) + " and " + links[-1]
    return ('<details class="credits"><summary>Photo credits</summary>'
            f'<p>Outfit photos by {names} on <a href="https://unsplash.com">Unsplash</a>.</p>'
            '<p>Some pictures on this website were generated with AI, including '
            'the Alternative &amp; Expressive looks. The people in them aren\'t real, and the settings aren\'t '
            'real events or places.</p>'
            '<p>The people shown in photos on this website and in the Peppi app are not affiliated with Peppi '
            'and do not endorse it. Their photos are used only to show examples of outfits.</p></details>')


NAV = [
    ("home", "index.html", "Home"),   # the bar has no logo, so Home leads back (2026-12-30)
    ("how", "index.html#how", "How it works"),
    ("ideas", "outfit-ideas.html", "Outfit ideas"),
    ("dna", "style-dna.html", "Style DNA"),
    ("wardrobe", "wardrobe.html", "Wardrobe"),
    ("tryon", "try-on.html", "Try-on"),
    ("plans", "plans.html", "Plans"),
    ("faq", "faq.html", "FAQ"),
]


def garment(name, cls="garment"):
    return (f'<svg class="{cls}" viewBox="0 0 60 60" role="img" aria-label="{GARMENT_NAMES[name]}">'
            f'{GARMENTS[name]}</svg>')


def icon(name):
    return f'<svg class="icon-{name}" viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>'


# Shorter text on phones (the owner, 2026-11-21: people found the mobile
# site wordy; the desktop site stays as it is). In pages, [[long||short]]
# shows the long text on wide screens and the short one on phones; an
# empty short drops the text on phones. Whole elements: class "m-hide".
# The breakpoint is in site.css (.t-long / .t-short).
SHORT = re.compile(r"\[\[(.+?)\|\|(.*?)\]\]", re.S)


def long_only(text):
    return SHORT.sub(lambda m: m.group(1), text)


def shorten(text):
    def both(m):
        short = f'<span class="t-short">{m.group(2)}</span>' if m.group(2) else ""
        return f'<span class="t-long">{m.group(1)}</span>{short}'
    return SHORT.sub(both, text)


# Each logo on a page gets its own gradient, mask and filter names: with one
# set of ids, every copy drew from the first copy's, and when that one was
# hidden (the phone bar's logo on desktop) Chrome drew none of them.
_logo_ids = itertools.count(1)


def logo():
    n = next(_logo_ids)
    return re.sub(r'(id="|url\(#)pm', rf"\g<1>p{n}m", LOGO)


def render(text):
    text = shorten(text)
    text = re.sub(r"\{\{garment:(\w+)\}\}", lambda m: garment(m.group(1)), text)
    text = re.sub(r"\{\{garment-draw:(\w+)\}\}", lambda m: garment(m.group(1), "garment draw"), text)
    text = re.sub(r"\{\{icon:(\w+)\}\}", lambda m: icon(m.group(1)), text)
    text = re.sub(r"\{\{piece:(\w+):(#[0-9A-Fa-f]{6})\}\}", lambda m: piece(m.group(1), m.group(2)), text)
    text = re.sub(r"\{\{logo\}\}", lambda m: logo(), text)
    text = re.sub(r"\{\{signup:(\w+)\}\}", lambda m: signup(m.group(1)), text)
    text = text.replace("{{play_url}}", PLAY_URL).replace("{{appstore_url}}", APP_STORE_URL)
    text = text.replace("{{year}}", str(date.today().year))
    return text


def nav_html(active):
    links = []
    for key, href, label in NAV:
        current = ' aria-current="page"' if key == active else ""
        links.append(f'<a href="{href}"{current}>{label}</a>')
    links.append('<a class="nav-cta" href="index.html#get">Get the app</a>')
    return "\n          ".join(links)


def clean_links(html):
    """Links in their canonical form, as each page's canonical tag names it
    ("faq.html" -> "/faq", "index.html#get" -> "/#get"), so search engines
    find one address per page (Google listed the .html ones as alternates).
    GitHub Pages serves /faq from faq.html; preview with tools/serve.py."""
    def short(m):
        name, frag = m.group(1), m.group(2) or ""
        return f'href="/{"" if name == "index" else name}{frag}"'
    return re.sub(r'href="([a-z0-9-]+)\.html(#[^"]*)?"', short, html)


# Search keywords on every indexed page (the owner, 2026-12-23: "the style
# keywords for Peppi AI fashion stylist"), after the page's own.
BRAND_KEYWORDS = ["Peppi", "Peppi AI", "Peppi AI stylist", "AI fashion stylist", "AI stylist app", "AI outfit generator"]
# The styles Peppi dresses people in (its Style DNA directions, style
# inspirations and Alternative & Expressive occasions), on the pages about
# style: the home page, Style DNA, Outfit ideas and About.
STYLE_KEYWORDS = [
    "classic style", "smart casual", "business casual", "quiet luxury", "old money style", "minimalist style",
    "sport elegant", "athleisure", "streetwear", "luxury streetwear", "romantic style", "bohemian style", "boho chic",
    "edgy style", "bold style", "modern elegance", "high fashion", "model off-duty style", "timeless casual",
    "vintage style", "Y2K fashion", "retro style", "avant-garde fashion", "goth fashion", "cyberpunk techwear",
    "steampunk outfits", "festival outfits", "Burning Man outfits", "cosplay outfits", "punk style",
    "men's style", "women's style", "style inspiration",
]
STYLE_PAGES = {"index", "style-dna", "outfit-ideas", "about"}


def with_site_keywords(slug, meta):
    """The page's keywords, then Peppi's brand terms and, on the style
    pages, the styles; each once, whatever its case."""
    if not meta.get("keywords"):
        return meta
    seen, merged = set(), []
    for k in [*meta["keywords"], *BRAND_KEYWORDS, *(STYLE_KEYWORDS if slug in STYLE_PAGES else [])]:
        if k.lower() not in seen:
            seen.add(k.lower())
            merged.append(k)
    return {**meta, "keywords": merged}


APP_DESCRIPTION = ("An AI fashion stylist app: tell Peppi where you're going, when and how dressed up you want to be, "
                   "and it checks the weather and gives you three complete outfits, each with a real photo. "
                   "Style DNA learns your taste, from classic and smart casual to quiet luxury, streetwear and bohemian, "
                   "and virtual try-on shows a look on your own photo.")


def page_data(slug, body):
    """Structured data particular to a hand-written page: the app on the
    home page, the questions and answers on the FAQ page."""
    if slug == "index":
        return [{"@type": "MobileApplication", "name": "Peppi", "url": f"{SITE}/",
                 "operatingSystem": "Android, iOS", "applicationCategory": "LifestyleApplication",
                 "description": APP_DESCRIPTION, "image": f"{SITE}/assets/img/icon-512.png",
                 "keywords": ", ".join([*BRAND_KEYWORDS, *STYLE_KEYWORDS]),
                 "publisher": {"@id": f"{SITE}/#org"}}]
    if slug == "faq":
        plain = lambda t: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", t)).strip()
        pairs = re.findall(r"<summary>(.*?)</summary>\s*<div class=\"answer\">(.*?)</div>", long_only(body), re.S)
        return [{"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in pairs]}]
    return []


def structured_data(canonical, meta, extra):
    """JSON-LD for search engines: Peppi and the site on every page, the
    page itself, and what's particular to it."""
    graph = [
        {"@type": "Organization", "@id": f"{SITE}/#org", "name": "Peppi", "url": f"{SITE}/",
         "logo": f"{SITE}/assets/img/icon-512.png"},
        {"@type": "WebSite", "@id": f"{SITE}/#site", "name": "Peppi", "url": f"{SITE}/", "publisher": {"@id": f"{SITE}/#org"}},
        {"@type": "WebPage", "@id": canonical, "url": canonical, "name": meta["title"], "description": meta["description"],
         "isPartOf": {"@id": f"{SITE}/#site"}, "inLanguage": "en",
         **({"keywords": ", ".join(meta["keywords"])} if meta.get("keywords") else {})},
        *extra,
    ]
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{data}</script>'


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SRC / "assets", OUT / "assets")
    # One stylesheet: the fonts first, so they start loading with it.
    css_dir = OUT / "assets" / "css"
    fonts = (SRC / "assets" / "fonts" / "fonts.css").read_text()
    (css_dir / "site.css").write_text(fonts + "\n" + (SRC / "assets" / "css" / "site.css").read_text())
    (OUT / "assets" / "fonts" / "fonts.css").unlink()

    # Version the stylesheet and script by their content, so a browser never
    # pairs a new page with an old cached copy (GitHub Pages caches 10 minutes).
    def version(rel):
        return hashlib.sha256((OUT / rel).read_bytes()).hexdigest()[:10]
    layout = (SRC / "layout.html").read_text()
    for rel in ("assets/css/site.css", "assets/js/site.js"):
        layout = layout.replace(f'"{rel}"', f'"{rel}?v={version(rel)}"')
    # The outfit and AI photos too, by one version over all of them: their
    # file names stay the same when a photo is replaced. The script builds
    # the other sets' addresses, so it reads the version off <body>.
    photos = hashlib.sha256()
    for path in sorted([*(OUT / "assets/img/looks").glob("*.jpg"), *(OUT / "assets/img/ai").glob("*.jpg"), *(OUT / "assets/img/wardrobe").glob("*.jpg"), *(OUT / "assets/img/tryon").glob("*.jpg")]):
        photos.update(path.name.encode() + path.read_bytes())
    photos_v = photos.hexdigest()[:10]
    layout = layout.replace("{{photos_v}}", photos_v)
    # Every page: (slug, meta, body, structured data, source for its date).
    pages = []
    for page in sorted((SRC / "pages").glob("*.html")):
        raw = page.read_text()
        meta_match = re.match(r"\s*<!--(\{.*?\})-->\s*", raw, re.S)
        if not meta_match:
            raise SystemExit(f"{page.name}: missing the JSON comment at the top")
        body = raw[meta_match.end():]
        pages.append((page.stem, json.loads(meta_match.group(1)), body, page_data(page.stem, body), page))
    # The what-to-wear guides, from src/guides.json (guides.py).
    all_guides = guides.load(SRC)
    users = dict(PHOTOGRAPHERS)
    data_file = SRC / "guides.json"
    pages.append(("outfit-ideas", *guides.hub_page(all_guides), data_file))
    for g in all_guides:
        pages.append((g["slug"], *guides.guide_page(g, users), data_file))

    urls = []
    for slug, meta, body, data, source in pages:
        meta = with_site_keywords(slug, meta)
        path = "" if slug == "index" else slug
        canonical = f"{SITE}/{path}"
        html = layout
        if slug == "404":
            # GitHub Pages serves this page at any missing address, so its
            # links must not depend on the folder it appears in.
            html = html.replace("<head>\n", '<head>\n  <base href="/">\n', 1)
        for key, value in {
            "title": meta["title"],
            "description": meta["description"],
            "canonical": canonical,
            "nav": nav_html(meta.get("nav", "")),
            "body_class": meta.get("body_class", ""),
            "robots": meta.get("robots", "index, follow"),
            "credits": credits_html() if meta.get("credits") else "",
            "content": body,
            "jsonld": structured_data(canonical, meta, data),
            # Search keywords (the owner, 2026-12-23): each page's "keywords"
            # list in its JSON comment, also in its structured data. Google
            # ignores this tag; Bing and others read it. Keep them true to
            # what Peppi does.
            "keywords": (f'<meta name="keywords" content="{html_escape(", ".join(meta["keywords"]))}">'
                         if meta.get("keywords") else ""),
        }.items():
            html = html.replace("{{" + key + "}}", value)
        html = re.sub(r'(assets/img/(?:looks|ai|wardrobe|tryon)/[\w.-]+\.jpg)"', rf'\1?v={photos_v}"', html)
        (OUT / f"{slug}.html").write_text(clean_links(render(html)))
        if meta.get("robots", "").startswith("noindex"):
            continue
        urls.append((canonical, last_changed(source)))

    # Files served from the site's root as they are (search engines'
    # ownership checks, such as Bing's BingSiteAuth.xml).
    for path in sorted((SRC / "root").glob("*")):
        if path.is_file():
            shutil.copy(path, OUT / path.name)
    (OUT / "CNAME").write_text(DOMAIN + "\n")
    (OUT / ".nojekyll").write_text("")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    # The home page first, then the rest by name.
    urls.sort(key=lambda u: (u[0] != f"{SITE}/", u[0]))
    entries = "\n".join(f"  <url><loc>{u}</loc><lastmod>{day}</lastmod></url>" for u, day in urls)
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}\n</urlset>\n")
    print(f"Built {len(urls)} indexed pages into {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    build()
