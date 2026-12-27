# Portfolio website guidance

This is Malitha Gunawardhana's static professional portfolio, hosted through GitHub Pages at https://malitha123.github.io/malitha/. The portfolio and blog are separate pages.

- Preserve the existing professional content and visual style unless the owner requests a change.
- Treat `index.html` as the source of truth for portfolio facts. Do not invent projects, qualifications, experience, metrics, links or job titles.
- The blog is in `blog/`. Only publish articles expressly supplied or approved by the owner.
- Do not introduce a backend, tracking service, authentication flow, or third-party dependency without approval.
- Use semantic HTML, meaningful links and alt text, keyboard access, and responsive styling.
- Keep paths relative for navigation and assets. Use the deployed project URL for canonical metadata and absolute resource links.
- After changing the portfolio or published posts, run `python3 scripts/generate_resources.py` and check the generated Markdown, JSON and sitemap.
- Never put private CV variants, credentials, confidential engagement details, or draft articles into the public site.
- Keep the `.nojekyll` file and verify internal links and local assets before publishing.
