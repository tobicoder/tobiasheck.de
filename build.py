#!/usr/bin/env python3
"""Builds tobiasheck.de from Markdown files into ./dist.

Usage:
  python3 build.py            # build the public site (drafts are left out)
  python3 build.py --drafts   # also build drafts (for previewing)
  python3 build.py --serve    # build with drafts and serve on http://localhost:8000

Needs: pip install markdown pyyaml jinja2
"""
import argparse
import datetime as dt
import html
import math
import re
import shutil
import sys
import time
import unicodedata
from email.utils import format_datetime
from pathlib import Path

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).parent
OUT = ROOT / "dist"
WORDS_PER_MIN = 220


def slugify(text):
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def read_front_matter(path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", raw, re.S)
    if not m:
        sys.exit(f"{path}: missing front matter (--- ... --- at the top)")
    meta = yaml.safe_load(m.group(1)) or {}
    return meta, m.group(2)


def render_md(text):
    md = markdown.Markdown(extensions=["extra", "smarty", "sane_lists"], output_format="html")
    return md.convert(text)


def plain_text(html_text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", html_text))).strip()


def first_paragraph(html_text):
    m = re.search(r"<p>(.*?)</p>", html_text, re.S)
    text = plain_text(m.group(1)) if m else ""
    return text if len(text) <= 200 else text[:197].rsplit(" ", 1)[0] + " …"


def date_label(d):
    return f"{d.day} {d.strftime('%b %Y')}"


def load_posts(include_drafts):
    posts = []
    for path in sorted((ROOT / "content" / "posts").glob("*.md")):
        if path.name.startswith("_"):
            continue  # templates / notes
        meta, body = read_front_matter(path)
        for key in ("title", "date"):
            if key not in meta:
                sys.exit(f"{path.name}: '{key}' is missing in the front matter")
        draft = bool(meta.get("draft", False))
        if draft and not include_drafts:
            continue
        d = meta["date"]
        if isinstance(d, str):
            d = dt.date.fromisoformat(d)
        kind = str(meta.get("kind", "note")).lower()
        if kind not in ("note", "essay"):
            sys.exit(f"{path.name}: kind must be 'note' or 'essay'")
        html_body = render_md(body)
        words = len(plain_text(html_body).split())
        slug = meta.get("slug") or slugify(re.sub(r"^\d{4}-\d{2}-\d{2}-", "", path.stem))
        tags = meta.get("tags") or []
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.split(",") if t.strip()]
        posts.append({
            "title": meta["title"],
            "date": d,
            "date_iso": d.isoformat(),
            "date_label": date_label(d),
            "tags": tags,
            "kind": kind,
            "kind_label": kind.capitalize(),
            "excerpt": meta.get("excerpt") or first_paragraph(html_body),
            "html": html_body,
            "read": max(1, math.ceil(words / WORDS_PER_MIN)),
            "slug": slug,
            "url": f"/writing/{slug}/",
            "draft": draft,
            "legacy": bool(meta.get("legacy", False)),
            "lang": meta.get("lang"),
        })
    posts.sort(key=lambda p: (p["date"], p["title"]), reverse=True)
    slugs = [p["slug"] for p in posts]
    dupes = {s for s in slugs if slugs.count(s) > 1}
    if dupes:
        sys.exit(f"Two posts have the same address: {', '.join(dupes)} – give one a 'slug:'")
    return posts


def build(include_drafts=False):
    site = yaml.safe_load((ROOT / "data" / "site.yml").read_text(encoding="utf-8"))
    about = yaml.safe_load((ROOT / "data" / "about.yml").read_text(encoding="utf-8"))
    posts = load_posts(include_drafts)

    # Topics: configured ones first (in order), then any extra tags used in posts.
    topics = [dict(t) for t in site.get("topics", [])]
    known = {t["name"] for t in topics}
    for p in posts:
        for t in p["tags"]:
            if t not in known:
                topics.append({"name": t, "text": ""})
                known.add(t)
    for t in topics:
        t["slug"] = slugify(t["name"])
        t["url"] = f"/writing/tags/{t['slug']}/"
        t["count"] = sum(1 for p in posts if t["name"] in p["tags"])
    by_name = {t["name"]: t for t in topics}
    for p in posts:
        p["tag_links"] = [by_name[t] for t in p["tags"]]

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["html"]))
    common = {"site": site, "year": dt.date.today().year, "build_id": int(time.time())}

    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "static", OUT)

    def write(path, template, **ctx):
        target = OUT / path.lstrip("/") / "index.html" if path.endswith("/") else OUT / path.lstrip("/")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(env.get_template(template).render(**common, path=path, **ctx), encoding="utf-8")

    write("/", "home.html", posts=posts, topics=topics, section="home")
    write("/writing/", "writing.html", posts=posts, topics=topics, total=len(posts), section="writing",
          page_title="Writing")
    for t in topics:
        if t["count"]:
            tagged = [p for p in posts if t["name"] in p["tags"]]
            write(t["url"], "writing.html", posts=tagged, topics=topics, total=len(posts), section="writing",
                  active_tag=t["name"], active_text=t.get("text"), page_title=f"{t['name']} – Writing")
    for p in posts:
        related = [r for r in posts if r is not p and p["tags"] and p["tags"][0] in r["tags"]][:3]
        write(p["url"], "post.html", post=p, related=related, section="writing", page_title=p["title"],
              description=p["excerpt"], og_type="article", lang=p["lang"])
    write("/about/", "about.html", about=about, section="about", page_title="About",
          description=about["intro"][0])
    write("/work/", "redirect.html", target="/about/")  # old address

    # Legal and other plain pages (content/pages/*.md -> /<name>/)
    for path in sorted((ROOT / "content" / "pages").glob("*.md")):
        meta, body = read_front_matter(path)
        page = {"title": meta.get("title", path.stem), "html": render_md(body)}
        write(f"/{path.stem}/", "page.html", page=page, page_title=page["title"], lang=meta.get("lang"),
              description=meta.get("description"))

    # 404
    page404 = {"title": "Page not found", "html": '<p>This page doesn\'t exist (anymore). <a href="/">Go to the homepage</a> or <a href="/writing/">browse the writing</a>.</p>'}
    write("/404.html", "page.html", page=page404, page_title="Page not found")

    public = [p for p in posts if not p["draft"]]
    write_feed(site, public)
    write_sitemap(site, public, topics)
    if site.get("cname"):
        (OUT / "CNAME").write_text(site["cname"] + "\n")
    print(f"Built {len(posts)} post(s){' incl. drafts' if include_drafts else ''}, {sum(1 for t in topics if t['count'])} tag page(s) → {OUT}")


def write_feed(site, posts):
    items = []
    for p in posts[:30]:
        pub = dt.datetime.combine(p["date"], dt.time(8, 0), tzinfo=dt.timezone.utc)
        items.append(
            "<item>"
            f"<title>{html.escape(p['title'])}</title>"
            f"<link>{site['url']}{p['url']}</link>"
            f"<guid>{site['url']}{p['url']}</guid>"
            f"<pubDate>{format_datetime(pub)}</pubDate>"
            + "".join(f"<category>{html.escape(t)}</category>" for t in p["tags"])
            + f"<description>{html.escape(p['excerpt'])}</description>"
            f"<content:encoded><![CDATA[{p['html']}]]></content:encoded>"
            "</item>"
        )
    feed = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
            f"<title>{html.escape(site['title'])} – Writing</title><link>{site['url']}/writing/</link>"
            f"<atom:link href=\"{site['url']}/feed.xml\" rel=\"self\" type=\"application/rss+xml\"/>"
            f"<description>{html.escape(site['writing_intro'])}</description><language>{site['language']}</language>"
            + "".join(items) + "</channel></rss>\n")
    (OUT / "feed.xml").write_text(feed, encoding="utf-8")


def write_sitemap(site, posts, topics):
    urls = ["/", "/writing/", "/about/", "/impressum/", "/datenschutz/"]
    urls += [t["url"] for t in topics if any(t["name"] in p["tags"] for p in posts)]
    urls += [p["url"] for p in posts]
    body = "".join(f"<url><loc>{site['url']}{u}</loc></url>" for u in urls)
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + body + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site['url']}/sitemap.xml\n")


def serve(port=8000):
    import functools
    import http.server
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
    print(f"Preview: http://localhost:{port}  (Ctrl+C to stop)")
    http.server.ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--drafts", action="store_true", help="include drafts")
    ap.add_argument("--serve", action="store_true", help="build with drafts and start a local preview")
    args = ap.parse_args()
    build(include_drafts=args.drafts or args.serve)
    if args.serve:
        serve()
