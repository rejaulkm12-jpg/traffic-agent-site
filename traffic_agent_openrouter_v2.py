#!/usr/bin/env python3
"""OpenRouter-powered ethical traffic planner with a local Monetag link register.
No bots, fake clicks, auto-redirects, cloaking, URL shortening, or platform-rule evasion.
"""
import argparse
import csv
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
LINKS_FILE = BASE_DIR / "monetag_links.json"
TARGET_COUNTRIES = ["United States", "Canada", "Australia"]
SECONDARY_COUNTRIES = ["United Kingdom", "Germany"]

# Original URLs supplied by the user; kept unchanged and in separate campaigns.
INITIAL_LINKS = [
    {"label": "Monetag Link 1", "url": "https://uplcm.com/4/7831520", "type": "unclassified", "campaign": "Campaign 1"},
    {"label": "Monetag Link 2", "url": "https://uplcm.com/4/12432567", "type": "unclassified", "campaign": "Campaign 2"},
    {"label": "Monetag Link 3", "url": "https://uplcm.com/4/12432565", "type": "unclassified", "campaign": "Campaign 3"},
]

SYSTEM = """You are an ethical audience-growth assistant.
Prioritize real, voluntary human audiences in the United States, Canada, and Australia;
the United Kingdom and Germany are secondary test markets. Country targeting is a
content/localization strategy, never IP spoofing, VPN/proxy manipulation, or fake visits.
Never generate bot traffic, fake clicks, click exchanges, incentivized ad clicks,
automatic redirects, cloaking, hidden ad destinations, or detection evasion.
Be transparent when a link is an advertising/direct link. Do not promise CPM, earnings,
or rankings. Check current ad-network and platform policies before recommending promotion.
Important Monetag safety note: its publisher content rules prohibit erotic/pornographic
content on publisher websites. Do not advise monetizing or promoting adult/porn content
through Monetag unless the user obtains explicit written confirmation from Monetag that
the exact content and traffic method are allowed. Never promote adult content to minors.
For adult content, do not recommend Facebook, Instagram, Pinterest, or YouTube promotion;
their rules restrict such content. Offer only lawful, age-gated, policy-compliant alternatives
where the relevant service explicitly permits them.
"""

def load_links():
    if not LINKS_FILE.exists():
        save_links(INITIAL_LINKS)
    try:
        data = json.loads(LINKS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []

def save_links(links):
    LINKS_FILE.write_text(json.dumps(links, ensure_ascii=False, indent=2), encoding="utf-8")

def call_ai(prompt):
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        print("Missing OPENROUTER_API_KEY. Set it in Termux first.", file=sys.stderr)
        sys.exit(2)
    model = os.environ.get("OPENROUTER_MODEL", "openrouter/free")
    payload = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt},
        ],
    }).encode("utf-8")
    request = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=payload,
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            result = json.loads(response.read().decode("utf-8"))
        print(result["choices"][0]["message"]["content"])
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        print(f"OpenRouter HTTP {exc.code}: {detail[:1200]}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print(f"Connection error: {exc}", file=sys.stderr)
        sys.exit(1)

def list_links():
    links = load_links()
    if not links:
        print("No links saved yet.")
        return
    for i, item in enumerate(links, 1):
        print(f'{i}. {item.get("label","Unnamed")} | {item.get("campaign","")} | type={item.get("type","unclassified")}')
        print(f'   ORIGINAL DIRECT LINK (advertising link): {item.get("url","")}')
    print("\nOriginal URLs are preserved; this agent does not shorten or disguise them.")

def add_link(label, url, link_type):
    if not (url.startswith("https://") or url.startswith("http://")):
        print("Please provide a complete http:// or https:// URL.")
        return
    links = load_links()
    if any(x.get("url") == url for x in links):
        print("That exact URL is already saved; no duplicate was added.")
        return
    n = len(links) + 1
    links.append({
        "label": label or f"Monetag Link {n}",
        "url": url,
        "type": link_type,
        "campaign": f"Campaign {n}",
    })
    save_links(links)
    print(f'Saved as "{links[-1]["label"]}" in {links[-1]["campaign"]}.')
    print("The original URL was preserved without shortening or disguising it.")

def report(path):
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    except Exception as exc:
        print(f"Could not read CSV: {exc}")
        sys.exit(1)
    if not rows:
        print("CSV has no data rows.")
        return
    required = {"country", "source", "sessions", "engaged_sessions", "revenue"}
    if not required.issubset(rows[0].keys()):
        print("CSV needs columns: date,country,source,sessions,engaged_sessions,avg_session_seconds,revenue")
        return
    sessions = engaged = 0
    revenue = 0.0
    by_country = {}
    for row in rows:
        try:
            s = int(float(row.get("sessions", 0) or 0))
            e = int(float(row.get("engaged_sessions", 0) or 0))
            r = float(row.get("revenue", 0) or 0)
        except ValueError:
            continue
        sessions += s
        engaged += e
        revenue += r
        country = row.get("country", "Unknown")
        stats = by_country.setdefault(country, [0, 0, 0.0])
        stats[0] += s
        stats[1] += e
        stats[2] += r
    print(f"Rows: {len(rows)} | Sessions: {sessions} | Engaged: {engaged}")
    print(f"Engagement rate: {(engaged / sessions * 100) if sessions else 0:.1f}%")
    print(f"Revenue: {revenue:.2f} | RPM per 1,000 sessions: {(revenue / sessions * 1000) if sessions else 0:.2f}")
    print("\nBy country:")
    for country, (s, e, r) in sorted(by_country.items()):
        rpm = r / s * 1000 if s else 0
        print(f"- {country}: sessions={s}, engaged={e}, revenue={r:.2f}, RPM={rpm:.2f}")
    print("\nLow engagement or sudden spikes are investigation flags, not proof of fraud.")

def main():
    parser = argparse.ArgumentParser(description="Ethical OpenRouter growth assistant + Monetag link register")
    sub = parser.add_subparsers(dest="command", required=True)

    for name in ("research", "seo"):
        p = sub.add_parser(name)
        p.add_argument("topic")

    p = sub.add_parser("content")
    p.add_argument("topic")
    p.add_argument("--platform", default="blog")

    p = sub.add_parser("ask")
    p.add_argument("question", nargs="+")

    p = sub.add_parser("report")
    p.add_argument("csv_file")

    sub.add_parser("links")

    p = sub.add_parser("add-link")
    p.add_argument("url")
    p.add_argument("--label", default="")
    p.add_argument("--type", choices=["general", "adult", "unclassified"], default="unclassified")

    args = parser.parse_args()

    country_text = (
        "Priority countries: United States, Canada, Australia. "
        "Secondary test countries: United Kingdom and Germany. "
        "Do not use fake geo-targeting, VPNs, proxies, or purchased/bot traffic."
    )

    if args.command == "research":
        call_ai(f"Research audience, search intent, SERP validation tasks, useful subtopics, and ethical organic growth opportunities for: {args.topic}. {country_text}")
    elif args.command == "seo":
        call_ai(f"Create an ethical SEO plan for: {args.topic}. Include keyword themes, intent, page structure, title/meta ideas, and validation steps. {country_text}")
    elif args.command == "content":
        call_ai(f"Create useful, original {args.platform} content about: {args.topic}. Follow the platform's current rules; do not disguise advertising links. {country_text}")
    elif args.command == "ask":
        call_ai("Answer this growth question with ethical, policy-compliant advice: " + " ".join(args.question))
    elif args.command == "report":
        report(args.csv_file)
    elif args.command == "links":
        list_links()
    elif args.command == "add-link":
        add_link(args.label, args.url, args.type)

if __name__ == "__main__":
    main()
