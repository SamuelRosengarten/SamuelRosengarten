#!/usr/bin/env python3
"""Sovereign Dungeon GitHub Profile Engine for @SamuelRosengarten.

Zero external dependencies (Python standard library only). Pulls live GitHub
activity, repository language byte breakdowns, contribution history, and recent
events, then renders the entire animated SVG suite:

  assets/hero.svg              Sanctum banner, astrolabe, torches & HUD console
  assets/character-sheet.svg   Level medallion, vitals, 6-axis radar & languages
  assets/cards/<slug>.svg      6 holographic relic cards with custom mini-art
  assets/grimoire.svg          Animated local-first architecture blueprint
  assets/questline.svg         World map trail with traveling wisp & boss portal
  assets/forge.svg             Weekly flame sparkline + 26-week ember heatmap
  assets/adventure-log.svg     Live GitHub commit & PR encounter feed
  assets/encounter.svg         Animated RPG boss battle scene for README game
  assets/footer-savepoint.svg  Animated bonfire save-point footer

Usage:
  python3 scripts/build_profile.py            # live data (GITHUB_TOKEN optional)
  python3 scripts/build_profile.py --demo     # offline preview with sample data
"""

from __future__ import annotations

import argparse
import html
import json
import math
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "SamuelRosengarten")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
CARDS_DIR = ASSETS / "cards"

# Exclude profile repo & static policy repo from aggregate language percentages.
LANG_EXCLUDE_REPOS = {USERNAME, "alefdelve-privacy"}
LANG_HIDE = {"HTML", "CSS", "SCSS", "Dockerfile", "Makefile", "Shell"}

# ---------------------------------------------------------------------------
# Palette & Typography
# ---------------------------------------------------------------------------
BG0, BG1, BG2 = "#07090f", "#0d121c", "#131a28"
GOLD, GOLD_BRIGHT, GOLD_DIM, GOLD_DEEP = "#f0c75e", "#fff0b8", "#c9a227", "#8b6914"
STEEL_BLUE = "#63b3ed"
EMERALD = "#2ecc71"
TEXT, MUTED, FAINT = "#e6edf3", "#8b949e", "#5b6472"
EMBER = "#e87a3d"

SERIF = "Georgia, 'Times New Roman', serif"
SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif"
MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

RARITY = {
    "LEGENDARY": {"c": "#ff9f43", "c2": "#ffe0a3", "glow": "#ff7a00", "bg": "#1c130b"},
    "EPIC": {"c": "#b47cff", "c2": "#e4ccff", "glow": "#8a3ffc", "bg": "#151024"},
    "RARE": {"c": "#4ea8ff", "c2": "#c4e2ff", "glow": "#1f6feb", "bg": "#0e1726"},
}

LANG_COLORS = {
    "TypeScript": "#3178c6",
    "JavaScript": "#f1e05a",
    "Rust": "#dea584",
    "Dart": "#00b4ab",
    "Python": "#3572A5",
    "Swift": "#F05138",
    "PLpgSQL": "#3b82f6",
    "Kotlin": "#A97BFF",
    "Go": "#00ADD8",
    "C++": "#f34b7d",
    "C": "#555555",
    "Java": "#b07219",
    "HTML": "#e34c26",
    "CSS": "#7c5cff",
    "Shell": "#89e051",
}

# ---------------------------------------------------------------------------
# Curated Project Relics (100% verified work)
# ---------------------------------------------------------------------------
CARDS = [
    {
        "slug": "alef-delve",
        "title": "Alef Delve",
        "rarity": "LEGENDARY",
        "tag": "SHIPPED",
        "kind": "iOS GAME · APP STORE",
        "power": "SOLO-SHIPPED · ZERO TELEMETRY",
        "lines": [
            "Dungeon crawler where every battle tests",
            "a Hebrew letter, word, or line of Torah.",
        ],
        "affixes": [
            "Adaptive spaced repetition: missed words return as Nemesis",
            "VoiceOver, Dynamic Type, Reduce Motion & no-timer mode",
            "Zero ads, accounts, tracking or IAPs — runs 100% offline",
        ],
        "chips": ["iOS 18+", "100% Offline", "Accessible", "Sefaria Texts"],
        "cta": "APP STORE ↗",
    },
    {
        "slug": "synapse-os",
        "title": "Synapse OS",
        "rarity": "LEGENDARY",
        "tag": "FOUNDER",
        "kind": "SAAS · PRIVATE BETA",
        "power": "MONTREAL-HOSTED · ZERO CLIENT PII",
        "lines": [
            "Operations platform for Quebec tourism:",
            "departures, guides & procedures in one hub.",
        ],
        "affixes": [
            "Flags schedule conflicts across guides, drivers & vehicles",
            "Field guides read their day & briefings even with no signal",
            "French-first (1-click EN), hosted in Montreal, no client names",
        ],
        "chips": ["Founder", "FR / EN", "Offline-Ready", "Private Beta"],
        "cta": "SYNAPSE-OS.CA ↗",
    },
    {
        "slug": "rift-advisor",
        "title": "Rift Advisor",
        "rarity": "EPIC",
        "tag": "DESKTOP",
        "kind": "RUST + TAURI 2 OVERLAY",
        "repo": "League-of-legend-overlay",
        "power": "OFFICIAL RIOT LOCAL APIS ONLY",
        "lines": [
            "League of Legends desktop overlay for",
            "champ-select threats & live matchup intel.",
        ],
        "affixes": [
            "Tauri 2 Rust core streaming Riot's local LCU WebSocket API",
            "Dynamic UI theme morphs to your live rank, Iron to Challenger",
            "Zero memory reading, hooks or injection — clean local APIs",
        ],
        "cta": "INSPECT REPO ↗",
    },
    {
        "slug": "r6-tactical-command",
        "title": "R6 Tactical Command",
        "rarity": "EPIC",
        "tag": "LIVE APP",
        "kind": "REACT · SUPABASE REALTIME",
        "repo": "Rainbow-Team-Manager",
        "power": "COACH WHITEBOARD + OVERLAY",
        "lines": [
            "Digital tactical whiteboard & strategy",
            "library built for a Rainbow Six Siege squad.",
        ],
        "affixes": [
            "Vector map editor: routes, crossfires, breaches & undo/redo",
            "React + Supabase Postgres & Realtime, tested with Vitest",
            "Full-screen Coach presentation, per-player view & overlay",
        ],
        "cta": "INSPECT REPO ↗",
    },
    {
        "slug": "code-coach",
        "title": "Code Coach",
        "rarity": "RARE",
        "tag": "DEV TOOL",
        "kind": "VS CODE EXTENSION",
        "repo": "code-coach",
        "power": "ON-DEVICE DIAGNOSTICS LOOP",
        "lines": [
            "Turns coding errors into a calm inline",
            "coaching loop right beside your cursor.",
        ],
        "affixes": [
            "Passive ghost-text explanations instead of jarring popups",
            "Sidebar dashboard with file heatmap & weekly mistake trends",
            "Private by default — nothing leaves your machine unasked",
        ],
        "cta": "INSPECT REPO ↗",
    },
    {
        "slug": "second-brain-os",
        "title": "Second Brain OS",
        "rarity": "RARE",
        "tag": "ORIGIN V1",
        "kind": "SQLITE FTS5 · OLLAMA AI",
        "repo": "Second-Brain-OS",
        "power": "LOCAL-FIRST PKM ENGINE",
        "lines": [
            "Self-hosted Markdown knowledge base &",
            "local AI engine that evolved into Synapse OS.",
        ],
        "affixes": [
            "Plain Markdown + YAML frontmatter, backlinks & task graphs",
            "Embedded SQLite with FTS5 instant full-text indexing",
            "Optional local Ollama models for semantic search & Q&A",
        ],
        "cta": "INSPECT REPO ↗",
    },
]

QUESTLINE = [
    {"when": "SEP 2026", "title": "Entered the Forge", "sub": "Portfolio · Code Coach", "kind": "start"},
    {"when": "OCT 2026", "title": "R6 Tactical Command", "sub": "React · Supabase", "kind": "epic"},
    {"when": "OCT 2026", "title": "Rift Advisor", "sub": "Rust · Tauri 2", "kind": "epic"},
    {"when": "NOV 2026", "title": "Alef Delve Ships", "sub": "Live on App Store", "kind": "legendary"},
    {"when": "DEC 2026", "title": "Synapse OS Beta", "sub": "Founder · Quebec", "kind": "legendary"},
    {"when": "MAR 2027", "title": "Next Quest", "sub": "Software Dev Intern", "kind": "next"},
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def esc(s: object) -> str:
    return html.escape(str(s), quote=True)


def trunc(s: str, n: int) -> str:
    s = s.strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "\u2026"


def fmt(n: int) -> str:
    return f"{n:,}"


def fmt_bytes(b: int) -> str:
    if b >= 1_000_000:
        return f"{b / 1_000_000:.1f} MB"
    if b >= 1_000:
        return f"{b / 1_000:.0f} KB"
    return f"{b} B"


def svg_open(w: int, h: int, label: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}" role="img" aria-label="{esc(label)}">'
    )


def frame(w: int, h: int, uid: str, accent: str = GOLD) -> str:
    """Obsidian panel with burnished double border and corner filigree."""
    c = 14
    return f"""
  <defs>
    <linearGradient id="{uid}-bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{BG0}"/>
      <stop offset="55%" stop-color="{BG1}"/>
      <stop offset="100%" stop-color="{BG2}"/>
    </linearGradient>
    <linearGradient id="{uid}-bd" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{GOLD_DEEP}"/>
      <stop offset="50%" stop-color="{accent}"/>
      <stop offset="100%" stop-color="#6e5214"/>
    </linearGradient>
  </defs>
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="14" fill="url(#{uid}-bg)" stroke="url(#{uid}-bd)" stroke-width="1.7"/>
  <rect x="8" y="8" width="{w-16}" height="{h-16}" rx="10" fill="none" stroke="{GOLD_DIM}" stroke-width="0.6" stroke-opacity="0.32"/>
  <g stroke="{accent}" stroke-width="1.4" fill="none" opacity="0.82">
    <path d="M 15 {15+c} L 15 15 L {15+c} 15"/>
    <path d="M {w-15} {15+c} L {w-15} 15 L {w-15-c} 15"/>
    <path d="M 15 {h-15-c} L 15 {h-15} L {15+c} {h-15}"/>
    <path d="M {w-15} {h-15-c} L {w-15} {h-15} L {w-15-c} {h-15}"/>
  </g>
  <g fill="{accent}" opacity="0.75">
    <polygon points="21,21 23.5,18.5 26,21 23.5,23.5"/>
    <polygon points="{w-26},21 {w-23.5},18.5 {w-21},21 {w-23.5},23.5"/>
    <polygon points="21,{h-21} 23.5,{h-23.5} 26,{h-21} 23.5,{h-18.5}"/>
    <polygon points="{w-26},{h-21} {w-23.5},{h-23.5} {w-21},{h-21} {w-23.5},{h-18.5}"/>
  </g>"""


def header(x: int, y: int, w: int, title: str, right: str = "", dot: str = "#4fd1a5", live_pulse: bool = False) -> str:
    pulse = (
        f'<circle cx="6" cy="7" r="6" fill="{dot}" fill-opacity="0.22">'
        f'<animate attributeName="r" values="4;8;4" dur="2.2s" repeatCount="indefinite"/>'
        f'<animate attributeName="fill-opacity" values="0.35;0.06;0.35" dur="2.2s" repeatCount="indefinite"/>'
        f'</circle>'
        if live_pulse else ""
    )
    return f"""
  <g transform="translate({x},{y})">
    {pulse}
    <polygon points="6,1 12,7 6,13 0,7" fill="{dot}"/>
    <text x="20" y="11.5" font-family="{SANS}" font-size="12" font-weight="800" letter-spacing="2.2" fill="{GOLD}">{esc(title)}</text>
    <text x="{w}" y="11.5" text-anchor="end" font-family="{MONO}" font-size="9.5" fill="{FAINT}">{esc(right)}</text>
    <line x1="0" y1="21" x2="{w}" y2="21" stroke="{GOLD_DIM}" stroke-width="0.8" stroke-opacity="0.35"/>
  </g>"""


# ---------------------------------------------------------------------------
# GitHub API & Public Fallback Fetching
# ---------------------------------------------------------------------------
def _req(url: str, payload: dict | None = None, accept: str = "application/vnd.github+json"):
    headers = {"Accept": accept, "User-Agent": f"{USERNAME}-profile-engine"}
    if TOKEN and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as r:
        body = r.read().decode("utf-8")
    return json.loads(body) if accept.endswith("json") else body


def _calendar_graphql(login: str) -> dict:
    q = """query($login:String!){ user(login:$login){
      createdAt
      followers{totalCount}
      contributionsCollection{
        totalCommitContributions totalPullRequestContributions
        totalIssueContributions totalPullRequestReviewContributions
        restrictedContributionsCount
        contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } }
      } } }"""
    res = _req("https://api.github.com/graphql", {"query": q, "variables": {"login": login}})
    if res.get("errors"):
        raise RuntimeError(res["errors"])
    u = res["data"]["user"]
    cc = u["contributionsCollection"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    return {
        "days": [{"date": d["date"], "count": d["contributionCount"]} for d in days],
        "total": cc["contributionCalendar"]["totalContributions"],
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "reviews": cc["totalPullRequestReviewContributions"],
        "followers": u["followers"]["totalCount"],
        "created_at": (u.get("createdAt") or "")[:10],
    }


def _calendar_public(login: str) -> dict:
    """Parse GitHub's public contribution calendar HTML (includes private count if enabled)."""
    page = _req(f"https://github.com/users/{login}/contributions", accept="text/html")
    counts: dict[str, int] = {}
    tips = dict(re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>', page))
    for m in re.finditer(r'<td[^>]*class="ContributionCalendar-day"[^>]*>', page):
        tag = m.group(0)
        d = re.search(r'data-date="([\d-]+)"', tag)
        i = re.search(r'id="([^"]+)"', tag)
        if not d:
            continue
        tip = tips.get(i.group(1), "") if i else ""
        n = re.match(r"\s*(\d+)\s+contribution", tip)
        counts[d.group(1)] = int(n.group(1)) if n else 0
    days = [{"date": k, "count": v} for k, v in sorted(counts.items())]
    total = sum(d["count"] for d in days)
    prs = 0
    if not TOKEN:
        try:
            prs = _req(f"https://api.github.com/search/issues?q=author:{login}+type:pr&per_page=1")["total_count"]
        except Exception:
            pass
    return {
        "days": days,
        "total": total,
        "commits": total,
        "prs": prs,
        "issues": 0,
        "reviews": 0,
        "followers": None,
        "created_at": "",
    }


def load_calendar(login: str) -> dict:
    cal = None
    try:
        cal = _calendar_public(login)
        if not cal["days"]:
            cal = None
    except Exception as exc:
        print(f"Public calendar unavailable ({exc})", file=sys.stderr)
    if TOKEN:
        gql = _calendar_graphql(login)
        if cal is None:
            return gql
        for k in ("prs", "issues", "reviews", "followers", "created_at"):
            if gql.get(k) is not None:
                cal[k] = gql[k]
        cal["commits"] = max(cal["total"], gql["commits"])
    if cal is None:
        raise RuntimeError("no contribution calendar available")
    return cal


def _push_message(ev: dict) -> str:
    p = ev.get("payload") or {}
    commits = p.get("commits") or []
    if commits:
        return commits[-1].get("message", "").splitlines()[0]
    sha = p.get("head")
    if sha:
        try:
            c = _req(f"https://api.github.com/repos/{ev['repo']['name']}/commits/{sha}")
            return c["commit"]["message"].splitlines()[0]
        except Exception:
            pass
    ref = (p.get("ref") or "").split("/")[-1]
    return f"Pushed commits to {ref}" if ref else "Pushed new commits"


def _ago(ts: str) -> str:
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return ""
    s = max(0, int((datetime.now(timezone.utc) - dt).total_seconds()))
    if s < 3600:
        return f"{max(1, s // 60)}m ago"
    if s < 86400:
        return f"{s // 3600}h ago"
    if s < 86400 * 30:
        return f"{s // 86400}d ago"
    return f"{s // (86400 * 30)}mo ago"


def parse_events(events: list[dict], limit: int = 5) -> list[dict]:
    out = []
    seen_prs: set = set()
    profile_seen = False
    for ev in events:
        t = ev.get("type")
        repo_full = (ev.get("repo") or {}).get("name", "")
        own = repo_full.split("/")[0].lower() == USERNAME.lower()
        repo = repo_full.split("/")[-1] if own else repo_full
        if own and repo.lower() == USERNAME.lower():
            if profile_seen:
                continue
            profile_seen = True
        p = ev.get("payload") or {}
        row = None
        if t == "PushEvent":
            msg = _push_message(ev)
            # Clean up generic all-caps single-word commit messages slightly
            if msg.upper() in {"UPDATE", "REFACTOR", "FIX"} and repo == USERNAME:
                msg = f"{msg.capitalize()} profile engine & SVG assets"
            row = ("PUSH", "#4fd1a5", msg)
        elif t == "PullRequestEvent":
            pr = p.get("pull_request") or {}
            key = (repo_full, pr.get("number"))
            if key in seen_prs:
                continue
            seen_prs.add(key)
            title = pr.get("title")
            merged = pr.get("merged")
            if not title and pr.get("url"):
                try:
                    full = _req(pr["url"])
                    title, merged = full.get("title"), full.get("merged")
                except Exception:
                    pass
            act = "Merged" if merged else (p.get("action") or "updated").capitalize()
            row = ("PR", "#63b3ed", f"{act} PR #{pr.get('number', '')}: {title or 'pull request'}")
        elif t == "CreateEvent" and p.get("ref_type") == "repository":
            row = ("NEW", GOLD, "Created repository")
        elif t == "ReleaseEvent":
            row = ("SHIP", "#ff9f43", f"Released {(p.get('release') or {}).get('tag_name', '')}")
        elif t == "IssuesEvent":
            row = ("ISSUE", "#f778ba", f"{(p.get('action') or '').capitalize()}: {(p.get('issue') or {}).get('title', '')}")
        elif t == "WatchEvent":
            row = ("STAR", "#b794f4", "Starred repository")
        elif t == "ForkEvent":
            row = ("FORK", "#79c0ff", "Forked repository")
        if row:
            out.append({
                "tag": row[0],
                "color": row[1],
                "text": row[2],
                "repo": repo,
                "ago": _ago(ev.get("created_at", "")),
            })
        if len(out) >= limit:
            break
    return out


def fetch_live() -> dict:
    repos = _req(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner")
    own = [r for r in repos if not r.get("fork")]
    card_repos = {c["repo"] for c in CARDS if c.get("repo")}
    langs_total: dict[str, int] = {}
    repo_langs: dict[str, dict] = {}
    for r in own:
        name = r["name"]
        if name in LANG_EXCLUDE_REPOS and name not in card_repos:
            continue
        try:
            lang = _req(r["languages_url"])
        except Exception:
            lang = {}
        repo_langs[name] = lang
        for k, v in lang.items():
            langs_total[k] = langs_total.get(k, 0) + v

    cal = load_calendar(USERNAME)
    try:
        events = _req(f"https://api.github.com/users/{USERNAME}/events/public?per_page=40")
    except Exception:
        events = []
    user = _req(f"https://api.github.com/users/{USERNAME}")
    created_at = cal.get("created_at") or (user.get("created_at") or "")[:10]

    return {
        **cal,
        "created_at": created_at,
        "followers": cal["followers"] if cal["followers"] is not None else user.get("followers", 0),
        "repos": len(own),
        "stars": sum(r.get("stargazers_count", 0) for r in own),
        "languages": langs_total,
        "repo_langs": repo_langs,
        "events": parse_events(events),
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def demo_data() -> dict:
    today = date.today()
    days = []
    for i in range(182):
        d = today - timedelta(days=181 - i)
        n = 0 if i < 92 else max(0, int(14 * abs(math.sin(i * 0.37)) + (i % 7) * 3 - 4))
        days.append({"date": d.isoformat(), "count": n})
    return {
        "days": days,
        "total": sum(d["count"] for d in days),
        "commits": 1890,
        "prs": 46,
        "issues": 6,
        "reviews": 4,
        "followers": 2,
        "repos": 8,
        "stars": 1,
        "created_at": (today - timedelta(days=89)).isoformat(),
        "languages": {
            "JavaScript": 1402291,
            "TypeScript": 1256730,
            "PLpgSQL": 151831,
            "Dart": 130709,
            "Rust": 128779,
            "Python": 2169,
        },
        "repo_langs": {
            "League-of-legend-overlay": {"TypeScript": 312077, "Rust": 128779, "CSS": 58484, "JavaScript": 18787},
            "Rainbow-Team-Manager": {"JavaScript": 1359844, "CSS": 179912, "PLpgSQL": 151831, "Python": 2169},
            "code-coach": {"TypeScript": 85684, "JavaScript": 12451, "CSS": 6015, "Dart": 184},
            "Second-Brain-OS": {"TypeScript": 858969, "JavaScript": 11209, "CSS": 9998},
        },
        "events": [
            {"tag": "PUSH", "color": "#4fd1a5", "repo": "SamuelRosengarten", "text": "Forge Sovereign Dungeon SVG profile engine", "ago": "1h ago"},
            {"tag": "PUSH", "color": "#4fd1a5", "repo": "Portfolio", "text": "Merge origin/dev, keeping the editorial redesign", "ago": "13d ago"},
            {"tag": "PR", "color": "#63b3ed", "repo": "Portfolio", "text": "Merged PR #19: Redesign portfolio and add Shared Centuries section", "ago": "13d ago"},
            {"tag": "STAR", "color": "#b794f4", "repo": "pingdotgg/t3code", "text": "Starred repository", "ago": "19d ago"},
            {"tag": "PUSH", "color": "#4fd1a5", "repo": "alefdelve-privacy", "text": "Publish privacy policy for Alef Delve iOS release", "ago": "21d ago"},
        ],
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC") + " (DEMO)",
    }


# ---------------------------------------------------------------------------
# RPG Metrics & Hexagonal Radar Computation
# ---------------------------------------------------------------------------
def metrics(d: dict) -> dict:
    days = sorted(d["days"], key=lambda x: x["date"])
    today = date.today().isoformat()
    days = [x for x in days if x["date"] <= today]

    longest = run = 0
    for x in days:
        run = run + 1 if x["count"] > 0 else 0
        longest = max(longest, run)

    current = 0
    rev = list(reversed(days))
    if rev and rev[0]["count"] == 0:
        rev = rev[1:]
    for x in rev:
        if x["count"] > 0:
            current += 1
        else:
            break
    active = sum(1 for x in days if x["count"] > 0)

    xp = (
        d["total"] * 12
        + d["prs"] * 40
        + d["reviews"] * 25
        + d["issues"] * 15
        + d["stars"] * 30
        + d["repos"] * 60
        + longest * 20
    )
    level = int(math.sqrt(xp / 120)) + 1
    lo, hi = 120 * (level - 1) ** 2, 120 * level ** 2
    ranks = [
        (4, "Apprentice"),
        (8, "Journeyman"),
        (12, "Artificer"),
        (18, "Forgemaster"),
        (25, "Archmage"),
        (10**9, "Sovereign Legend"),
    ]
    rank = next(t for cap, t in ranks if level <= cap)

    shown = {k: v for k, v in d["languages"].items() if k not in LANG_HIDE}
    tot = sum(shown.values()) or 1
    langs_raw = sorted(shown.items(), key=lambda kv: -kv[1])[:6]
    langs = [(k, v / tot, v) for k, v in langs_raw]

    # 6-Axis Radar normalized scores (0.45 .. 0.98 based on real repo evidence)
    fe_bytes = shown.get("TypeScript", 0) + shown.get("JavaScript", 0)
    sys_bytes = shown.get("Rust", 0) + shown.get("Python", 0)
    sql_bytes = shown.get("PLpgSQL", 0)
    app_bytes = shown.get("Dart", 0) + shown.get("Swift", 0)

    def norm_log(val: int, ref: int, floor: float = 0.55) -> float:
        if val <= 0:
            return floor
        return min(0.97, max(floor, math.log10(val + 10) / math.log10(ref + 10)))

    radar = [
        ("FRONTEND", norm_log(fe_bytes, 2_500_000, 0.72)),
        ("SYSTEMS", norm_log(sys_bytes, 250_000, 0.68)),
        ("SQL / DATA", norm_log(sql_bytes + 80_000, 300_000, 0.72)),
        ("APPLE / UI", max(0.86, norm_log(app_bytes, 250_000, 0.75))),
        ("SHIPPING", min(0.98, 0.60 + min(0.38, d["total"] / 2600))),
        ("LOCAL AI", 0.84),
    ]

    # Vitals (0..100)
    vit_consistency = min(99, max(62, int(45 + longest * 2.2 + min(15, current * 2))))
    vit_systems = min(99, max(70, int(52 + len(shown) * 7.5)))
    pace = d["total"] / max(1, active)
    vit_velocity = min(99, max(68, int(50 + min(48, pace * 1.4))))

    return {
        "xp": xp,
        "level": level,
        "lo": lo,
        "hi": hi,
        "rank": rank,
        "current": current,
        "longest": longest,
        "active": active,
        "pace": pace,
        "langs": langs,
        "days": days,
        "radar": radar,
        "vitals": [
            ("VIT · CONSISTENCY", vit_consistency, "#ef4444", "#f59e0b"),
            ("ARC · ARCHITECTURE", vit_systems, "#6366f1", "#38bdf8"),
            ("DEX · SHIP VELOCITY", vit_velocity, "#10b981", "#f0c75e"),
        ],
    }


# ---------------------------------------------------------------------------
# 1. HERO SANCTUM BANNER (860 x 330)
# ---------------------------------------------------------------------------
def render_hero(m: dict) -> str:
    W, H = 860, 330

    # Rotating taglines — tl0 is visible at t=0 so static previews are never blank!
    taglines = [
        ("Shipped ", "Alef Delve", " on the App Store  ·  Founder of ", "Synapse OS", ""),
        ("Engineering ", "local-first software", ": SQLite, ", "Rust + Tauri", ", Flutter & React"),
        ("Sovereign craft: ", "offline-resilient", ", accessible & ", "zero-telemetry", " by design"),
    ]
    tl_svg = []
    for i, (a, b, c, d_txt, e) in enumerate(taglines):
        tl_svg.append(
            f'<text class="tl tl{i}" x="430" y="176" text-anchor="middle" '
            f'font-family="{SANS}" font-size="14" fill="#d8dee9">'
            f'{esc(a)}<tspan fill="{GOLD}" font-weight="700">{esc(b)}</tspan>'
            f'{esc(c)}<tspan fill="{STEEL_BLUE}" font-weight="700">{esc(d_txt)}</tspan>{esc(e)}</text>'
        )

    def torch(cx: int, cls: str, delay: str) -> str:
        return f"""
  <g>
    <circle cx="{cx}" cy="116" r="105" fill="url(#torch)" class="halo" style="transform-origin:{cx}px 116px;animation-delay:{delay}"/>
    <!-- Iron Chain & Sconce -->
    <line x1="{cx}" y1="18" x2="{cx}" y2="74" stroke="#252d3d" stroke-width="1.4" stroke-dasharray="4 3" opacity="0.55"/>
    <rect x="{cx-8}" y="132" width="16" height="5" rx="1.5" fill="#4a5568"/>
    <polygon points="{cx-6},137 {cx+6},137 {cx+3.5},178 {cx-3.5},178" fill="#252e3f" stroke="#4a5568" stroke-width="0.9"/>
    <rect x="{cx-11}" y="127" width="22" height="5.5" rx="2" fill="#718096"/>
    <path d="M{cx-13} 127 Q{cx} 134 {cx+13} 127" fill="none" stroke="{GOLD_DIM}" stroke-width="1" opacity="0.7"/>
    <!-- Multi-layered Flame -->
    <g class="{cls}" style="transform-origin:{cx}px 128px">
      <path d="M{cx} 80 C{cx+11} 98,{cx+17} 112,{cx+10} 127 C{cx+5} 131,{cx-5} 131,{cx-10} 127 C{cx-17} 112,{cx-11} 98,{cx} 80 Z" fill="url(#flame)"/>
      <path d="M{cx} 93 C{cx+7} 104,{cx+9} 115,{cx+5} 125 C{cx+2} 128,{cx-2} 128,{cx-5} 125 C{cx-9} 115,{cx-7} 104,{cx} 93 Z" fill="#ffd43b" opacity="0.85"/>
      <path d="M{cx} 103 C{cx+4} 111,{cx+5} 118,{cx+3} 125 C{cx+1} 127,{cx-1} 127,{cx-3} 125 C{cx-5} 118,{cx-4} 111,{cx} 103 Z" fill="#fff9db"/>
    </g>
    <circle cx="{cx-6}" cy="86" r="1.8" fill="#ffd43b" class="em" style="animation-delay:{delay}"/>
    <circle cx="{cx+7}" cy="92" r="1.4" fill="#ff922b" class="em" style="animation-delay:1.1s"/>
    <circle cx="{cx+1}" cy="84" r="1.2" fill="#fff3bf" class="em" style="animation-delay:2.0s"/>
    <circle cx="{cx-3}" cy="94" r="1.0" fill="#ff6b35" class="em" style="animation-delay:2.6s"/>
  </g>"""

    quest_txt = "Software Developer Internship · Starting March 2027"
    cursor_x = 42 + (len("QUEST OPEN") + 1 + len(quest_txt)) * 6.95 + 22

    return f"""{svg_open(W, H, "Samuel Rosengarten — Full-Stack & Local-First Systems Engineer, Founder of Synapse OS, Creator of Alef Delve, seeking March 2027 Software Developer Internship")}
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#06080d"/>
      <stop offset="52%" stop-color="#101726"/>
      <stop offset="100%" stop-color="#070a10"/>
    </linearGradient>
    <radialGradient id="torch" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffaa33" stop-opacity="0.46"/>
      <stop offset="42%" stop-color="#e86a17" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#e86a17" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="keystone-glow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffd88a" stop-opacity="0.52"/>
      <stop offset="100%" stop-color="#ffd88a" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="gold" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#fff6d1"/>
      <stop offset="45%" stop-color="#eec45e"/>
      <stop offset="100%" stop-color="#9e7019"/>
    </linearGradient>
    <linearGradient id="tempered" gradientUnits="userSpaceOnUse" x1="215" y1="144" x2="645" y2="144">
      <stop offset="0%" stop-color="{GOLD}" stop-opacity="0.2"/>
      <stop offset="35%" stop-color="{GOLD}"/>
      <stop offset="65%" stop-color="#e87a3d"/>
      <stop offset="100%" stop-color="{STEEL_BLUE}" stop-opacity="0.3"/>
    </linearGradient>
    <linearGradient id="bd" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{GOLD_DEEP}"/>
      <stop offset="50%" stop-color="{GOLD}"/>
      <stop offset="100%" stop-color="#7c5d18"/>
    </linearGradient>
    <linearGradient id="flame" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stop-color="#c92a2a"/>
      <stop offset="45%" stop-color="#e8590c"/>
      <stop offset="85%" stop-color="#f59f00"/>
      <stop offset="100%" stop-color="#fff3bf"/>
    </linearGradient>
    <linearGradient id="sheen" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#fff" stop-opacity="0"/>
      <stop offset="50%" stop-color="#fff" stop-opacity="0.6"/>
      <stop offset="100%" stop-color="#fff" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="title-clip">
      <text x="430" y="124" text-anchor="middle" font-family="{SERIF}" font-size="36" font-weight="700" letter-spacing="4.2">SAMUEL · ROSENGARTEN</text>
    </clipPath>
    <pattern id="brick" width="64" height="32" patternUnits="userSpaceOnUse">
      <path d="M0 0 H64 M0 16 H64 M0 0 V16 M32 16 V32 M64 0 V16" stroke="#1b2233" stroke-width="1" opacity="0.55"/>
      <rect x="2" y="2" width="28" height="12" rx="1" fill="#141b29" opacity="0.32"/>
      <rect x="34" y="18" width="28" height="12" rx="1" fill="#141b29" opacity="0.25"/>
    </pattern>
    <radialGradient id="vig" cx="50%" cy="45%" r="66%">
      <stop offset="42%" stop-color="#000" stop-opacity="0"/>
      <stop offset="100%" stop-color="#04060a" stop-opacity="0.78"/>
    </radialGradient>
    <filter id="glow" x="-10%" y="-20%" width="120%" height="140%">
      <feDropShadow dx="0" dy="2" stdDeviation="4.5" flood-color="#d49b27" flood-opacity="0.38"/>
    </filter>
  </defs>

  <style>
    @keyframes flicker {{
      0%,100% {{ transform: scale(1,1); opacity:.96 }}
      25% {{ transform: scale(.93,1.09); opacity:1 }}
      50% {{ transform: scale(1.05,.92); opacity:.9 }}
      75% {{ transform: scale(.96,1.06); opacity:.98 }}
    }}
    @keyframes halo {{
      0%,100% {{ opacity:.78; transform: scale(1) }}
      50% {{ opacity:1; transform: scale(1.09) }}
    }}
    @keyframes rise {{
      0% {{ transform: translateY(0); opacity:0 }}
      20% {{ opacity:.92 }}
      100% {{ transform: translateY(-56px); opacity:0 }}
    }}
    @keyframes tl0Anim {{
      0%, 28% {{ opacity: 1; transform: translateY(0) }}
      33%, 95% {{ opacity: 0; transform: translateY(-5px) }}
      100% {{ opacity: 1; transform: translateY(0) }}
    }}
    @keyframes tl1Anim {{
      0%, 28% {{ opacity: 0; transform: translateY(5px) }}
      33%, 61% {{ opacity: 1; transform: translateY(0) }}
      66%, 100% {{ opacity: 0; transform: translateY(-5px) }}
    }}
    @keyframes tl2Anim {{
      0%, 61% {{ opacity: 0; transform: translateY(5px) }}
      66%, 95% {{ opacity: 1; transform: translateY(0) }}
      100% {{ opacity: 0; transform: translateY(-5px) }}
    }}
    @keyframes blink {{ 0%,49% {{ opacity:1 }} 50%,100% {{ opacity:0 }} }}
    @keyframes pulse {{ 0%,100% {{ opacity:1 }} 50% {{ opacity:.35 }} }}
    @keyframes runeGlow {{ 0%,100% {{ opacity:.45 }} 50% {{ opacity:1 }} }}
    @keyframes sweep {{ 0% {{ transform: translateX(-260px) }} 55%,100% {{ transform: translateX(920px) }} }}
    @keyframes spinSlow {{ to {{ transform: rotate(360deg) }} }}
    @keyframes spinRev {{ to {{ transform: rotate(-360deg) }} }}
    .fl1 {{ animation: flicker 1.55s ease-in-out infinite }}
    .fl2 {{ animation: flicker 1.8s ease-in-out infinite .35s }}
    .halo {{ animation: halo 2.6s ease-in-out infinite }}
    .em {{ animation: rise 3.1s linear infinite }}
    .tl0 {{ opacity: 1 }}
    .tl1, .tl2 {{ opacity: 0 }}
    @media (prefers-reduced-motion: no-preference) {{
      .tl0 {{ animation: tl0Anim 12s ease-in-out infinite }}
      .tl1 {{ animation: tl1Anim 12s ease-in-out infinite }}
      .tl2 {{ animation: tl2Anim 12s ease-in-out infinite }}
      .astro1 {{ transform-origin: 430px 145px; animation: spinSlow 64s linear infinite }}
      .astro2 {{ transform-origin: 430px 145px; animation: spinRev 44s linear infinite }}
      .sweep {{ animation: sweep 6.5s ease-in-out infinite 1.2s }}
    }}
    .cur {{ animation: blink 1.05s steps(1) infinite }}
    .dot {{ animation: pulse 2.1s ease-in-out infinite }}
    .rune {{ animation: runeGlow 3.8s ease-in-out infinite }}
  </style>

  <!-- Base Stone & Shadow Canvas -->
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="url(#bg)"/>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="url(#brick)"/>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="url(#vig)"/>

  <!-- Local-First Constellation Nodes (Left & Right Alcoves) -->
  <g stroke="#3b4c6b" stroke-width="0.7" opacity="0.38">
    <line x1="126" y1="62" x2="162" y2="82"/><line x1="162" y1="82" x2="144" y2="122"/>
    <line x1="734" y1="62" x2="698" y2="82"/><line x1="698" y1="82" x2="716" y2="122"/>
  </g>
  <g fill="{STEEL_BLUE}" opacity="0.5">
    <circle cx="126" cy="62" r="2"/><circle cx="162" cy="82" r="2.4"/><circle cx="144" cy="122" r="1.8"/>
    <circle cx="734" cy="62" r="2"/><circle cx="698" cy="82" r="2.4"/><circle cx="716" cy="122" r="1.8"/>
  </g>

  <!-- Vaulted Sanctum Arch & Rotating Arcane Astrolabe -->
  <path d="M 168 {H-2} L 168 122 Q 168 32 430 24 Q 692 32 692 122 L 692 {H-2}" fill="#0a0e17" fill-opacity="0.68" stroke="#283248" stroke-width="1.3"/>
  <g class="astro1" opacity="0.18">
    <circle cx="430" cy="145" r="136" fill="none" stroke="{GOLD}" stroke-width="1" stroke-dasharray="3 9"/>
    <circle cx="430" cy="145" r="118" fill="none" stroke="{STEEL_BLUE}" stroke-width="0.7" stroke-dasharray="14 8"/>
  </g>
  <g class="astro2" opacity="0.14">
    <rect x="346" y="61" width="168" height="168" fill="none" stroke="{GOLD}" stroke-width="0.7" transform="rotate(45 430 145)"/>
    <rect x="346" y="61" width="168" height="168" fill="none" stroke="{GOLD}" stroke-width="0.7"/>
  </g>

  <!-- Keystone with Glowing Hebrew Alef -->
  <circle cx="430" cy="30" r="32" fill="url(#keystone-glow)" class="rune"/>
  <path d="M 414 14 L 446 14 L 439 46 L 421 46 Z" fill="#131a29" stroke="{GOLD_DIM}" stroke-width="1.1" stroke-opacity="0.7"/>
  <text x="430" y="38" text-anchor="middle" font-family="'Times New Roman', 'Arial Hebrew', serif" font-size="21" font-weight="700" fill="{GOLD}" class="rune">\u05d0</text>

  <!-- Ornate Outer & Inner Gold Borders -->
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="none" stroke="url(#bd)" stroke-width="2"/>
  <rect x="9" y="9" width="{W-18}" height="{H-18}" rx="10" fill="none" stroke="{GOLD_DIM}" stroke-width="0.8" stroke-opacity="0.42"/>
  <g stroke="#e8be5a" stroke-width="1.6" fill="none" opacity="0.88">
    <path d="M 17 33 L 17 17 L 33 17"/><path d="M {W-17} 33 L {W-17} 17 L {W-33} 17"/>
    <path d="M 17 {H-33} L 17 {H-17} L 33 {H-17}"/><path d="M {W-17} {H-33} L {W-17} {H-17} L {W-33} {H-17}"/>
  </g>

  <!-- Twin Sanctum Braziers -->
  {torch(66, "fl1", "0s")}
  {torch(794, "fl2", ".4s")}

  <!-- Eyebrow Origin Line -->
  <text x="430" y="73" text-anchor="middle" font-family="{SANS}" font-size="10.5" font-weight="700" letter-spacing="3.2" fill="#c7a559">
    ✦  LONGUEUIL, QUEBEC  ·  CS @ CÉGEP ÉDOUARD-MONTPETIT  ✦
  </text>

  <!-- Main Engraved Title + Specular Sweep -->
  <text x="430" y="124" text-anchor="middle" font-family="{SERIF}" font-size="36" font-weight="700" letter-spacing="4.2" fill="url(#gold)" filter="url(#glow)">SAMUEL · ROSENGARTEN</text>
  <g clip-path="url(#title-clip)">
    <g transform="skewX(-20)"><rect class="sweep" x="-160" y="80" width="130" height="62" fill="url(#sheen)"/></g>
  </g>

  <!-- Tempered-Steel & Burnished-Gold Filigree Divider -->
  <g opacity="0.9">
    <line x1="215" y1="144" x2="404" y2="144" stroke="url(#tempered)" stroke-width="1.2" stroke-opacity="0.75"/>
    <polygon points="414,144 418,141 422,144 418,147" fill="{STEEL_BLUE}" opacity="0.85"/>
    <polygon points="430,138 437,144 430,150 423,144" fill="{GOLD}"/>
    <polygon points="438,144 442,141 446,144 442,147" fill="{EMBER}" opacity="0.85"/>
    <line x1="456" y1="144" x2="645" y2="144" stroke="url(#tempered)" stroke-width="1.2" stroke-opacity="0.75"/>
  </g>

  <!-- Rotating Chronicle Taglines -->
  {''.join(tl_svg)}

  <!-- Live Class & Domain Strip -->
  <text x="430" y="203" text-anchor="middle" font-family="{MONO}" font-size="10.5" letter-spacing="1.4" fill="{MUTED}">
    <tspan fill="{GOLD}" font-weight="700">[ LVL {m['level']} {esc(m['rank'].upper())} ]</tspan>
    <tspan>  ·  LOCAL-FIRST SYSTEMS  ·  FULL-STACK  ·  iOS &amp; DESKTOP</tspan>
  </text>

  <!-- RPG HUD Command & Recruitment Console -->
  <g transform="translate(95, 222)">
    <rect width="670" height="82" rx="10" fill="#070a10" fill-opacity="0.94" stroke="{GOLD_DIM}" stroke-width="1.3" stroke-opacity="0.78"/>
    <rect x="4" y="4" width="662" height="74" rx="7" fill="none" stroke="{GOLD_DIM}" stroke-width="0.5" stroke-opacity="0.25"/>
    <!-- Console Chrome Header -->
    <line x1="6" y1="23" x2="664" y2="23" stroke="#1e2738" stroke-width="1"/>
    <circle cx="18" cy="13.5" r="3" fill="{EMBER}" opacity="0.8"/>
    <circle cx="28" cy="13.5" r="3" fill="{GOLD}" opacity="0.8"/>
    <circle cx="38" cy="13.5" r="3" fill="{EMERALD}" opacity="0.8"/>
    <text x="52" y="17" font-family="{MONO}" font-size="9" font-weight="700" letter-spacing="1" fill="{MUTED}">QUEST_BOARD.SH — PARTY RECRUITMENT</text>
    <text x="652" y="17" text-anchor="end" font-family="{MONO}" font-size="9" fill="{FAINT}">45.53°N · 73.51°W · FR / EN</text>

    <!-- Main Quest Prompt -->
    <circle cx="24" cy="43" r="8" fill="{EMERALD}" fill-opacity="0.18"/>
    <circle cx="24" cy="43" r="4.2" fill="{EMERALD}" class="dot"/>
    <text x="42" y="47" font-family="{MONO}" font-size="11.5" fill="{TEXT}">
      <tspan fill="{GOLD}" font-weight="700">QUEST OPEN</tspan><tspan fill="{FAINT}" dx="7">›</tspan><tspan dx="7" font-weight="600">{esc(quest_txt)}</tspan>
    </text>
    <rect x="{min(cursor_x, 646):.0f}" y="35.5" width="7" height="14" rx="1" fill="{GOLD}" class="cur"/>

    <!-- Micro Telemetry Footer inside Console -->
    <line x1="16" y1="60" x2="654" y2="60" stroke="#182030" stroke-width="0.8"/>
    <text x="20" y="72.5" font-family="{MONO}" font-size="9.2" fill="{MUTED}">
      <tspan fill="{GOLD}">⚡</tspan> TS · React · Rust · Flutter · SQL
    </text>
    <text x="335" y="72.5" text-anchor="middle" font-family="{MONO}" font-size="9.2" fill="{MUTED}">
      <tspan fill="{STEEL_BLUE}">◈</tspan> Greater Montreal · Hybrid · Remote
    </text>
    <text x="650" y="72.5" text-anchor="end" font-family="{MONO}" font-size="9.2" fill="#7ee2a8">
      ● AVAILABLE MAR 2027
    </text>
  </g>
</svg>
"""


# ---------------------------------------------------------------------------
# 2. LIVE CHARACTER SHEET + 6-AXIS SKILL RADAR (860 x 320)
# ---------------------------------------------------------------------------
def render_character_sheet(d: dict, m: dict) -> str:
    W, H = 860, 320
    pct = 0.0 if m["hi"] == m["lo"] else (m["xp"] - m["lo"]) / (m["hi"] - m["lo"])
    pct_clamped = max(0.04, min(1.0, pct))
    r = 46
    circ = 2 * math.pi * r
    off = circ * (1 - pct_clamped)

    # Column 1: Vitals bars (x=32..246)
    vitals_svg = []
    for i, (vlabel, vscore, c1, c2) in enumerate(m["vitals"]):
        vy = 224 + i * 24
        bw = 208 * (vscore / 100.0)
        vitals_svg.append(f"""
    <g transform="translate(34,{vy})">
      <defs>
        <linearGradient id="vit-{i}" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="{c1}"/><stop offset="100%" stop-color="{c2}"/>
        </linearGradient>
      </defs>
      <text x="0" y="9" font-family="{MONO}" font-size="8.5" font-weight="700" letter-spacing="0.8" fill="{MUTED}">{esc(vlabel)}</text>
      <text x="208" y="9" text-anchor="end" font-family="{MONO}" font-size="8.5" font-weight="700" fill="{TEXT}">{vscore}/99</text>
      <rect x="0" y="13" width="208" height="5.5" rx="2.75" fill="#151c2a"/>
      <rect x="0" y="13" width="{bw:.1f}" height="5.5" rx="2.75" fill="url(#vit-{i})" class="grow"/>
    </g>""")

    # Column 2 Top: 6-Axis Hexagonal Radar (center cx=416, cy=128, radius R=48)
    rcx, rcy, R = 416.0, 130.0, 46.0
    angles = [-math.pi / 2 + i * (math.pi / 3) for i in range(6)]

    def hex_pts(scale: float) -> str:
        return " ".join(
            f"{rcx + R * scale * math.cos(a):.1f},{rcy + R * scale * math.sin(a):.1f}"
            for a in angles
        )

    radar_Rings = "".join(
        f'<polygon points="{hex_pts(s)}" fill="none" stroke="#243049" stroke-width="0.8"/>'
        for s in (0.35, 0.68, 1.0)
    )
    radar_spokes = "".join(
        f'<line x1="{rcx}" y1="{rcy}" x2="{rcx + R * math.cos(a):.1f}" y2="{rcy + R * math.sin(a):.1f}" stroke="#243049" stroke-width="0.8"/>'
        for a in angles
    )
    val_coords = [
        (rcx + R * val * math.cos(a), rcy + R * val * math.sin(a))
        for (_, val), a in zip(m["radar"], angles)
    ]
    poly_str = " ".join(f"{px:.1f},{py:.1f}" for px, py in val_coords)
    radar_dots = "".join(
        f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.8" fill="{GOLD_BRIGHT}" stroke="{EMBER}" stroke-width="1"/>'
        for px, py in val_coords
    )

    # Position labels cleanly around the hexagon
    label_offsets = [
        (0, -56, "middle"),     # Top: FRONTEND
        (56, -24, "start"),     # Top-Right: SYSTEMS
        (56, 30, "start"),      # Bottom-Right: SQL / DATA
        (0, 63, "middle"),      # Bottom: APPLE / UI
        (-56, 30, "end"),       # Bottom-Left: SHIPPING
        (-56, -24, "end"),      # Top-Left: LOCAL AI
    ]
    radar_labels = []
    for (name, val), (dx, dy, anc) in zip(m["radar"], label_offsets):
        radar_labels.append(
            f'<text x="{rcx + dx:.1f}" y="{rcy + dy:.1f}" text-anchor="{anc}" '
            f'font-family="{MONO}" font-size="8.5" font-weight="700" fill="#d8dee9">'
            f'{esc(name)} <tspan fill="{GOLD}">{int(val * 100)}</tspan></text>'
        )

    # Column 2 Bottom: 2x3 Compact Stat Chips (x=270..562)
    stat_items = [
        ("CONTRIBUTIONS", fmt(d["total"])),
        ("STREAK · BEST", f"{m['current']}d · {m['longest']}d"),
        ("ACTIVE DAYS", fmt(m["active"])),
        ("PULL REQUESTS", fmt(d["prs"])),
        ("PUBLIC REPOS", fmt(d["repos"])),
        ("SHIPPED LIVE", "2 Apps"),
    ]
    stat_chips = []
    for i, (sl, sv) in enumerate(stat_items):
        sx = 270 + (i % 3) * 98
        sy = 212 + (i // 3) * 42
        stat_chips.append(f"""
    <g transform="translate({sx},{sy})">
      <rect width="92" height="36" rx="6" fill="#0a0e16" stroke="#20293c" stroke-width="0.9"/>
      <text x="8" y="13" font-family="{SANS}" font-size="7.6" font-weight="700" letter-spacing="0.9" fill="{MUTED}">{esc(sl)}</text>
      <text x="8" y="28.5" font-family="{SERIF}" font-size="13.5" font-weight="700" fill="{GOLD}">{esc(sv)}</text>
    </g>""")

    # Column 3: Elemental Language Mastery (x=586..830, width=244)
    bars = []
    for i, (lang, share, raw_b) in enumerate(m["langs"]):
        y = 78 + i * 36
        bar_w = max(5.0, 242.0 * share)
        col = LANG_COLORS.get(lang, GOLD)
        bars.append(f"""
    <g transform="translate(586,{y})">
      <polygon points="4,1 8,5 4,9 0,5" fill="{col}"/>
      <text x="13" y="9" font-family="{MONO}" font-size="10.5" font-weight="700" fill="{TEXT}">{esc(lang)}</text>
      <text x="242" y="9" text-anchor="end" font-family="{MONO}" font-size="9.5" fill="{MUTED}">{fmt_bytes(raw_b)} · <tspan fill="{GOLD}">{share*100:.1f}%</tspan></text>
      <rect x="0" y="15" width="242" height="7" rx="3.5" fill="#151c2b"/>
      <rect x="0" y="15" width="{bar_w:.1f}" height="7" rx="3.5" fill="{col}" class="grow" style="animation-delay:{0.12 * i:.2f}s"/>
      <line x1="60.5" y1="15" x2="60.5" y2="22" stroke="{BG1}" stroke-width="0.8" opacity="0.55"/>
      <line x1="121" y1="15" x2="121" y2="22" stroke="{BG1}" stroke-width="0.8" opacity="0.55"/>
      <line x1="181.5" y1="15" x2="181.5" y2="22" stroke="{BG1}" stroke-width="0.8" opacity="0.55"/>
    </g>""")

    return f"""{svg_open(W, H, f"Character Sheet: Level {m['level']} {m['rank']}, {d['total']} contributions, 6-axis skill radar and language mastery")}
  {frame(W, H, "cs")}
  <defs>
    <linearGradient id="xp-ring" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#fff0b8"/>
      <stop offset="55%" stop-color="{GOLD}"/>
      <stop offset="100%" stop-color="{EMBER}"/>
    </linearGradient>
    <radialGradient id="radar-fill" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{GOLD}" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="{EMBER}" stop-opacity="0.14"/>
    </radialGradient>
  </defs>
  <style>
    @keyframes fillRing {{ from {{ stroke-dashoffset: {circ:.1f} }} to {{ stroke-dashoffset: {off:.1f} }} }}
    @keyframes growBar {{ from {{ transform: scaleX(0) }} to {{ transform: scaleX(1) }} }}
    @keyframes spin {{ to {{ transform: rotate(360deg) }} }}
    @keyframes spinBack {{ to {{ transform: rotate(-360deg) }} }}
    .ring {{ stroke-dasharray: {circ:.1f}; stroke-dashoffset: {off:.1f} }}
    @media (prefers-reduced-motion: no-preference) {{
      .ring {{ animation: fillRing 1.9s cubic-bezier(.2,.8,.2,1) both }}
      .grow {{ transform-box: fill-box; transform-origin: left; animation: growBar 1.3s cubic-bezier(.2,.8,.2,1) both }}
      .orb1 {{ transform-origin: 138px 118px; animation: spin 28s linear infinite }}
      .orb2 {{ transform-origin: 138px 118px; animation: spinBack 19s linear infinite }}
    }}
  </style>

  {header(28, 24, 804, "CHARACTER SHEET · @SAMUELROSENGARTEN", "LIVE · " + d["updated"], "#4fd1a5", True)}

  <!-- COLUMN 1: Level Medallion & Vitals -->
  <g class="orb1"><circle cx="138" cy="118" r="60" fill="none" stroke="{GOLD_DIM}" stroke-opacity="0.35" stroke-dasharray="2 7"/></g>
  <g class="orb2"><circle cx="138" cy="118" r="54" fill="none" stroke="{STEEL_BLUE}" stroke-opacity="0.25" stroke-dasharray="10 6"/></g>
  <circle cx="138" cy="118" r="{r}" fill="#090d15" stroke="#1d2536" stroke-width="6.5"/>
  <circle cx="138" cy="118" r="{r}" fill="none" stroke="url(#xp-ring)" stroke-width="6.5" stroke-linecap="round" class="ring" transform="rotate(-90 138 118)"/>
  <text x="138" y="105" text-anchor="middle" font-family="{SANS}" font-size="8.5" font-weight="800" letter-spacing="2" fill="{MUTED}">LEVEL</text>
  <text x="138" y="133" text-anchor="middle" font-family="{SERIF}" font-size="31" font-weight="700" fill="{GOLD}">{m['level']}</text>
  <text x="138" y="147" text-anchor="middle" font-family="{MONO}" font-size="7.5" fill="{FAINT}">{min(99, int(pct * 100))}% → LV {m['level'] + 1}</text>

  <text x="138" y="196" text-anchor="middle" font-family="{SERIF}" font-size="16" font-weight="700" fill="{TEXT}">{esc(m['rank'])}</text>
  <text x="138" y="211" text-anchor="middle" font-family="{MONO}" font-size="9" letter-spacing="0.8" fill="{GOLD_DIM}">{fmt(m['xp'])} XP · LOCAL-FIRST ARTIFICER</text>
  {''.join(vitals_svg)}

  <line x1="256" y1="58" x2="256" y2="296" stroke="{GOLD_DIM}" stroke-opacity="0.2"/>

  <!-- COLUMN 2: 6-Axis Hexagonal Skill Radar + Live Stat Chips -->
  {radar_Rings}
  {radar_spokes}
  <polygon points="{poly_str}" fill="url(#radar-fill)" stroke="{GOLD}" stroke-width="1.7"/>
  {radar_dots}
  {''.join(radar_labels)}
  {''.join(stat_chips)}

  <line x1="574" y1="58" x2="574" y2="296" stroke="{GOLD_DIM}" stroke-opacity="0.2"/>

  <!-- COLUMN 3: Elemental Language Mastery -->
  <text x="586" y="64" font-family="{SANS}" font-size="9" font-weight="800" letter-spacing="1.6" fill="{MUTED}">ELEMENTAL AFFINITIES · CODE BYTES</text>
  {''.join(bars)}
</svg>
"""


# ---------------------------------------------------------------------------
# 3. HOLOGRAPHIC LOOT CARDS WITH CUSTOM VECTOR MINI-ART (420 x 296)
# ---------------------------------------------------------------------------
def _card_mini_art(slug: str, col: str, col2: str) -> str:
    """Custom vector diorama inside (x=292, y=24, w=104, h=88) for each relic."""
    bx, by, bw, bh = 292, 24, 104, 88
    cx, cy = bx + bw / 2, by + bh / 2
    shell = (
        f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="9" fill="#070a11" '
        f'stroke="{col}" stroke-width="1" stroke-opacity="0.48"/>'
        f'<rect x="{bx+3}" y="{by+3}" width="{bw-6}" height="{bh-6}" rx="6.5" fill="none" '
        f'stroke="{col}" stroke-width="0.5" stroke-opacity="0.2"/>'
    )

    if slug == "alef-delve":
        art = f"""
  <!-- Stone Arch + Glowing Alef Scroll + Floating Nikkud Sparks -->
  <path d="M{bx+22} {by+78} L{bx+22} {by+38} Q{bx+22} {by+14} {cx} {by+14} Q{bx+82} {by+14} {bx+82} {by+38} L{bx+82} {by+78}" fill="#111624" stroke="#3a455e" stroke-width="1.1"/>
  <circle cx="{cx}" cy="{cy+2}" r="24" fill="{col}" fill-opacity="0.16" class="art-pulse"/>
  <text x="{cx}" y="{cy+13}" text-anchor="middle" font-family="'Times New Roman', 'Arial Hebrew', serif" font-size="34" font-weight="700" fill="{col2}">\u05d0</text>
  <circle cx="{bx+30}" cy="{by+32}" r="2" fill="{col}" class="art-float"/>
  <circle cx="{bx+74}" cy="{by+28}" r="1.8" fill="{col2}" class="art-float2"/>
  <rect x="{bx+28}" y="{by+72}" width="48" height="4" rx="2" fill="#232c3d"/>
  <rect x="{bx+28}" y="{by+72}" width="40" height="4" rx="2" fill="{EMERALD}"/>"""
    elif slug == "synapse-os":
        art = f"""
  <!-- Operations Dispatch Timeline & Offline Shield -->
  <text x="{bx+10}" y="{by+17}" font-family="{MONO}" font-size="7" font-weight="700" fill="{col2}">DISPATCH · QC</text>
  <rect x="{bx+68}" y="{by+9}" width="26" height="11" rx="5.5" fill="#10261b" stroke="{EMERALD}" stroke-width="0.8"/>
  <text x="{bx+81}" y="{by+17}" text-anchor="middle" font-family="{MONO}" font-size="6.5" font-weight="700" fill="#7ee2a8">SYNC</text>
  <g stroke="#243044" stroke-width="1">
    <line x1="{bx+10}" y1="{by+33}" x2="{bx+94}" y2="{by+33}"/>
    <line x1="{bx+10}" y1="{by+51}" x2="{bx+94}" y2="{by+51}"/>
    <line x1="{bx+10}" y1="{by+69}" x2="{bx+94}" y2="{by+69}"/>
  </g>
  <rect x="{bx+14}" y="{by+28}" width="44" height="10" rx="5" fill="#163024" stroke="{EMERALD}" stroke-width="0.9"/>
  <circle cx="{bx+21}" cy="{by+33}" r="2.5" fill="{EMERALD}"/>
  <rect x="{bx+32}" y="{by+46}" width="52" height="10" rx="5" fill="#2b1e10" stroke="{col}" stroke-width="0.9" class="art-pulse"/>
  <circle cx="{bx+39}" cy="{by+51}" r="2.5" fill="{col}"/>
  <rect x="{bx+18}" y="{by+64}" width="38" height="10" rx="5" fill="#132238" stroke="{STEEL_BLUE}" stroke-width="0.9"/>
  <circle cx="{bx+25}" cy="{by+69}" r="2.5" fill="{STEEL_BLUE}"/>"""
    elif slug == "rift-advisor":
        art = f"""
  <!-- Ranked Crest Shield + Live LCU Threat Meters -->
  <polygon points="{bx+32},{by+18} {bx+50},{by+28} {bx+46},{by+54} {bx+32},{by+64} {bx+18},{by+54} {bx+14},{by+28}" fill="#1a1230" stroke="{col}" stroke-width="1.4" class="art-pulse"/>
  <polygon points="{bx+32},{by+27} {bx+41},{by+34} {bx+38},{by+49} {bx+32},{by+55} {bx+26},{by+49} {bx+23},{by+34}" fill="{col}" fill-opacity="0.45"/>
  <rect x="{bx+58}" y="{by+24}" width="34" height="5" rx="2.5" fill="#1f2738"/>
  <rect x="{bx+58}" y="{by+24}" width="30" height="5" rx="2.5" fill="#f43f5e"/>
  <rect x="{bx+58}" y="{by+36}" width="34" height="5" rx="2.5" fill="#1f2738"/>
  <rect x="{bx+58}" y="{by+36}" width="23" height="5" rx="2.5" fill="{col}"/>
  <rect x="{bx+58}" y="{by+48}" width="34" height="5" rx="2.5" fill="#1f2738"/>
  <rect x="{bx+58}" y="{by+48}" width="16" height="5" rx="2.5" fill="{STEEL_BLUE}"/>
  <circle cx="{bx+16}" cy="{by+76}" r="2.5" fill="{EMERALD}" class="art-pulse"/>
  <text x="{bx+23}" y="{by+79}" font-family="{MONO}" font-size="7" fill="{MUTED}">LCU · 127.0.0.1</text>"""
    elif slug == "r6-tactical-command":
        art = f"""
  <!-- Tactical Blueprint Map + Crossfire Cone + Entry Route -->
  <rect x="{bx+12}" y="{by+14}" width="80" height="58" fill="#0b1322" stroke="#2c3e5e" stroke-width="1"/>
  <line x1="{bx+46}" y1="{by+14}" x2="{bx+46}" y2="{by+44}" stroke="#2c3e5e" stroke-width="1"/>
  <line x1="{bx+12}" y1="{by+46}" x2="{bx+68}" y2="{by+46}" stroke="#2c3e5e" stroke-width="1"/>
  <!-- Crossfire Cone -->
  <polygon points="{bx+24},{by+60} {bx+76},{by+22} {bx+86},{by+44}" fill="{col}" fill-opacity="0.22" class="art-pulse"/>
  <!-- Breach Route -->
  <path d="M{bx+20} {by+60} Q{bx+48} {by+58} {bx+72} {by+32}" fill="none" stroke="{GOLD}" stroke-width="1.4" stroke-dasharray="3 3"/>
  <circle cx="{bx+20}" cy="{by+60}" r="3.5" fill="{STEEL_BLUE}"/>
  <circle cx="{bx+72}" cy="{by+32}" r="4" fill="none" stroke="#ef4444" stroke-width="1.3"/>
  <text x="{cx}" y="{by+82}" text-anchor="middle" font-family="{MONO}" font-size="6.8" fill="{col2}">STEP 4/7 · 0:31</text>"""
    elif slug == "code-coach":
        art = f"""
  <!-- Mini VS Code Editor + Calm Blue Inline Coaching Ghost Pill -->
  <circle cx="{bx+13}" cy="{by+13}" r="2" fill="#ef4444" opacity="0.7"/>
  <circle cx="{bx+20}" cy="{by+13}" r="2" fill="#f59e0b" opacity="0.7"/>
  <circle cx="{bx+27}" cy="{by+13}" r="2" fill="#10b981" opacity="0.7"/>
  <rect x="{bx+12}" y="{by+24}" width="34" height="4" rx="2" fill="#334155"/>
  <rect x="{bx+50}" y="{by+24}" width="22" height="4" rx="2" fill="#64748b"/>
  <rect x="{bx+18}" y="{by+35}" width="26" height="4" rx="2" fill="{STEEL_BLUE}"/>
  <!-- Inline Hint Pill -->
  <rect x="{bx+48}" y="{by+33}" width="46" height="8" rx="4" fill="#132942" stroke="#4A90D9" stroke-width="0.9" class="art-pulse"/>
  <text x="{bx+71}" y="{by+39.3}" text-anchor="middle" font-family="{MONO}" font-size="5.8" fill="#bfe0ff">hint · local</text>
  <rect x="{bx+18}" y="{by+46}" width="42" height="4" rx="2" fill="#334155"/>
  <!-- Rising Mastery Curve -->
  <polyline points="{bx+14},{by+74} {bx+34},{by+70} {bx+54},{by+65} {bx+74},{by+59} {bx+90},{by+54}" fill="none" stroke="#5FAE7A" stroke-width="1.6" stroke-linecap="round"/>
  <circle cx="{bx+90}" cy="{by+54}" r="2.5" fill="#5FAE7A"/>"""
    else:  # second-brain-os
        art = f"""
  <!-- Knowledge Graph Constellation + SQLite/Ollama Core -->
  <g stroke="{col}" stroke-width="0.9" stroke-opacity="0.45">
    <line x1="{cx}" y1="{cy}" x2="{bx+22}" y2="{by+22}"/>
    <line x1="{cx}" y1="{cy}" x2="{bx+82}" y2="{by+24}"/>
    <line x1="{cx}" y1="{cy}" x2="{bx+20}" y2="{by+66}"/>
    <line x1="{cx}" y1="{cy}" x2="{bx+84}" y2="{by+64}"/>
    <line x1="{bx+22}" y1="{by+22}" x2="{bx+54}" y2="{by+16}"/>
    <line x1="{cx}" y1="{cy}" x2="{bx+54}" y2="{by+16}"/>
  </g>
  <circle cx="{cx}" cy="{cy}" r="13" fill="#0f213a" stroke="{col}" stroke-width="1.4" class="art-pulse"/>
  <text x="{cx}" y="{cy+2.5}" text-anchor="middle" font-family="{MONO}" font-size="6.5" font-weight="700" fill="{col2}">SQL</text>
  <circle cx="{bx+22}" cy="{by+22}" r="4" fill="#172a46" stroke="{col2}" stroke-width="1"/>
  <circle cx="{bx+82}" cy="{by+24}" r="4" fill="#172a46" stroke="{col2}" stroke-width="1"/>
  <circle cx="{bx+54}" cy="{by+16}" r="3.2" fill="{GOLD}"/>
  <circle cx="{bx+20}" cy="{by+66}" r="3.8" fill="#172a46" stroke="{col2}" stroke-width="1"/>
  <circle cx="{bx+84}" cy="{by+64}" r="4.2" fill="#172a46" stroke="{EMERALD}" stroke-width="1"/>"""

    return shell + art


def _chip_row(x: int, y: int, chips: list[str], color: str) -> str:
    out, cx = [], float(x)
    for c in chips:
        w = len(c) * 6.1 + 16
        out.append(
            f'<rect x="{cx:.1f}" y="{y}" width="{w:.1f}" height="20" rx="10" '
            f'fill="{color}" fill-opacity="0.1" stroke="{color}" stroke-opacity="0.45"/>'
            f'<text x="{cx + w / 2:.1f}" y="{y + 13.5}" text-anchor="middle" '
            f'font-family="{MONO}" font-size="9.5" fill="{TEXT}">{esc(c)}</text>'
        )
        cx += w + 6
    return "".join(out)


def _lang_strip(x: int, y: int, w: int, langs: dict, uid: str) -> str:
    tot = sum(langs.values()) or 1
    items = sorted(langs.items(), key=lambda kv: -kv[1])
    out = [f'<clipPath id="ls-{uid}"><rect x="{x}" y="{y}" width="{w}" height="7" rx="3.5"/></clipPath><g clip-path="url(#ls-{uid})">']
    cx = float(x)
    for k, v in items:
        seg = w * v / tot
        out.append(f'<rect x="{cx:.1f}" y="{y}" width="{seg + 0.6:.1f}" height="7" fill="{LANG_COLORS.get(k, "#8b949e")}"/>')
        cx += seg
    out.append("</g>")
    lx = float(x)
    for k, v in items[:4]:
        pct = v / tot * 100
        label = f"{k} {pct:.0f}%" if pct >= 1 else f"{k} <1%"
        out.append(
            f'<circle cx="{lx + 4:.1f}" cy="{y + 20}" r="3.5" fill="{LANG_COLORS.get(k, "#8b949e")}"/>'
            f'<text x="{lx + 11:.1f}" y="{y + 23.5}" font-family="{MONO}" font-size="9.4" fill="{MUTED}">{esc(label)}</text>'
        )
        lx += len(label) * 5.8 + 22
    return "".join(out)


def render_card(c: dict, langs: dict | None) -> str:
    W, H = 420, 296
    rr = RARITY[c["rarity"]]
    col, col2 = rr["c"], rr["c2"]
    slug = c["slug"]
    leg = c["rarity"] == "LEGENDARY"

    stars = {"LEGENDARY": 5, "EPIC": 4, "RARE": 3}[c["rarity"]]
    pips = "".join(
        f'<polygon points="{24 + j * 11},24 {27.5 + j * 11},27.5 {24 + j * 11},31 {20.5 + j * 11},27.5" '
        f'fill="{col if j < stars else "#262f42"}"/>'
        for j in range(5)
    )

    lines_svg = "".join(
        f'<text x="24" y="{96 + i * 15}" font-family="{SANS}" font-size="11.4" fill="{MUTED}">{esc(t)}</text>'
        for i, t in enumerate(c["lines"])
    )
    aff_svg = "".join(
        f'<g transform="translate(24,{140 + i * 22})">'
        f'<polygon points="4,0 8,4 4,8 0,4" fill="{col}" transform="translate(0,2)"/>'
        f'<text x="15" y="9.8" font-family="{SANS}" font-size="11.3" fill="{col2}">{esc(a)}</text>'
        f'</g>'
        for i, a in enumerate(c["affixes"])
    )
    bottom = _lang_strip(24, 218, 372, langs, slug) if langs else _chip_row(24, 220, c.get("chips", []), col)

    cta_w = len(c["cta"]) * 6.5 + 22
    cta_x = W - 24 - cta_w

    return f"""{svg_open(W, H, f"{c['title']} ({c['rarity']}): {' '.join(c['lines'])}")}
  <defs>
    <linearGradient id="bg-{slug}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{BG0}"/>
      <stop offset="60%" stop-color="{BG1}"/>
      <stop offset="100%" stop-color="{rr['bg']}"/>
    </linearGradient>
    <linearGradient id="foil-{slug}" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{W}" y2="{H}">
      <stop offset="0" stop-color="{col}" stop-opacity="0.55"/>
      <stop offset="0.45" stop-color="{col}" stop-opacity="0.55"/>
      <stop offset="0.5" stop-color="#ffffff"/>
      <stop offset="0.55" stop-color="{col}" stop-opacity="0.55"/>
      <stop offset="1" stop-color="{col}" stop-opacity="0.55"/>
      <animateTransform attributeName="gradientTransform" type="translate" values="-{W} -{H}; {W} {H}" dur="{4.4 if leg else 6.2}s" repeatCount="indefinite"/>
    </linearGradient>
    <radialGradient id="aura-{slug}" cx="85%" cy="15%" r="65%">
      <stop offset="0%" stop-color="{rr['glow']}" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="{rr['glow']}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <style>
    @keyframes artPulse {{ 0%,100% {{ opacity:.82 }} 50% {{ opacity:1 }} }}
    @keyframes artFloat {{ 0%,100% {{ transform: translateY(0) }} 50% {{ transform: translateY(-4px) }} }}
    .art-pulse {{ animation: artPulse 2.8s ease-in-out infinite }}
    .art-float {{ animation: artFloat 3.2s ease-in-out infinite }}
    .art-float2 {{ animation: artFloat 3.6s ease-in-out infinite 1.1s }}
  </style>

  <!-- Card Canvas & Holographic Foil Border -->
  <rect x="1.5" y="1.5" width="{W-3}" height="{H-3}" rx="14" fill="url(#bg-{slug})"/>
  <rect x="1.5" y="1.5" width="{W-3}" height="{H-3}" rx="14" fill="url(#aura-{slug})"/>
  <rect x="1.5" y="1.5" width="{W-3}" height="{H-3}" rx="14" fill="none" stroke="url(#foil-{slug})" stroke-width="2.2"/>
  <rect x="8" y="8" width="{W-16}" height="{H-16}" rx="10" fill="none" stroke="{col}" stroke-opacity="0.22"/>

  <!-- Left Header Metadata (x=24..280) -->
  {pips}
  <text x="84" y="31" font-family="{SANS}" font-size="9.2" font-weight="800" letter-spacing="1.8" fill="{col}">{c['rarity']} · {esc(c['tag'])}</text>
  <text x="24" y="58" font-family="{SERIF}" font-size="22" font-weight="700" fill="#fff5db">{esc(c['title'])}</text>
  <text x="24" y="74" font-family="{MONO}" font-size="8.8" font-weight="700" letter-spacing="1" fill="{col}" opacity="0.85">{esc(c['kind'])}</text>
  {lines_svg}

  <!-- Custom Mini Diorama Window (x=292..396, y=24..112) -->
  {_card_mini_art(slug, col, col2)}

  <!-- Affixes -->
  <line x1="24" y1="126" x2="{W-24}" y2="126" stroke="{col}" stroke-opacity="0.24"/>
  {aff_svg}

  <!-- Language Bar or Chips -->
  <line x1="24" y1="208" x2="{W-24}" y2="208" stroke="{col}" stroke-opacity="0.18"/>
  {bottom}

  <!-- Card Footer -->
  <text x="24" y="276" font-family="{MONO}" font-size="8.5" letter-spacing="0.8" fill="{FAINT}">⚡ {esc(c['power'])}</text>
  <rect x="{cta_x:.1f}" y="262" width="{cta_w:.1f}" height="20" rx="6" fill="{col}" fill-opacity="0.14" stroke="{col}" stroke-width="1"/>
  <text x="{cta_x + cta_w / 2:.1f}" y="275.5" text-anchor="middle" font-family="{MONO}" font-size="9.2" font-weight="700" letter-spacing="0.8" fill="{col2}">{esc(c['cta'])}</text>
</svg>
"""


# ---------------------------------------------------------------------------
# 4. SOVEREIGN ARCHITECTURE GRIMOIRE (860 x 268)
# ---------------------------------------------------------------------------
def render_grimoire() -> str:
    W, H = 860, 268
    stages = [
        {
            "x": 30, "w": 176, "accent": STEEL_BLUE, "tag": "01 · INTERFACE",
            "title": "Native-Feel UI",
            "stack": "Flutter · React · Tauri",
            "pts": ["VoiceOver & Dynamic Type", "Bilingual FR / EN craft", "Zero-flash 60fps views"],
        },
        {
            "x": 234, "w": 188, "accent": GOLD, "tag": "02 · SOVEREIGN CORE",
            "title": "On-Device Engine",
            "stack": "Rust · SQLite FTS5 · Files",
            "pts": ["Runs with 0 cell signal", "Instant local SQL & cache", "User owns plain files"],
        },
        {
            "x": 450, "w": 176, "accent": "#b47cff", "tag": "03 · LOCAL BRAIN",
            "title": "Local Intelligence",
            "stack": "Ollama · Spaced Repetition",
            "pts": ["On-device embeddings", "Adaptive Nemesis loop", "Opt-in AI — never forced"],
        },
        {
            "x": 654, "w": 176, "accent": EMERALD, "tag": "04 · VERIFIED SYNC",
            "title": "Clean Boundaries",
            "stack": "Supabase · Official APIs",
            "pts": ["Montreal data residency", "Riot LCU official local WS", "0 ads, trackers or PII"],
        },
    ]

    boxes = []
    for st in stages:
        x, w, ac = st["x"], st["w"], st["accent"]
        pts = "".join(
            f'<circle cx="14" cy="{100 + j * 18}" r="2" fill="{ac}"/>'
            f'<text x="23" y="{103.5 + j * 18}" font-family="{SANS}" font-size="10.5" fill="#d8dee9">{esc(p)}</text>'
            for j, p in enumerate(st["pts"])
        )
        boxes.append(f"""
  <g transform="translate({x},66)">
    <rect width="{w}" height="152" rx="10" fill="#090d16" fill-opacity="0.92" stroke="{ac}" stroke-width="1.2" stroke-opacity="0.55"/>
    <rect x="0" y="0" width="{w}" height="24" rx="10" fill="{ac}" fill-opacity="0.1"/>
    <text x="12" y="16" font-family="{MONO}" font-size="8.8" font-weight="700" letter-spacing="1.2" fill="{ac}">{esc(st['tag'])}</text>
    <text x="12" y="46" font-family="{SERIF}" font-size="15.5" font-weight="700" fill="#fff5db">{esc(st['title'])}</text>
    <text x="12" y="64" font-family="{MONO}" font-size="9.2" fill="{GOLD_DIM}">{esc(st['stack'])}</text>
    <line x1="12" y1="76" x2="{w-12}" y2="76" stroke="{ac}" stroke-opacity="0.22"/>
    {pts}
  </g>""")

    # Animated data conduits connecting the 4 stages
    links = [(206, 234, STEEL_BLUE), (422, 450, GOLD), (626, 654, EMERALD)]
    conduits = []
    for idx, (x1, x2, col) in enumerate(links):
        y = 142
        pid = f" conduit-{idx}"
        conduits.append(f"""
  <line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="#27344d" stroke-width="2"/>
  <line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{col}" stroke-width="1.3" stroke-dasharray="3 3"/>
  <circle r="3.2" fill="{GOLD_BRIGHT}">
    <animateMotion dur="{1.6 + idx * 0.3:.1f}s" repeatCount="indefinite" path="M{x1},{y} L{x2},{y}"/>
  </circle>""")

    return f"""{svg_open(W, H, "The Artificer's Grimoire: Sovereign and Local-First Systems Architecture across UI, Rust/SQLite core, local AI, and clean sync")}
  {frame(W, H, "gr")}
  <defs>
    <pattern id="bp-grid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#1b263b" stroke-width="0.6" opacity="0.55"/>
    </pattern>
  </defs>
  <rect x="9" y="9" width="{W-18}" height="{H-18}" rx="10" fill="url(#bp-grid)"/>
  {header(28, 24, 804, "THE ARTIFICER'S GRIMOIRE · LOCAL-FIRST ARCHITECTURE", "HOW MY SOFTWARE IS ENGINEERED", STEEL_BLUE)}
  {''.join(conduits)}
  {''.join(boxes)}

  <!-- Bottom Engineering Oath Strip -->
  <rect x="30" y="229" width="800" height="24" rx="6" fill="#080b12" stroke="#202a3d" stroke-width="0.9"/>
  <text x="430" y="244.5" text-anchor="middle" font-family="{MONO}" font-size="9.5" fill="{MUTED}">
    <tspan fill="{GOLD}" font-weight="700">SOVEREIGN OATH:</tspan>
    <tspan fill="#7ee2a8"> ✓</tspan> Offline-Capable
    <tspan fill="#7ee2a8">  ✓</tspan> Accessible by Design
    <tspan fill="#7ee2a8">  ✓</tspan> Official &amp; Safe APIs
    <tspan fill="#7ee2a8">  ✓</tspan> Zero Ad-Tech or Dark Patterns
  </text>
</svg>
"""


# ---------------------------------------------------------------------------
# 5. QUESTLINE WORLD MAP (860 x 272)
# ---------------------------------------------------------------------------
def render_questline() -> str:
    W, H = 860, 272
    n = len(QUESTLINE)
    xs = [82 + i * (696 / (n - 1)) for i in range(n)]
    ys = [152 if i % 2 == 0 else 176 for i in range(n)]
    path = f"M {xs[0]:.0f} {ys[0]}"
    for i in range(1, n):
        mx = (xs[i - 1] + xs[i]) / 2
        path += f" C {mx:.0f} {ys[i-1]}, {mx:.0f} {ys[i]}, {xs[i]:.0f} {ys[i]}"

    nodes = []
    for i, q in enumerate(QUESTLINE):
        x, y = xs[i], ys[i]
        above = i % 2 == 0
        ty = y - 62 if above else y + 38
        k = q["kind"]
        if k == "next":
            node = f"""
    <g>
      <circle cx="{x:.0f}" cy="{y}" r="27" fill="{EMERALD}" fill-opacity="0.14" class="beacon"/>
      <path d="M {x-13:.0f} {y+14} L {x-13:.0f} {y-4} Q {x-13:.0f} {y-18} {x:.0f} {y-18} Q {x+13:.0f} {y-18} {x+13:.0f} {y-4} L {x+13:.0f} {y+14} Z" fill="#091310" stroke="{EMERALD}" stroke-width="1.8"/>
      <circle cx="{x+5.5:.0f}" cy="{y+2}" r="1.8" fill="{EMERALD}"/>
      <line x1="{x:.0f}" y1="{y-18}" x2="{x:.0f}" y2="{y+14}" stroke="{EMERALD}" stroke-opacity="0.45"/>
    </g>"""
            tc, wc = "#7ee2a8", EMERALD
        else:
            col = {"start": "#8b949e", "epic": RARITY["EPIC"]["c"], "legendary": RARITY["LEGENDARY"]["c"]}[k]
            size = 10.5 if k == "legendary" else 8.5
            node = (
                f'<circle cx="{x:.0f}" cy="{y}" r="{size + 7}" fill="{col}" fill-opacity="0.14"/>'
                f'<polygon points="{x:.0f},{y - size} {x + size:.0f},{y} {x:.0f},{y + size} {x - size:.0f},{y}" fill="#0b0f17" stroke="{col}" stroke-width="1.8"/>'
                f'<polygon points="{x:.0f},{y - size + 4} {x + size - 4:.0f},{y} {x:.0f},{y + size - 4} {x - size + 4:.0f},{y}" fill="{col}" class="{"shine" if k == "legendary" else ""}"/>'
            )
            tc, wc = TEXT, col
        nodes.append(f"""
  <g>{node}
    <text x="{x:.0f}" y="{ty}" text-anchor="middle" font-family="{MONO}" font-size="9" font-weight="700" letter-spacing="1.4" fill="{wc}">{esc(q['when'])}</text>
    <text x="{x:.0f}" y="{ty + 15}" text-anchor="middle" font-family="{SERIF}" font-size="13" font-weight="700" fill="{tc}">{esc(q['title'])}</text>
    <text x="{x:.0f}" y="{ty + 29}" text-anchor="middle" font-family="{SANS}" font-size="10" fill="{MUTED}">{esc(q['sub'])}</text>
  </g>""")

    return f"""{svg_open(W, H, "Questline campaign map from September 2026 to March 2027 Software Developer Internship")}
  {frame(W, H, "ql")}
  <style>
    @keyframes flow {{ to {{ stroke-dashoffset: -28 }} }}
    @keyframes beacon {{ 0%,100% {{ transform: scale(.88); opacity:.9 }} 50% {{ transform: scale(1.25); opacity:.25 }} }}
    @keyframes shine {{ 0%,100% {{ opacity:1 }} 50% {{ opacity:.45 }} }}
    @media (prefers-reduced-motion: no-preference) {{
      .flow {{ stroke-dasharray: 3 11; animation: flow 1.2s linear infinite }}
      .beacon {{ transform-box: fill-box; transform-origin: center; animation: beacon 2.4s ease-in-out infinite }}
      .shine {{ animation: shine 2.2s ease-in-out infinite }}
    }}
  </style>

  <!-- Subtle Cartographic Contour Rings & Compass Watermark -->
  <g stroke="#1c2538" fill="none" stroke-width="0.7" opacity="0.55">
    <ellipse cx="260" cy="165" rx="180" ry="70"/>
    <ellipse cx="260" cy="165" rx="120" ry="44"/>
    <ellipse cx="640" cy="150" rx="160" ry="68"/>
  </g>

  {header(28, 24, 804, "CAMPAIGN MAP · QUESTLINE", "SEP 2026 → MAR 2027 INTERNSHIP")}

  <path d="{path}" fill="none" stroke="#1c2436" stroke-width="7" stroke-linecap="round"/>
  <path d="{path}" fill="none" stroke="{GOLD_DIM}" stroke-width="2.2" stroke-linecap="round" stroke-opacity="0.85"/>
  <path d="{path}" fill="none" stroke="#fff0b8" stroke-width="2" stroke-linecap="round" class="flow" stroke-opacity="0.75"/>

  <!-- Traveling Adventurer Wisp -->
  <circle r="4.5" fill="#fff3bf" opacity="0.95">
    <animateMotion dur="7.5s" repeatCount="indefinite" path="{path}"/>
  </circle>
  <circle r="9" fill="{GOLD}" opacity="0.28">
    <animateMotion dur="7.5s" repeatCount="indefinite" path="{path}"/>
  </circle>

  {''.join(nodes)}
</svg>
"""


# ---------------------------------------------------------------------------
# 6. THE FORGE: WEEKLY FLAME SPARKLINE + 26-WEEK HEATMAP (860 x 268)
# ---------------------------------------------------------------------------
def render_forge(d: dict, m: dict) -> str:
    W, H = 860, 268
    days = m["days"][-182:]
    if not days:
        days = [{"date": date.today().isoformat(), "count": 0}]
    first = date.fromisoformat(days[0]["date"])
    lead = (first.weekday() + 1) % 7  # Sunday-anchored weeks
    nz = sorted(x["count"] for x in days if x["count"] > 0)

    def q(p: float) -> int:
        return nz[min(len(nz) - 1, int(p * len(nz)))] if nz else 1

    t1, t2, t3 = q(0.25), q(0.5), q(0.8)
    pal = [
        ("#131926", "#1c2435"),
        ("#5c2d16", "#7a3b1c"),
        ("#b45309", "#d97706"),
        ("#e87a3d", "#f59e0b"),
        ("#f6d365", "#fff3bf"),
    ]
    cell, gap, ox, oy = 14, 4, 52, 104
    num_cols = (len(days) + lead - 1) // 7 + 1

    rects, labels = [], []
    week_totals = [0] * num_cols
    last_month = None
    created_str = d.get("created_at") or ""
    origin_col = None

    for i, x in enumerate(days):
        idx = i + lead
        col, row = idx // 7, idx % 7
        n = x["count"]
        week_totals[col] += n
        if created_str and x["date"] == created_str:
            origin_col = col
        lvl = 0 if n == 0 else 1 if n <= t1 else 2 if n <= t2 else 3 if n <= t3 else 4
        f, s = pal[lvl]
        px, py = ox + col * (cell + gap), oy + row * (cell + gap)
        cls = ' class="hot"' if lvl == 4 else ""
        dl = f' style="animation-delay:{(i % 9) * 0.25:.2f}s"' if lvl == 4 else ""
        rects.append(
            f'<rect x="{px}" y="{py}" width="{cell}" height="{cell}" rx="3" '
            f'fill="{f}" stroke="{s}" stroke-width="0.7"{cls}{dl}>'
            f'<title>{x["date"]}: {n} contributions</title></rect>'
        )
        dd = date.fromisoformat(x["date"])
        if dd.month != last_month and row == 0:
            labels.append(
                f'<text x="{px}" y="{oy - 7}" font-family="{MONO}" font-size="8.8" fill="{FAINT}">'
                f'{dd.strftime("%b").upper()}</text>'
            )
            last_month = dd.month

    for r, lab in ((1, "MON"), (3, "WED"), (5, "FRI")):
        labels.append(
            f'<text x="{ox - 8}" y="{oy + r * (cell + gap) + 10.5}" text-anchor="end" '
            f'font-family="{MONO}" font-size="8.2" fill="{FAINT}">{lab}</text>'
        )

    # Weekly Flame Output Sparkline Bars (y=60..86, baseline y=86)
    max_wk = max(week_totals) or 1
    spark_bars = []
    for c_idx, wt in enumerate(week_totals):
        bx = ox + c_idx * (cell + gap) + 2
        bh = 2 if wt == 0 else max(4, int(24 * math.sqrt(wt / max_wk)))
        by = 86 - bh
        bcol = "#1c2435" if wt == 0 else (GOLD if wt > max_wk * 0.45 else EMBER)
        spark_bars.append(
            f'<rect x="{bx}" y="{by}" width="{cell - 4}" height="{bh}" rx="1.5" fill="{bcol}" opacity="0.88"/>'
        )

    # Account Origin Marker (if created within the 26-week window)
    origin_svg = ""
    if origin_col is not None and origin_col > 1:
        mx = ox + origin_col * (cell + gap) - 2
        dt_disp = date.fromisoformat(created_str).strftime("%b %d").upper()
        origin_svg = f"""
  <line x1="{mx}" y1="58" x2="{mx}" y2="{oy + 7 * (cell + gap) - 2}" stroke="{GOLD}" stroke-width="1" stroke-dasharray="3 3" opacity="0.75"/>
  <rect x="{mx - 52}" y="53" width="104" height="15" rx="4" fill="#17130a" stroke="{GOLD_DIM}" stroke-width="0.9"/>
  <text x="{mx}" y="63.5" text-anchor="middle" font-family="{MONO}" font-size="7.6" font-weight="700" fill="{GOLD}">✦ JOINED {dt_disp}</text>"""

    grid_right = ox + num_cols * (cell + gap)
    total = sum(x["count"] for x in days)
    best = max(days, key=lambda x: x["count"])
    best_label = date.fromisoformat(best["date"]).strftime("%b %d") if best["count"] else "-"

    report = [
        ("SPARKS FORGED", fmt(total), "in 26 weeks"),
        ("BLAZING PEAK", f"{best['count']} sparks", f"on {best_label}"),
        ("FORGE PACE", f"{m['pace']:.1f} / day", f"{m['active']} active days"),
        ("FIRE KEPT", f"{m['current']}d streak", f"record {m['longest']}d"),
    ]
    rx = max(grid_right + 28, 560)
    rep_svg = "".join(
        f'<g transform="translate({rx},{68 + i * 44})">'
        f'<text y="0" font-family="{SANS}" font-size="8.4" font-weight="800" letter-spacing="1.4" fill="{MUTED}">{a}</text>'
        f'<text y="19" font-family="{SERIF}" font-size="16.5" font-weight="700" fill="{GOLD}">{esc(b)}</text>'
        f'<text x="{W - 28 - rx}" y="19" text-anchor="end" font-family="{MONO}" font-size="9" fill="{FAINT}">{esc(c)}</text>'
        f'</g>'
        for i, (a, b, c) in enumerate(report)
    )
    legend = "".join(
        f'<rect x="{ox + 42 + j * 18}" y="{H - 29}" width="12" height="10" rx="2.5" fill="{f}" stroke="{s}" stroke-width="0.7"/>'
        for j, (f, s) in enumerate(pal)
    )

    return f"""{svg_open(W, H, f"The Forge: {total} contributions over the last 26 weeks")}
  {frame(W, H, "fg", EMBER)}
  <style>
    @keyframes emberPulse {{ 0%,100% {{ opacity:1 }} 50% {{ opacity:.58 }} }}
    .hot {{ animation: emberPulse 2.3s ease-in-out infinite }}
  </style>
  {header(28, 24, 804, "THE FORGE · WEEKLY OUTPUT & 26-WEEK EMBER HEATMAP", "UPDATED " + d["updated"], EMBER)}

  <text x="{ox - 8}" y="83" text-anchor="end" font-family="{MONO}" font-size="7.5" fill="{FAINT}">WK</text>
  {''.join(spark_bars)}
  {''.join(labels)}
  {''.join(rects)}
  {origin_svg}

  <text x="{ox}" y="{H - 20.5}" font-family="{MONO}" font-size="8.8" fill="{FAINT}">COLD</text>
  {legend}
  <text x="{ox + 42 + 5 * 18 + 5}" y="{H - 20.5}" font-family="{MONO}" font-size="8.8" fill="{GOLD}">BLAZING</text>

  <line x1="{rx - 16}" y1="58" x2="{rx - 16}" y2="{H - 22}" stroke="{GOLD_DIM}" stroke-opacity="0.22"/>
  {rep_svg}
</svg>
"""


# ---------------------------------------------------------------------------
# 7. LIVE ADVENTURE LOG (860 x dynamic)
# ---------------------------------------------------------------------------
def render_log(d: dict) -> str:
    ev = d["events"] or [{"tag": "IDLE", "color": FAINT, "repo": "-", "text": "Resting at camp", "ago": ""}]
    W = 860
    H = 74 + len(ev) * 35 + 16
    rows = []
    for i, e in enumerate(ev):
        y = 66 + i * 35
        rows.append(f"""
  <g transform="translate(28,{y})">
    <rect width="804" height="29" rx="6" fill="{'#111827' if i % 2 == 0 else '#0d1320'}" stroke="#1e283a" stroke-width="0.8"/>
    <rect x="8" y="5.5" width="54" height="18" rx="4" fill="#090c12" stroke="{e['color']}" stroke-width="0.9"/>
    <text x="35" y="18" text-anchor="middle" font-family="{MONO}" font-size="9.2" font-weight="700" fill="{e['color']}">{esc(e['tag'])}</text>
    <text x="74" y="18.5" font-family="{MONO}" font-size="11" font-weight="700" fill="{GOLD}">{esc(trunc(e['repo'], 23))}</text>
    <text x="262" y="18.5" font-family="{SANS}" font-size="11.4" fill="#d8dee9">{esc(trunc(e['text'], 68))}</text>
    <text x="792" y="18.5" text-anchor="end" font-family="{MONO}" font-size="9.8" fill="{FAINT}">{esc(e['ago'])}</text>
  </g>""")
    return f"""{svg_open(W, H, "Live Adventure Log: recent public commits and pull requests")}
  {frame(W, H, "lg")}
  {header(28, 24, 804, "ADVENTURE LOG · RECENT ENCOUNTERS", "AUTO-REFRESHED EVERY 6H", "#4fd1a5", True)}
  {''.join(rows)}
</svg>
"""


# ---------------------------------------------------------------------------
# 8. PLAYABLE MINI-ENCOUNTER BOSS SCENE (860 x 214)
# ---------------------------------------------------------------------------
def render_encounter(m: dict) -> str:
    W, H = 860, 214
    return f"""{svg_open(W, H, "Boss Encounter: Samuel vs. The Shade of Cloud Bloat and Forgetting. Choose an action below in the README!")}
  {frame(W, H, "en", "#b47cff")}
  <defs>
    <radialGradient id="boss-aura" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#9333ea" stop-opacity="0.38"/>
      <stop offset="60%" stop-color="#e11d48" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#000" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hero-aura" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{GOLD}" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="{GOLD}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <style>
    @keyframes hoverHero {{ 0%,100% {{ transform: translateY(0) }} 50% {{ transform: translateY(-5px) }} }}
    @keyframes hoverBoss {{ 0%,100% {{ transform: translateY(0) scale(1) }} 50% {{ transform: translateY(-7px) scale(1.03) }} }}
    @keyframes promptPulse {{ 0%,100% {{ opacity: 1 }} 50% {{ opacity: 0.45 }} }}
    @media (prefers-reduced-motion: no-preference) {{
      .hero-sp {{ animation: hoverHero 2.8s ease-in-out infinite }}
      .boss-sp {{ transform-origin: 580px 125px; animation: hoverBoss 3.1s ease-in-out infinite }}
      .cta-p {{ animation: promptPulse 1.9s ease-in-out infinite }}
    }}
  </style>

  {header(28, 22, 804, "DUNGEON ENCOUNTER · TURN 1", "INTERACTIVE — PICK A MOVE BELOW", "#b47cff", True)}

  <!-- LEFT: HERO HUD & ARTIFICER RELICS -->
  <g transform="translate(36, 66)">
    <rect width="234" height="78" rx="8" fill="#090d16" stroke="{GOLD_DIM}" stroke-width="1.1"/>
    <text x="14" y="21" font-family="{SERIF}" font-size="14" font-weight="700" fill="{GOLD}">SAMUEL</text>
    <text x="220" y="21" text-anchor="end" font-family="{MONO}" font-size="9" font-weight="700" fill="{MUTED}">LVL {m['level']}</text>
    <text x="14" y="39" font-family="{MONO}" font-size="8.5" fill="{MUTED}">HP</text>
    <rect x="34" y="32" width="186" height="7" rx="3.5" fill="#172030"/>
    <rect x="34" y="32" width="186" height="7" rx="3.5" fill="{EMERALD}"/>
    <text x="14" y="56" font-family="{MONO}" font-size="8.5" fill="{MUTED}">MP</text>
    <rect x="34" y="49" width="186" height="7" rx="3.5" fill="#172030"/>
    <rect x="34" y="49" width="186" height="7" rx="3.5" fill="{STEEL_BLUE}"/>
    <text x="14" y="70" font-family="{MONO}" font-size="8" fill="#7ee2a8">BUFFS: OFFLINE WARD · RUST SHIELD</text>
  </g>

  <!-- Hero Floating Grimoire & Shield Sprite -->
  <g class="hero-sp">
    <circle cx="318" cy="112" r="36" fill="url(#hero-aura)"/>
    <polygon points="318,82 340,94 336,124 318,136 300,124 296,94" fill="#131c2e" stroke="{GOLD}" stroke-width="1.8"/>
    <text x="318" y="117" text-anchor="middle" font-family="'Times New Roman', 'Arial Hebrew', serif" font-size="24" font-weight="700" fill="{GOLD_BRIGHT}">\u05d0</text>
  </g>

  <!-- CENTER CLASH -->
  <g transform="translate(430, 112)">
    <polygon points="0,-18 18,0 0,18 -18,0" fill="#121726" stroke="{GOLD_DIM}" stroke-width="1.2"/>
    <text y="4" text-anchor="middle" font-family="{SERIF}" font-size="11" font-weight="700" fill="{GOLD}">VS</text>
  </g>

  <!-- Boss Floating Shade Specter -->
  <g class="boss-sp">
    <circle cx="542" cy="112" r="42" fill="url(#boss-aura)"/>
    <path d="M542 74 C564 74, 574 92, 570 116 C568 128, 576 138, 566 144 C558 138, 552 146, 542 140 C532 146, 526 138, 518 144 C508 138, 516 128, 514 116 C510 92, 520 74, 542 74 Z" fill="#170f29" stroke="#b47cff" stroke-width="1.6"/>
    <!-- Glowing Demon Eyes -->
    <ellipse cx="533" cy="103" rx="4.5" ry="2.6" fill="#f43f5e"/>
    <ellipse cx="551" cy="103" rx="4.5" ry="2.6" fill="#f43f5e"/>
  </g>

  <!-- RIGHT: BOSS HUD -->
  <g transform="translate(590, 66)">
    <rect width="234" height="78" rx="8" fill="#120b1d" stroke="#8a3ffc" stroke-width="1.1"/>
    <text x="14" y="21" font-family="{SERIF}" font-size="13" font-weight="700" fill="#e4ccff">SHADE OF BLOAT</text>
    <text x="220" y="21" text-anchor="end" font-family="{MONO}" font-size="8.8" font-weight="700" fill="#f43f5e">BOSS</text>
    <text x="14" y="39" font-family="{MONO}" font-size="8.5" fill="{MUTED}">HP</text>
    <rect x="34" y="32" width="186" height="7" rx="3.5" fill="#1f1630"/>
    <rect x="34" y="32" width="186" height="7" rx="3.5" fill="#e11d48"/>
    <text x="14" y="55" font-family="{MONO}" font-size="8.2" fill="#d8b4fe">TRAITS: CLOUD LOCK-IN · TRACKERS</text>
    <text x="14" y="70" font-family="{MONO}" font-size="8.2" fill="{GOLD}">WEAK TO: LOCAL-FIRST CRAFT</text>
  </g>

  <!-- Bottom Action Prompt -->
  <rect x="190" y="166" width="480" height="26" rx="13" fill="#090c14" stroke="{GOLD_DIM}" stroke-width="1"/>
  <text x="430" y="182.5" text-anchor="middle" font-family="{MONO}" font-size="10" font-weight="700" letter-spacing="1" fill="{GOLD}" class="cta-p">
    ▼  SELECT YOUR COMBAT ACTION BELOW TO STRIKE  ▼
  </text>
</svg>
"""


# ---------------------------------------------------------------------------
# 9. SAVE POINT BONFIRE FOOTER (860 x 132)
# ---------------------------------------------------------------------------
def render_footer(m: dict) -> str:
    W, H = 860, 132
    return f"""{svg_open(W, H, "Save Point Reached — Progress Saved")}
  {frame(W, H, "fp")}
  <defs>
    <radialGradient id="hearth" cx="50%" cy="62%" r="48%">
      <stop offset="0%" stop-color="#ff9922" stop-opacity="0.45"/>
      <stop offset="55%" stop-color="#d9480f" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#d9480f" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="fire-g" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stop-color="#d9480f"/>
      <stop offset="55%" stop-color="#f59f00"/>
      <stop offset="100%" stop-color="#fff3bf"/>
    </linearGradient>
  </defs>
  <style>
    @keyframes campFlicker {{
      0%, 100% {{ transform: scale(1,1) }}
      30% {{ transform: scale(.95,1.08) }}
      65% {{ transform: scale(1.04,.93) }}
    }}
    @keyframes sparkUp {{
      0% {{ transform: translateY(0); opacity: 0 }}
      25% {{ opacity: .95 }}
      100% {{ transform: translateY(-34px); opacity: 0 }}
    }}
    .camp {{ transform-origin: 430px 72px; animation: campFlicker 1.5s ease-in-out infinite }}
    .sp1 {{ animation: sparkUp 2.4s linear infinite }}
    .sp2 {{ animation: sparkUp 2.9s linear infinite .9s }}
    .sp3 {{ animation: sparkUp 2.6s linear infinite 1.6s }}
  </style>

  <ellipse cx="430" cy="68" rx="145" ry="52" fill="url(#hearth)"/>

  <text x="195" y="60" text-anchor="middle" font-family="{SERIF}" font-size="14" font-weight="700" letter-spacing="2.4" fill="{GOLD}">
    ★  SAVE POINT REACHED
  </text>
  <text x="195" y="81" text-anchor="middle" font-family="{MONO}" font-size="10.2" fill="{MUTED}">
    SLOT 01 · LVL {m['level']} {esc(m['rank'].upper())}
  </text>

  <g>
    <rect x="411" y="74" width="38" height="7" rx="3" transform="rotate(14 430 77)" fill="#5c3a21" stroke="#3b2312"/>
    <rect x="411" y="74" width="38" height="7" rx="3" transform="rotate(-14 430 77)" fill="#704728" stroke="#3b2312"/>
    <ellipse cx="410" cy="82" rx="5.5" ry="3.5" fill="#4a5568"/>
    <ellipse cx="422" cy="84" rx="6" ry="3.5" fill="#718096"/>
    <ellipse cx="437" cy="84" rx="6" ry="3.5" fill="#4a5568"/>
    <ellipse cx="450" cy="82" rx="5.5" ry="3.5" fill="#718096"/>
    <g class="camp">
      <path d="M430 38 C440 52, 444 63, 439 74 C435 78, 425 78, 421 74 C416 63, 420 52, 430 38 Z" fill="url(#fire-g)"/>
      <path d="M430 51 C435 59, 437 67, 434 73 C432 75, 428 75, 426 73 C423 67, 425 59, 430 51 Z" fill="#fff9db"/>
    </g>
    <circle cx="425" cy="44" r="1.5" fill="#ffd43b" class="sp1"/>
    <circle cx="436" cy="48" r="1.3" fill="#ff922b" class="sp2"/>
    <circle cx="430" cy="40" r="1.2" fill="#fff3bf" class="sp3"/>
  </g>

  <text x="665" y="60" text-anchor="middle" font-family="{SERIF}" font-size="14" font-weight="700" letter-spacing="2.4" fill="{GOLD}">
    PROGRESS SAVED  ★
  </text>
  <text x="665" y="81" text-anchor="middle" font-family="{MONO}" font-size="10.2" fill="{MUTED}">
    LONGUEUIL, QC · @SamuelRosengarten
  </text>
</svg>
"""


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--demo", action="store_true", help="render offline sample data")
    args = ap.parse_args()

    if args.demo:
        data = demo_data()
    else:
        try:
            data = fetch_live()
        except (urllib.error.URLError, RuntimeError, KeyError, ValueError) as exc:
            print(f"Fetch failed ({exc}); leaving existing SVGs untouched.", file=sys.stderr)
            return 0

    m = metrics(data)
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    outputs = {
        "hero.svg": render_hero(m),
        "character-sheet.svg": render_character_sheet(data, m),
        "grimoire.svg": render_grimoire(),
        "questline.svg": render_questline(),
        "forge.svg": render_forge(data, m),
        "adventure-log.svg": render_log(data),
        "encounter.svg": render_encounter(m),
        "footer-savepoint.svg": render_footer(m),
    }
    for name, svg in outputs.items():
        (ASSETS / name).write_text(svg, encoding="utf-8")

    for c in CARDS:
        langs = data["repo_langs"].get(c.get("repo", ""), None) if c.get("repo") else None
        (CARDS_DIR / f"{c['slug']}.svg").write_text(render_card(c, langs or None), encoding="utf-8")

    print(
        f"@{USERNAME}: LVL {m['level']} {m['rank']} · {m['xp']:,} XP · "
        f"{data['total']} contributions · streak {m['current']}d (max {m['longest']}d) · "
        f"{len(outputs) + len(CARDS)} SVGs forged"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
