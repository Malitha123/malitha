Malitha Gunawardhana - Professional Portfolio and Blog
Updated: 27 December 2026

DEPLOYMENT
The website is a static GitHub Pages project. Copy the contents of this
folder into the existing Malitha123/malitha repository, preserving the
repository's .git directory and deployment settings. Commit and push the
files normally. No build system, backend, or package manager is required.
The canonical URL remains https://malitha123.github.io/malitha/.

MAIN WEBSITE
index.html contains the professional portfolio. The existing content,
styles, CV and image assets have been retained. The Blog tab links to a
separate page at /malitha/blog/.

BLOG
The blog links to externally published articles. Their titles and short
descriptions are stored in blog/posts.json, in display order.

To add an external article, append an entry with title, description and
url (the original HTTPS article link). Include datePublished (YYYY-MM-DD)
only when known. Update last_modified in blog/posts.json and run
python3 scripts/generate_resources.py. The title links directly to the
original article, and its description appears below it.

To publish a locally hosted article:
1. Create blog/<slug>/index.html, using semantic HTML, the author name,
   publication date, article title and description. Link the existing
   CSS with ../../stylesheet.css and link back to ../ (the blog index).
   Use the absolute deployed article URL in rel="canonical".
2. Optionally add blog/<slug>/index.md with the article's Markdown version.
3. In blog/posts.json, add one entry to the posts array with these fields:
   title, description, datePublished (YYYY-MM-DD), path (<slug>/), and
   optionally markdown (<slug>/index.md).
4. Update last_modified in blog/posts.json and run
   python3 scripts/generate_resources.py. It builds the visible
   blog listing, Markdown index, blog llms.txt and sitemap. The script
   checks that article and Markdown paths exist.
5. Review the result, commit and push it. Never publish drafts or
   placeholders in the public repository.

AI-READABLE RESOURCES
- llms.txt: concise public resource navigation and when-to-use guidance.
- llms-full.txt and index.md: complete Markdown portfolio.
- profile.json: public profile, experience, education, skills and links.
- projects.json: public selected project summaries and topics.
- blog/llms.txt, blog/index.md and blog/posts.json: blog resource index.
- AGENTS.md: instructions for AI coding agents working on this repository.
- sitemap.xml: canonical HTML page URLs, including the separate blog.

When editing portfolio content, update the dateModified field in index.html
and run python3 scripts/generate_resources.py to regenerate the AI-readable
content and sitemap from the HTML. Python 3.9+ with the standard library is
sufficient. Review every output before committing.

Important: these paths are project-relative. The domain root
https://malitha123.github.io/ needs its own user-site repository or custom
domain to host a domain-root robots.txt and llms.txt for scanners that
ignore project subpaths. The existing robots.txt points to the project
sitemap but is not a host-root crawl policy. No MCP or dynamic API has
been added or advertised.

LOCAL PREVIEW
You can open index.html directly in your browser. The Blog and Portfolio
links use explicit HTML filenames, so local file navigation works.
For an HTTP preview, serve the folder with python3 -m http.server 8000 and open
http://localhost:8000/. For a deployment-path test, serve its parent folder
and open http://localhost:8000/malitha/.
