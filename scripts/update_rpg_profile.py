#!/usr/bin/env python3
"""Live RPG GitHub Profile Engine for @SamuelRosengarten.

Fetches live GitHub activity via the GraphQL & REST APIs (using only Python's
standard library — zero pip installs required) and renders three animated
Obsidian & Burnished Gold RPG SVGs:

  1. assets/character-sheet.svg  — Live Level, Rank, XP bar & Attributes
  2. assets/ember-heatmap.svg    — 26-week Contribution Dungeon Ember Heatmap
  3. assets/adventure-log.svg    — Live RPG Combat / Commit Log

Usage:
  GITHUB_TOKEN=... GITHUB_USERNAME=SamuelRosengarten python3 scripts/update_rpg_profile.py
  python3 scripts/update_rpg_profile.py --demo   # Offline preview mode
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import html
import json
import math
import os
from pathlib import Path
import sys
import urllib.error
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "SamuelRosengarten")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"


# ---------------------------------------------------------------------------
# GitHub API Helpers (stdlib only)
# ---------------------------------------------------------------------------

def _api_request(url: str, payload: dict | None = None) -> dict | list:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-rpg-profile-bot",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_github_data(username: str) -> dict:
    """Fetch contributions, repos, languages, and recent events from GitHub."""
    # 1. GraphQL: contributions calendar + totals
    query = """
    query($login: String!) {
      user(login: $login) {
        followers { totalCount }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
          totalCount
          nodes {
            name
            stargazerCount
            primaryLanguage { name }
          }
        }
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          totalPullRequestReviewContributions
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
      }
    }
    """
    gql = _api_request(
        "https://api.github.com/graphql",
        payload={"query": query, "variables": {"login": username}},
    )
    if "errors" in gql:
        raise RuntimeError(f"GitHub GraphQL error: {gql['errors']}")
    user = gql["data"]["user"]
    contrib = user["contributionsCollection"]
    cal = contrib["contributionCalendar"]

    days = [
        day
        for week in cal["weeks"]
        for day in week["contributionDays"]
    ]
    repos = user["repositories"]["nodes"]
    total_stars = sum(r.get("stargazerCount", 0) for r in repos)
    lang_counts: dict[str, int] = {}
    for r in repos:
        lang = (r.get("primaryLanguage") or {}).get("name")
        if lang:
            lang_counts[lang] = lang_counts.get(lang, 0) + 1

    # 2. REST: recent public events for the Adventure Log
    try:
        events = _api_request(
            f"https://api.github.com/users/{username}/events/public?per_page=30"
        )
    except urllib.error.URLError:
        events = []

    adventures = parse_adventure_log(events)

    return {
        "username": username,
        "commits": contrib["totalCommitContributions"],
        "prs": contrib["totalPullRequestContributions"],
        "issues": contrib["totalIssueContributions"],
        "reviews": contrib["totalPullRequestReviewContributions"],
        "total_contributions": cal["totalContributions"],
        "repos": user["repositories"]["totalCount"],
        "stars": total_stars,
        "followers": user["followers"]["totalCount"],
        "languages": lang_counts,
        "days": days,
        "adventures": adventures,
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def build_demo_data(username: str) -> dict:
    """Deterministic offline preview data (used for local testing & initial render)."""
    today = datetime.now(timezone.utc).date()
    days = []
    # Build 26 weeks (182 days) of realistic indie-dev cadence
    start = today - timedelta(days=181)
    for i in range(182):
        d = start + timedelta(days=i)
        # Organic wave + bursty shipping sprints
        wave = math.sin(i * 0.23) + math.cos(i * 0.11)
        if i > 155:
            count = int(max(1, round(3 + 4 * abs(math.sin(i * 0.7)))))
        elif wave > 0.7:
            count = int(round(3 + (i % 6)))
        elif wave > -0.1:
            count = (i % 3) + 1
        else:
            count = 0 if (i % 4 != 0) else 1
        days.append({"date": d.isoformat(), "contributionCount": count})

    return {
        "username": username,
        "commits": 342,
        "prs": 28,
        "issues": 19,
        "reviews": 14,
        "total_contributions": sum(d["contributionCount"] for d in days),
        "repos": 9,
        "stars": 24,
        "followers": 18,
        "languages": {"Dart": 3, "TypeScript": 3, "Python": 2, "Swift": 1},
        "days": days,
        "adventures": [
            {
                "icon": "⚔️",
                "tag": "PUSH",
                "color": "#4fd1a5",
                "repo": "SynapseOS",
                "text": "Optimize on-device inference cache & memory footprint",
                "ago": "2h ago",
            },
            {
                "icon": "🏆",
                "tag": "SHIP",
                "color": "#f0c75e",
                "repo": "AlefDelve",
                "text": "Release iOS update — VoiceOver & Relaxed mode polish",
                "ago": "1d ago",
            },
            {
                "icon": "🛡️",
                "tag": "PR",
                "color": "#63b3ed",
                "repo": "SamuelRosengarten",
                "text": "Automate RPG Character Sheet & Ember Heatmap engine",
                "ago": "2d ago",
            },
            {
                "icon": "📜",
                "tag": "LORE",
                "color": "#b794f4",
                "repo": "ChaosCenturies",
                "text": "Draft Era IV faction timelines and codex cross-links",
                "ago": "4d ago",
            },
            {
                "icon": "✨",
                "tag": "STAR",
                "color": "#e87a3d",
                "repo": "icons_plus",
                "text": "Community open-source icon pack contribution",
                "ago": "6d ago",
            },
        ],
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def _relative_time(iso_ts: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
        delta = datetime.now(timezone.utc) - dt
        secs = max(0, int(delta.total_seconds()))
        if secs < 3600:
            return f"{max(1, secs // 60)}m ago"
        if secs < 86400:
            return f"{secs // 3600}h ago"
        return f"{secs // 86400}d ago"
    except ValueError:
        return "recent"


def parse_adventure_log(events: list[dict], limit: int = 5) -> list[dict]:
    """Convert raw GitHub events into RPG Adventure Log entries."""
    entries: list[dict] = []
    for ev in events:
        etype = ev.get("type", "")
        repo_full = (ev.get("repo") or {}).get("name", "")
        repo = repo_full.split("/")[-1] if "/" in repo_full else repo_full
        payload = ev.get("payload") or {}
        ago = _relative_time(ev.get("created_at", ""))

        if etype == "PushEvent":
            commits = payload.get("commits") or []
            if commits:
                msg = commits[-1].get("message", "").splitlines()[0].strip()
                n = len(commits)
                text = msg if msg else f"Pushed {n} commit{'s' if n != 1 else ''}"
            else:
                text = "Pushed new commits to branch"
            entries.append({
                "icon": "⚔️",
                "tag": "PUSH",
                "color": "#4fd1a5",
                "repo": repo,
                "text": text,
                "ago": ago,
            })
        elif etype == "PullRequestEvent":
            pr = payload.get("pull_request") or {}
            action = payload.get("action", "updated")
            title = pr.get("title", "Pull request")
            entries.append({
                "icon": "🛡️",
                "tag": "PR",
                "color": "#63b3ed",
                "repo": repo,
                "text": f"{action.capitalize()}: {title}",
                "ago": ago,
            })
        elif etype == "ReleaseEvent":
            rel = payload.get("release") or {}
            tag_name = rel.get("tag_name") or rel.get("name") or "new release"
            entries.append({
                "icon": "🏆",
                "tag": "SHIP",
                "color": "#f0c75e",
                "repo": repo,
                "text": f"Published release {tag_name}",
                "ago": ago,
            })
        elif etype == "CreateEvent":
            ref_type = payload.get("ref_type", "repository")
            ref = payload.get("ref") or repo
            entries.append({
                "icon": "📜",
                "tag": "FORGE",
                "color": "#b794f4",
                "repo": repo,
                "text": f"Created {ref_type} {ref}",
                "ago": ago,
            })
        elif etype == "IssuesEvent":
            issue = payload.get("issue") or {}
            action = payload.get("action", "updated")
            entries.append({
                "icon": "🔥",
                "tag": "QUEST",
                "color": "#e87a3d",
                "repo": repo,
                "text": f"{action.capitalize()} issue: {issue.get('title', '')}",
                "ago": ago,
            })

        if len(entries) >= limit:
            break

    if not entries:
        entries.append({
            "icon": "⚔️",
            "tag": "READY",
            "color": "#f0c75e",
            "repo": USERNAME,
            "text": "Standing by at the hearth — next quest loading",
            "ago": "now",
        })
    return entries


# ---------------------------------------------------------------------------
# RPG Math: Level, Rank, XP & Streaks
# ---------------------------------------------------------------------------

def compute_rpg_metrics(data: dict) -> dict:
    xp = (
        data["commits"] * 12
        + data["prs"] * 60
        + data["issues"] * 30
        + data["reviews"] * 40
        + data["stars"] * 120
        + data["repos"] * 80
    )
    level = max(1, int(math.floor((xp / 180.0) ** 0.58)) + 1)
    curr_floor = int(round(((level - 1) ** (1 / 0.58)) * 180.0)) if level > 1 else 0
    next_ceil = int(round((level ** (1 / 0.58)) * 180.0))
    span = max(1, next_ceil - curr_floor)
    xp_progress = max(0.08, min(1.0, (xp - curr_floor) / span))

    ranks = [
        (5, "CODE APPRENTICE"),
        (12, "RUNE ENGINEER"),
        (20, "DUNGEON ARCHITECT"),
        (30, "INDIE ARCHMAGE"),
        (45, "MYTHIC FORGEMASTER"),
        (999, "ELDER WORLDWEAVER"),
    ]
    rank = next(title for cap, title in ranks if level <= cap)

    # Streaks from contribution calendar
    days = data["days"]
    longest_streak = 0
    cur = 0
    for d in days:
        if d["contributionCount"] > 0:
            cur += 1
            longest_streak = max(longest_streak, cur)
        else:
            cur = 0

    current_streak = 0
    for d in reversed(days):
        if d["contributionCount"] > 0:
            current_streak += 1
        elif current_streak == 0:
            # Allow today to still be 0 if user hasn't pushed yet today
            continue
        else:
            break

    # Dynamic attribute scores (anchored in real craft + live velocity)
    velocity_score = min(99, 76 + int(min(23, data["commits"] / 18)))
    shipping_score = min(99, 82 + int(min(17, (data["prs"] + data["repos"]) / 2.5)))
    impact_score = min(99, 80 + int(min(19, (data["stars"] + data["followers"]) / 2.2)))

    return {
        "xp": xp,
        "level": level,
        "next_ceil": next_ceil,
        "xp_progress": xp_progress,
        "rank": rank,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "attributes": [
            ("Mobile & App Craft", 94, "bar-emerald", "#4fd1a5"),
            ("Local-First AI & Systems", 91, "bar-azure", "#63b3ed"),
            ("Shipping Velocity (Live)", velocity_score, "bar-emerald", "#4fd1a5"),
            ("UI / UX & Accessibility", 93, "bar-violet", "#b794f4"),
            ("Open-Source & Impact", impact_score, "bar-violet", "#b794f4"),
            ("Privacy & Craftsmanship", max(95, shipping_score), "bar-gold", "#f6d365"),
        ],
    }


def _truncate(text: str, max_len: int) -> str:
    clean = " ".join(text.split())
    if len(clean) <= max_len:
        return clean
    return clean[: max_len - 1].rstrip() + "…"


# ---------------------------------------------------------------------------
# SVG Renderers
# ---------------------------------------------------------------------------

def render_character_sheet_svg(data: dict, rpg: dict) -> str:
    xp_width = int(round(804 * rpg["xp_progress"]))
    bars_svg = []
    for idx, (label, score, grad_id, color) in enumerate(rpg["attributes"]):
        y_text = 48 + idx * 31
        y_bar = 38 + idx * 31
        bar_w = int(round(174 * (score / 100.0)))
        bars_svg.append(
            f'      <text x="0" y="{y_text}" fill="#d8dee9" font-weight="500">{html.escape(label)}</text>\n'
            f'      <rect x="164" y="{y_bar}" width="174" height="10" rx="5" fill="#1c2333"/>\n'
            f'      <rect x="164" y="{y_bar}" width="{bar_w}" height="10" rx="5" fill="url(#{grad_id})"/>\n'
            f'      <text x="380" y="{y_text}" text-anchor="end" font-family="\'SFMono-Regular\', Consolas, monospace" '
            f'font-size="11.5" font-weight="700" fill="{color}">{score}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 330" width="860" height="330" role="img" aria-label="Live RPG Character Sheet — Samuel Rosengarten">
  <defs>
    <linearGradient id="card-bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0e121b"/>
      <stop offset="100%" stop-color="#131926"/>
    </linearGradient>
    <linearGradient id="border-gold" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#8b6914"/>
      <stop offset="50%" stop-color="#e8be5a"/>
      <stop offset="100%" stop-color="#6e5214"/>
    </linearGradient>
    <linearGradient id="bar-emerald" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#1f9d74"/>
      <stop offset="100%" stop-color="#4fd1a5"/>
    </linearGradient>
    <linearGradient id="bar-azure" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#2b6cb0"/>
      <stop offset="100%" stop-color="#63b3ed"/>
    </linearGradient>
    <linearGradient id="bar-violet" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#6b46c1"/>
      <stop offset="100%" stop-color="#b794f4"/>
    </linearGradient>
    <linearGradient id="bar-gold" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#c98218"/>
      <stop offset="100%" stop-color="#f6d365"/>
    </linearGradient>
    <linearGradient id="xp-grad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#7c3aed"/>
      <stop offset="55%" stop-color="#c084fc"/>
      <stop offset="100%" stop-color="#f0c75e"/>
    </linearGradient>
    <linearGradient id="shimmer-grad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="50%" stop-color="#ffffff" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="xp-clip">
      <rect x="28" y="284" width="{xp_width}" height="12" rx="6"/>
    </clipPath>
  </defs>

  <style>
    @keyframes shimmer {{
      0% {{ transform: translateX(-180px); }}
      100% {{ transform: translateX(840px); }}
    }}
    @keyframes pulseDot {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.4; }}
    }}
    .xp-shimmer {{ animation: shimmer 3.2s ease-in-out infinite; }}
    .status-dot {{ animation: pulseDot 2s ease-in-out infinite; }}
  </style>

  <rect x="1" y="1" width="858" height="328" rx="14" fill="url(#card-bg)" stroke="url(#border-gold)" stroke-width="1.8"/>
  <rect x="9" y="9" width="842" height="312" rx="9" fill="none" stroke="#c9a227" stroke-width="0.6" stroke-opacity="0.35"/>

  <g fill="#e8be5a" opacity="0.8">
    <circle cx="20" cy="20" r="2.2"/>
    <circle cx="840" cy="20" r="2.2"/>
    <circle cx="20" cy="310" r="2.2"/>
    <circle cx="840" cy="310" r="2.2"/>
  </g>

  <line x1="422" y1="30" x2="422" y2="254" stroke="#2d3748" stroke-width="1.2" stroke-dasharray="4 4"/>

  <!-- LEFT PANEL -->
  <g transform="translate(28, 32)">
    <polygon points="6,1 12,7 6,13 0,7" fill="#f0c75e"/>
    <text x="20" y="12" font-family="'Segoe UI', -apple-system, sans-serif" font-size="13" font-weight="700" letter-spacing="2.2" fill="#f0c75e">
      CHARACTER SHEET
    </text>
    <rect x="294" y="-2" width="72" height="19" rx="4" fill="#1a2130" stroke="#c9a227" stroke-width="0.8"/>
    <text x="330" y="11" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace" font-size="10.5" font-weight="700" fill="#f0c75e">
      LVL {rpg["level"]}
    </text>
    <line x1="0" y1="22" x2="366" y2="22" stroke="#c9a227" stroke-width="0.8" stroke-opacity="0.4"/>

    <g font-family="'SFMono-Regular', Consolas, monospace" font-size="12.5">
      <text x="0" y="50" fill="#7d8590" font-weight="600">NAME</text>
      <text x="108" y="50" fill="#f0f6fc" font-weight="700" font-family="'Segoe UI', -apple-system, sans-serif">Samuel Rosengarten</text>

      <text x="0" y="80" fill="#7d8590" font-weight="600">CLASS</text>
      <text x="108" y="80" fill="#e6edf3" font-family="'Segoe UI', -apple-system, sans-serif">Full-Stack &amp; Indie App Architect</text>

      <text x="0" y="110" fill="#7d8590" font-weight="600">REALM</text>
      <text x="108" y="110" fill="#e6edf3" font-family="'Segoe UI', -apple-system, sans-serif">Quebec, Canada</text>

      <text x="0" y="140" fill="#7d8590" font-weight="600">LOOT</text>
      <text x="108" y="140" fill="#c9d1d9" font-family="'Segoe UI', -apple-system, sans-serif">{data["commits"]:,} Commits · {data["prs"]} PRs · {data["stars"]} ★</text>

      <text x="0" y="170" fill="#7d8590" font-weight="600">QUESTS</text>
      <text x="108" y="170" fill="#f0c75e" font-weight="600" font-family="'Segoe UI', -apple-system, sans-serif">Alef Delve · Synapse OS · Chaos Centuries</text>

      <text x="0" y="200" fill="#7d8590" font-weight="600">STATUS</text>
      <circle cx="114" cy="196" r="4" fill="#2ecc71" class="status-dot"/>
      <text x="126" y="200" fill="#56d364" font-weight="600" font-family="'Segoe UI', -apple-system, sans-serif">Auto-Synced Live via GitHub Actions</text>
    </g>
  </g>

  <!-- RIGHT PANEL -->
  <g transform="translate(450, 32)">
    <polygon points="6,1 12,7 6,13 0,7" fill="#e87a3d"/>
    <text x="20" y="12" font-family="'Segoe UI', -apple-system, sans-serif" font-size="13" font-weight="700" letter-spacing="2.2" fill="#f0c75e">
      ATTRIBUTES
    </text>
    <line x1="0" y1="22" x2="380" y2="22" stroke="#c9a227" stroke-width="0.8" stroke-opacity="0.4"/>

    <g font-family="'Segoe UI', -apple-system, sans-serif" font-size="12">
{chr(10).join(bars_svg)}
    </g>
  </g>

  <!-- BOTTOM LIVE XP BAR -->
  <line x1="28" y1="264" x2="832" y2="264" stroke="#232c3d" stroke-width="1"/>
  <text x="28" y="278" font-family="'SFMono-Regular', Consolas, monospace" font-size="10.5" font-weight="700" letter-spacing="1.2" fill="#9ca3af">
    RANK · {html.escape(rpg["rank"])} (LVL {rpg["level"]})
  </text>
  <text x="832" y="278" text-anchor="end" font-family="'SFMono-Regular', Consolas, monospace" font-size="10.5" font-weight="600" fill="#f0c75e">
    XP {rpg["xp"]:,} / {rpg["next_ceil"]:,} · SYNCED {html.escape(data["updated_at"])}
  </text>

  <rect x="28" y="284" width="804" height="12" rx="6" fill="#1a2130" stroke="#2d3748" stroke-width="0.8"/>
  <rect x="28" y="284" width="{xp_width}" height="12" rx="6" fill="url(#xp-grad)"/>
  <g clip-path="url(#xp-clip)">
    <rect x="28" y="284" width="140" height="12" fill="url(#shimmer-grad)" class="xp-shimmer"/>
  </g>
</svg>
'''


def render_ember_heatmap_svg(data: dict, rpg: dict) -> str:
    """Render last 26 weeks of GitHub contributions as glowing Dungeon Embers."""
    days = data["days"][-182:]  # last 26 weeks
    while len(days) < 182:
        days.insert(0, {"date": "", "contributionCount": 0})

    # Color ramp: cold stone -> dim coal -> amber ember -> torch flame -> blazing gold
    def ember_color(c: int) -> tuple[str, str]:
        if c == 0:
            return "#161c28", "#1f2738"
        if c <= 2:
            return "#5c2d16", "#7a3b1c"
        if c <= 4:
            return "#b45309", "#d97706"
        if c <= 7:
            return "#e87a3d", "#f59e0b"
        return "#f6d365", "#fff3bf"

    cells = []
    # 26 columns x 7 rows; tile 20x15 with 5px gap -> 26*25 = 650px wide
    start_x = 105
    start_y = 66
    cell_w, cell_h, gap_x, gap_y = 20, 14, 5, 5

    for idx, d in enumerate(days):
        col = idx // 7
        row = idx % 7
        x = start_x + col * (cell_w + gap_x)
        y = start_y + row * (cell_h + gap_y)
        fill, stroke = ember_color(d["contributionCount"])
        glow_attr = ' filter="url(#ember-glow)"' if d["contributionCount"] >= 8 else ""
        cells.append(
            f'    <rect x="{x}" y="{y}" width="{cell_w}" height="{cell_h}" rx="3.5" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="0.7"{glow_attr}/>'
        )

    day_labels = [(0, "Mon"), (2, "Wed"), (4, "Fri"), (6, "Sun")]
    day_svg = [
        f'    <text x="92" y="{start_y + r * (cell_h + gap_y) + 11}" text-anchor="end" '
        f'font-family="\'SFMono-Regular\', Consolas, monospace" font-size="10" fill="#7d8590">{lbl}</text>'
        for r, lbl in day_labels
    ]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 236" width="860" height="236" role="img" aria-label="Dungeon Ember Contribution Heatmap — Samuel Rosengarten">
  <defs>
    <linearGradient id="eh-bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0e121b"/>
      <stop offset="100%" stop-color="#131926"/>
    </linearGradient>
    <linearGradient id="eh-border" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#8b6914"/>
      <stop offset="50%" stop-color="#e8be5a"/>
      <stop offset="100%" stop-color="#6e5214"/>
    </linearGradient>
    <filter id="ember-glow" x="-30%" y="-30%" width="160%" height="160%">
      <feDropShadow dx="0" dy="0" stdDeviation="2.2" flood-color="#f6d365" flood-opacity="0.65"/>
    </filter>
  </defs>

  <rect x="1" y="1" width="858" height="234" rx="14" fill="url(#eh-bg)" stroke="url(#eh-border)" stroke-width="1.6"/>
  <rect x="9" y="9" width="842" height="218" rx="9" fill="none" stroke="#c9a227" stroke-width="0.6" stroke-opacity="0.35"/>

  <!-- Header -->
  <g transform="translate(28, 28)">
    <polygon points="6,1 12,7 6,13 0,7" fill="#e87a3d"/>
    <text x="20" y="12" font-family="'Segoe UI', -apple-system, sans-serif" font-size="13" font-weight="700" letter-spacing="2.2" fill="#f0c75e">
      FORGE HEATMAP · LAST 26 WEEKS
    </text>
    <text x="804" y="12" text-anchor="end" font-family="'SFMono-Regular', Consolas, monospace" font-size="11" fill="#c9d1d9">
      <tspan fill="#f0c75e" font-weight="700">{data["total_contributions"]:,}</tspan>
      <tspan fill="#8b949e"> contributions  ·  </tspan>
      <tspan fill="#e87a3d" font-weight="700">{rpg["current_streak"]}d</tspan>
      <tspan fill="#8b949e"> streak  ·  Best </tspan>
      <tspan fill="#4fd1a5" font-weight="700">{rpg["longest_streak"]}d</tspan>
    </text>
    <line x1="0" y1="22" x2="804" y2="22" stroke="#c9a227" stroke-width="0.8" stroke-opacity="0.35"/>
  </g>

  <!-- Day Labels & Ember Grid -->
  <g>
{chr(10).join(day_svg)}
{chr(10).join(cells)}
  </g>

  <!-- Legend -->
  <g transform="translate(565, 206)" font-family="'SFMono-Regular', Consolas, monospace" font-size="10" fill="#7d8590">
    <text x="0" y="10">Cold Stone</text>
    <rect x="72" y="0" width="14" height="12" rx="3" fill="#161c28" stroke="#1f2738" stroke-width="0.7"/>
    <rect x="91" y="0" width="14" height="12" rx="3" fill="#5c2d16" stroke="#7a3b1c" stroke-width="0.7"/>
    <rect x="110" y="0" width="14" height="12" rx="3" fill="#b45309" stroke="#d97706" stroke-width="0.7"/>
    <rect x="129" y="0" width="14" height="12" rx="3" fill="#e87a3d" stroke="#f59e0b" stroke-width="0.7"/>
    <rect x="148" y="0" width="14" height="12" rx="3" fill="#f6d365" stroke="#fff3bf" stroke-width="0.7"/>
    <text x="170" y="10" fill="#f0c75e">Blazing Forge</text>
  </g>
</svg>
'''


def render_adventure_log_svg(data: dict) -> str:
    """Render latest real GitHub events as a live RPG Combat / Adventure Log."""
    rows = []
    for idx, item in enumerate(data["adventures"][:5]):
        y = 70 + idx * 36
        repo = html.escape(_truncate(item["repo"], 18))
        msg = html.escape(_truncate(item["text"], 56))
        tag = html.escape(item["tag"])
        ago = html.escape(item["ago"])
        color = item["color"]
        row_bg = "#131926" if idx % 2 == 0 else "#0f1420"
        rows.append(
            f'  <g transform="translate(28, {y})">\n'
            f'    <rect x="0" y="0" width="804" height="30" rx="6" fill="{row_bg}" stroke="#1f293a" stroke-width="0.8"/>\n'
            f'    <rect x="8" y="6" width="54" height="18" rx="4" fill="#0b0e14" stroke="{color}" stroke-width="0.9"/>\n'
            f'    <text x="35" y="18.5" text-anchor="middle" font-family="\'SFMono-Regular\', Consolas, monospace" '
            f'font-size="9.5" font-weight="700" fill="{color}">{tag}</text>\n'
            f'    <text x="74" y="19" font-family="\'SFMono-Regular\', Consolas, monospace" '
            f'font-size="11.5" font-weight="700" fill="#f0c75e">{repo}</text>\n'
            f'    <text x="234" y="19" font-family="\'Segoe UI\', -apple-system, sans-serif" '
            f'font-size="11.5" fill="#d8dee9">{msg}</text>\n'
            f'    <text x="790" y="19" text-anchor="end" font-family="\'SFMono-Regular\', Consolas, monospace" '
            f'font-size="10.5" fill="#7d8590">{ago}</text>\n'
            f'  </g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 264" width="860" height="264" role="img" aria-label="Live RPG Adventure Log — Samuel Rosengarten">
  <defs>
    <linearGradient id="al-bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0e121b"/>
      <stop offset="100%" stop-color="#131926"/>
    </linearGradient>
    <linearGradient id="al-border" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#8b6914"/>
      <stop offset="50%" stop-color="#e8be5a"/>
      <stop offset="100%" stop-color="#6e5214"/>
    </linearGradient>
  </defs>

  <rect x="1" y="1" width="858" height="262" rx="14" fill="url(#al-bg)" stroke="url(#al-border)" stroke-width="1.6"/>
  <rect x="9" y="9" width="842" height="246" rx="9" fill="none" stroke="#c9a227" stroke-width="0.6" stroke-opacity="0.35"/>

  <g transform="translate(28, 28)">
    <polygon points="6,1 12,7 6,13 0,7" fill="#4fd1a5"/>
    <text x="20" y="12" font-family="'Segoe UI', -apple-system, sans-serif" font-size="13" font-weight="700" letter-spacing="2.2" fill="#f0c75e">
      LIVE ADVENTURE LOG · RECENT ENCOUNTERS
    </text>
    <text x="804" y="12" text-anchor="end" font-family="'SFMono-Regular', Consolas, monospace" font-size="10.5" fill="#7d8590">
      AUTO-UPDATED EVERY 6 HOURS
    </text>
    <line x1="0" y1="22" x2="804" y2="22" stroke="#c9a227" stroke-width="0.8" stroke-opacity="0.35"/>
  </g>

{chr(10).join(rows)}
</svg>
'''


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate live RPG GitHub profile SVGs.")
    parser.add_argument("--demo", action="store_true", help="Render offline demo data without hitting GitHub API.")
    args = parser.parse_args()

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    if args.demo or not TOKEN:
        if not args.demo:
            print("Note: GITHUB_TOKEN not set; running in --demo mode.", file=sys.stderr)
        data = build_demo_data(USERNAME)
    else:
        data = fetch_github_data(USERNAME)

    rpg = compute_rpg_metrics(data)

    (ASSETS_DIR / "character-sheet.svg").write_text(
        render_character_sheet_svg(data, rpg), encoding="utf-8"
    )
    (ASSETS_DIR / "ember-heatmap.svg").write_text(
        render_ember_heatmap_svg(data, rpg), encoding="utf-8"
    )
    (ASSETS_DIR / "adventure-log.svg").write_text(
        render_adventure_log_svg(data), encoding="utf-8"
    )

    print(
        f"Updated RPG SVGs for @{USERNAME} — "
        f"LVL {rpg['level']} {rpg['rank']} ({rpg['xp']:,} XP, {rpg['current_streak']}d streak)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
