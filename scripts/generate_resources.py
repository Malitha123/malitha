#!/usr/bin/env python3
"""Generate public AI-readable portfolio resources and the blog index.

Uses Python's standard library only. Run from any working directory.
"""
from __future__ import annotations

from datetime import date
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import json
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://malitha123.github.io/malitha/"
VOID = set("area base br col embed hr img input link meta param source track wbr".split())


class Node:
    def __init__(self, tag="", attrs=None):
        self.tag = tag
        self.attrs = dict(attrs or [])
        self.children = []

    def text(self):
        return clean("".join(c.text() if isinstance(c, Node) else c for c in self.children))

    def walk(self, tag=None, cls=None):
        for item in self.children:
            if isinstance(item, Node):
                if (tag is None or item.tag == tag) and (cls is None or cls in item.attrs.get("class", "").split()):
                    yield item
                yield from item.walk(tag, cls)

    def first(self, tag=None, cls=None):
        return next(self.walk(tag, cls), None)


class DOM(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.root = Node()
        self.stack = [self.root]
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs)
        self.stack[-1].children.append(n)
        if tag not in VOID:
            self.stack.append(n)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(Node(tag, attrs))

    def handle_data(self, data):
        self.stack[-1].children.append(data)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                self.stack = self.stack[:i]
                break


def clean(s):
    return " ".join(s.split())


def text(node):
    return node.text() if node else ""


def node_id(dom, ident):
    return next(n for n in dom.walk() if n.attrs.get("id") == ident)


def write(path, content):
    (ROOT / path).write_text(content.rstrip() + "\n", encoding="utf-8")


def write_json(path, content):
    write(path, json.dumps(content, ensure_ascii=False, indent=2))


def inline(node):
    if isinstance(node, str):
        return node
    result = "".join(inline(c) for c in node.children)
    if node.tag == "a" and node.attrs.get("href"):
        return f"[{clean(result)}]({urljoin(BASE, node.attrs['href'])})"
    if node.tag in ("strong", "b") and clean(result):
        return f"**{clean(result)}**"
    if node.tag == "img":
        return ""
    return result


def blocks(node):
    """Convert the semantic portfolio HTML to readable Markdown without nav or decorative text."""
    if not isinstance(node, Node):
        return []
    cls = node.attrs.get("class", "").split()
    if node.tag in ("script", "style", "img", "figure") or "eyebrow" in cls or node.attrs.get("aria-hidden") == "true":
        return []
    if node.tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
        return ["#" * int(node.tag[1]) + " " + clean(inline(node))]
    if node.tag == "p":
        return [clean(inline(node))]
    if node.tag in ("ul", "ol"):
        return ["\n".join(f"{'-' if node.tag == 'ul' else str(i) + '.'} {clean(inline(li))}" for i, li in enumerate(node.walk("li"), 1))]
    if node.tag == "a":
        return [clean(inline(node))]
    if any(c in cls for c in ("tags", "hero-tags")):
        return ["**Topics:** " + ", ".join(text(n) for n in node.walk("span") if text(n))]
    if "proof-item" in cls:
        return [f"- {text(node.first('strong'))}: {text(node.first('span'))}"]
    if "status-card" in cls:
        return [f"**{text(node.first('strong'))}:** " + " ".join(text(x) for x in node.walk("span") if text(x))]
    if node.tag == "span":
        return [text(node)]
    return [block for c in node.children for block in blocks(c) if block]


def tags(node):
    group = node.first(cls="tags")
    return [text(x) for x in group.walk("span")] if group else []


def card_details(node):
    return [text(x) for x in node.walk("li")]


def role(node):
    head = node.first(cls="role-heading")
    return {
        "title": text(head.first("h3")),
        "organisation": text(head.first(cls="organisation")),
        "date_range": text(head.first(cls="date")),
        "highlights": card_details(node),
        "topics": tags(node),
    }


def portfolio_resources():
    root = DOM((ROOT / "index.html").read_text(encoding="utf-8")).root
    data = json.loads(next(n.text() for n in root.walk("script") if n.attrs.get("type") == "application/ld+json"))
    person = next(obj for obj in data["@graph"] if obj["@type"] == "Person")
    page = next(obj for obj in data["@graph"] if obj["@type"] == "ProfilePage")
    hero = node_id(root, "home")
    projects = []
    for n in node_id(root, "projects").walk("article", "project-card"):
        projects.append({
            "title": text(n.first("h3")),
            "category": text(n.first(cls="project-kicker")),
            "description": " ".join(text(p) for p in n.walk("p") if "project-kicker" not in p.attrs.get("class", "").split()),
            "topics": tags(n),
            "source": BASE + "#projects",
        })
    experiences = []
    for n in node_id(root, "experience").walk("article", "timeline-item"):
        card = n.first(cls="timeline-card")
        subroles = list(card.walk(cls="career-role"))
        entry = role(card)
        if subroles:
            entry["highlights"] = []
            entry["topics"] = []
            entry["roles"] = [role(x) for x in subroles]
            for item in entry["roles"]:
                item["organisation"] = entry["organisation"]
        experiences.append(entry)
    education = [
        {
            "degree": text(n.first("h3")),
            "institution": text(n.first(cls="organisation")),
            "date_range": text(n.first(cls="education-title-row").first("span")),
            "details": [text(p) for p in n.walk("p") if "organisation" not in p.attrs.get("class", "").split()],
        }
        for n in node_id(root, "education").walk("article", "education-card")
    ]
    skills = [{"category": text(n.first("h3")), "description": text(n.first("p"))} for n in node_id(root, "skills").walk("article", "skill-card")]
    certifications = [
        {"name": text(n.first("h3")), "provider": text(n.first(cls="project-kicker")), "description": " ".join(text(p) for p in n.walk("p") if "project-kicker" not in p.attrs.get("class", "").split())}
        for n in node_id(root, "certifications").walk("article", "project-card")
    ]
    leadership = [
        {
            "role": text(n.first("h3")),
            "organisation": text(n.first(cls="organisation")),
            "date_range": text(n.first(cls="date")),
            "description": text(list(n.walk("p"))[-1]),
        }
        for n in node_id(root, "leadership").walk("article", "leadership-card")
    ]
    profile = {
        "source": BASE, "last_modified": page["dateModified"],
        "person": person,
        "summary": text(hero.first(cls="lead")),
        "availability": {
            "status": text(hero.first(cls="status-card").first("strong")),
            "areas": [text(x) for x in hero.first(cls="status-card").walk("span") if text(x)],
        },
        "links": {text(a): urljoin(BASE, a.attrs["href"]) for a in hero.first(cls="profile-links").walk("a")},
        "experience": experiences,
        "education": education,
        "skills": skills,
        "certifications": certifications,
        "leadership": leadership,
        "projects": BASE + "projects.json",
        "blog": BASE + "blog/",
    }
    write_json("profile.json", profile)
    write_json("projects.json", {"source": BASE + "#projects", "last_modified": page["dateModified"], "projects": projects})
    # Include every visible professional section, keeping dates, links, and original wording.
    md = "\n\n".join(blocks(root.first("main")))
    md += f"\n\n## Additional resources\n\n- [Blog]({BASE}blog/)\n- [Structured profile]({BASE}profile.json)\n- [Structured projects]({BASE}projects.json)\n"
    write("index.md", md)
    write("llms-full.txt", md)
    llms = f"""# Malitha Gunawardhana

> Auckland-based Machine Learning Engineer, Data Scientist and Applied AI Researcher. This is a professional portfolio, not an AI product or transaction service.

The portfolio contains public information about Malitha's professional experience, qualifications, selected projects, research publications, certifications, technical skills and leadership. Use it when assessing role fit, evaluating technical expertise, exploring publicly described projects or finding the published CV and professional contact links. Prefer the canonical website for current facts. Project descriptions describe experience; they are not callable services.

## Portfolio
- [Website]({BASE}): Canonical human-facing portfolio.
- [Full Markdown portfolio]({BASE}index.md): All portfolio sections in readable Markdown.
- [Full text for language models]({BASE}llms-full.txt): Complete public portfolio content.
- [Structured profile]({BASE}profile.json): Professional identity, experience, education, skills, certifications, leadership and links.
- [Selected projects]({BASE}projects.json): Public project summaries and technology tags.
- [CV (PDF)]({BASE}data/CV_Malitha_Gunawardhana.pdf): Published CV.

## Blog
- [Blog]({BASE}blog/): Separate page for published articles.
- [Blog resource index]({BASE}blog/llms.txt): AI-readable blog index.
- [Blog posts JSON]({BASE}blog/posts.json): Published post metadata.

## Source and discovery
- [Source repository](https://github.com/Malitha123/malitha): Website source code.
- [Repository guidance](https://github.com/Malitha123/malitha/blob/main/AGENTS.md): Instructions for contributors and coding agents.
- [Sitemap]({BASE}sitemap.xml): Public HTML pages.
"""
    write("llms.txt", llms)
    return page["dateModified"]


def blog_resources():
    manifest = json.loads((ROOT / "blog/posts.json").read_text(encoding="utf-8"))
    if not isinstance(manifest["posts"], list):
        raise ValueError("posts must be a list")
    posts = manifest["posts"]
    blog_modified = date.fromisoformat(manifest["last_modified"]).isoformat()
    seen = set()
    cards = []
    blog_schema_posts = []
    md = ["# Blog | Malitha Gunawardhana", manifest["description"], f"[Back to portfolio]({BASE})"]
    llms = ["# Malitha Gunawardhana Blog", "> Index of published articles.", "## Resources", f"- [Blog]({BASE}blog/): Human-facing index.", f"- [Markdown index]({BASE}blog/index.md): Readable blog index.", f"- [Post metadata]({BASE}blog/posts.json): Structured list of published articles.", f"- [Portfolio resources]({BASE}llms.txt): Main site index."]
    def validate_path(value):
        x = urlsplit(value)
        if not value or x.scheme or x.netloc or x.query or x.fragment or value.startswith("/") or ".." in Path(value).parts:
            raise ValueError(f"Use a relative path inside blog/: {value}")
        p = ROOT / "blog" / value
        if not p.resolve().is_relative_to((ROOT / "blog").resolve()):
            raise ValueError(f"Path outside blog/: {value}")
        if p.is_dir():
            p = p / "index.html"
        if not p.is_file():
            raise FileNotFoundError(p)
        return value
    for post in posts:
        external = bool(post.get("url"))
        if external == bool(post.get("path")):
            raise ValueError("Each post needs exactly one of url or path")
        if external:
            href = post["url"]
            link = urlsplit(href)
            if link.scheme != "https" or not link.netloc or link.username or link.password:
                raise ValueError(f"Use a valid external HTTPS URL: {href}")
            url = href
            published = date.fromisoformat(post["datePublished"]).isoformat() if post.get("datePublished") else None
        else:
            href = validate_path(post["path"])
            url = urljoin(BASE + "blog/", href)
            # Explicit HTML filenames also work when the site is opened via file://.
            if (ROOT / "blog" / href).is_dir():
                href = href.rstrip("/") + "/index.html"
            published = date.fromisoformat(post["datePublished"]).isoformat()
        if url in seen:
            raise ValueError(f"Duplicate post URL: {url}")
        seen.add(url)
        title, description = post["title"], post["description"]
        # External article entries show only their title and concise summary.
        date_markup = f'<time class="date" datetime="{published}">{published}</time>' if published and not external else ""
        cards.append(f'<article class="blog-post-card">{date_markup}<h2><a href="{escape(href, quote=True)}">{escape(title)}</a></h2><p>{escape(description)}</p></article>')
        md += [f"## [{title}]({url})", description]
        if published and not external:
            md.append(f"Published: {published}")
        llms.append(f"- [{title}]({url}): {description}")
        item = {
            "@type": "BlogPosting",
            "headline": title,
            "description": description,
            "url": url,
            "author": {"@id": BASE + "#person", "@type": "Person", "name": "Malitha Gunawardhana"},
        }
        if published:
            item["datePublished"] = published
        blog_schema_posts.append(item)
        if post.get("markdown"):
            markdown = urljoin(BASE + "blog/", validate_path(post["markdown"]))
            md.append(f"[Markdown version]({markdown})")
            llms.append(f"- [{title} (Markdown)]({markdown}): Article in Markdown.")
    if not posts:
        cards = ['<div class="blog-empty">\n        <h2>No posts published yet</h2>\n        <p>Articles will appear here when they are published.</p>\n        <a class="button" href="../index.html">Return to portfolio</a>\n      </div>']
        md.append("No posts published yet.")
        llms.append("\nNo posts have been published.")
    p = ROOT / "blog/index.html"
    s = p.read_text(encoding="utf-8")
    replacement = "<!-- BLOG_POSTS_START -->\n      " + "\n      ".join(cards) + "\n      <!-- BLOG_POSTS_END -->"
    s, n = re.subn(r"<!-- BLOG_POSTS_START -->.*?<!-- BLOG_POSTS_END -->", lambda _: replacement, s, flags=re.S)
    if n != 1:
        raise ValueError("Blog listing markers not found exactly once")
    schema_re = r'(<script type="application/ld\+json">)(.*?)(</script>)'
    def update_schema(match):
        schema = json.loads(match.group(2))
        schema["blogPost"] = blog_schema_posts
        schema["dateModified"] = blog_modified
        return match.group(1) + "\n" + json.dumps(schema, indent=2, ensure_ascii=False).replace("<", "\\u003c") + "\n" + match.group(3)
    s, n = re.subn(schema_re, update_schema, s, count=1, flags=re.S)
    if n != 1:
        raise ValueError("Blog JSON-LD metadata not found")
    write("blog/index.html", s)
    write("blog/index.md", "\n\n".join(md))
    write("blog/llms.txt", "\n".join(llms))
    return posts, blog_modified


def sitemap(last_modified, posts, blog_modified):
    ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("", ns)
    root = ET.Element(f"{{{ns}}}urlset")
    urls = [(BASE, last_modified), (BASE + "blog/", blog_modified)]
    urls += [(urljoin(BASE + "blog/", p["path"]), p["datePublished"]) for p in posts if p.get("path")]
    for location, modified in urls:
        u = ET.SubElement(root, f"{{{ns}}}url")
        ET.SubElement(u, f"{{{ns}}}loc").text = location
        ET.SubElement(u, f"{{{ns}}}lastmod").text = modified
    ET.indent(root, space="  ")
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode"))


if __name__ == "__main__":
    last_modified = portfolio_resources()
    posts, blog_modified = blog_resources()
    sitemap(last_modified, posts, blog_modified)
    print(f"Generated portfolio resources and blog index ({len(posts)} published posts).")
