# robwiederstein.org

Rob Wiederstein's blog, built with Quarto and served by Netlify at
https://www.robwiederstein.org. Moved from blogdown/Hugo on 2026-12-17; only the
posts came across (recipes live in Mealie, CV/about pages were dropped).

## Everyday work

- Render: `./render.sh` (runs Quarto 1.11.9 in its pinned Docker image, as your
  user). Render one file: `./render.sh posts/<folder>/index.qmd`.
- Publish: commit first, then `./publish.sh`. It refuses to run with uncommitted
  changes, renders from scratch, pushes `main`, then pushes the built `_site/` to
  the `publish` branch (via the `.publish/` worktree). Netlify deploys `publish`
  in about a minute. Never edit the `publish` branch by hand.
- Checks: `checks/check.sh` (Lighthouse, HTML validator, link checker in Docker).
  Report in `checks/results/<timestamp>/report.md` (git-ignored).
- Preview locally: `python3 -m http.server 7799 --bind 127.0.0.1 --directory _site`.

## Adding a post

- New folder `posts/YYYY-MM-DD-slug/index.qmd`. Front matter: `title`, `date`,
  `description`, `categories`, `image` (a thumbnail), optionally `draft: true`.
- Drafts: write `draft: true`, never `draft: yes` (Quarto treats `yes` as text and
  publishes the post). `draft-mode: gone` keeps drafts out of the site.
- The Quarto container has no R. Posts converted from Hugo use `engine: markdown`
  and pre-rendered output. A new post with R code needs R/knitr outside this
  container (render it where R is installed, with `freeze: true`), or write it as
  plain Markdown.
- Images: WebP, at most 1400 px wide. `R/optimize_images.py` converts a post's
  images (dry run by default, `--apply` to write). Every image after the first is
  lazy-loaded by `filters/lazy-images.lua`.
- Old Hugo URLs redirect through `_redirects` (301). Add a line there if a post
  ever moves.

## Design decisions (keep unless Rob says otherwise)

- Simple and fast. Budget: 350 KB non-image weight per page, no third-party
  requests on text pages, Lighthouse perf 90 / a11y 95. Widget posts (plotly,
  leaflet, DT) stay interactive even though they miss the budget.
- No search, no Google Fonts, no icon font: load only what is used.
- Fonts, self-hosted in `fonts/` (license files alongside): Atkinson Hyperlegible
  Next for text, Roboto Slab 700 for headings (`$headings-font-family` in both
  theme files, plus `.navbar-title, .listing-title` in `styles.css`). Both
  preloaded in `_preload.html`.
- Colors: Okabe-Ito, WCAG AA. Light links `#0072B2`, hover `#000000`; dark links
  `#56B4E9`, hover `#F0E442`. Light and dark themes: `theme-light.scss`,
  `theme-dark.scss`; dark-mode toggle on, follows the visitor's setting.
- Text column 68ch. Home page: avatar (links to Posts, grows 5% on hover), one
  line, social icons (inline SVG). Posts page: thumbnail list, 10 per page, and
  the RSS feed (`posts.xml`; `/index.xml` redirects to it).
- Favicon: the "RW ring" in `#0072B2` (`favicon.svg`, `.ico`,
  `apple-touch-icon.png`). No logo in the navbar. Spare icons in `icons/`
  (SVG + PNG 16-512 px); `R/make_icons.py` remakes them from the site font.
- Footer: one line on wide screens, two centered lines on phones.
- Navbar: Posts, Projects (apps), Talks (documents), Recipes (external).
- Security headers and long font caching are in `_headers`; 404 page `404.qmd`.

## Layout

- `_quarto.yml` site config; `index.qmd` home; `posts.qmd`, `projects.qmd`,
  `talks.qmd`; `posts/` the posts (`posts/_metadata.yml` shared settings).
- `R/` tools: `convert_post.R` + `hugo.lua` (one-time Hugo conversion, retired),
  `optimize_images.py`, `make_icons.py`.
- `checks/` site checks. `filters/` Lua filters. `.publish/` and `_site/` are
  build output (git-ignored).

## Other users of this repo

- The GitHub profile README (repo RobWiederstein/RobWiederstein) lists the latest
  posts from `https://www.robwiederstein.org/posts.xml` via a daily Action. Keep
  that feed address working.
- A books/notes search app indexes `posts/*/index.qmd` from a checkout of the
  `main` branch that is pulled hourly. Keep posts as `posts/<folder>/index.qmd`.

## Git

- Commit only when Rob asks; no AI co-author lines in commit messages.
- `main` is the source; `publish` is generated output.
