# Pipeline Notes

A Medium-style blog for data engineering posts. Write Markdown, push, and GitHub Pages publishes it.

## Write a post

Create `posts/YYYY-MM-DD-your-title.md`:

```
---
title: "Your title"
subtitle: "Optional one-line subtitle"
date: 2026-12-12
description: "One or two sentences for Google results and link previews."
tags: [SQL, Pipelines]
topics: [idempotent-pipelines]   # optional: links the post to a 3D topic page
draft: false
---

Your post in Markdown. Use ## for headings and ``` for code blocks.
```

Set `draft: true` to keep a post unpublished. Run `python build.py` locally, then open `site/index.html` to preview.

## Publish on GitHub Pages (once)

1. Create a GitHub repo named `pipeline-notes` (public) and push this folder to the `main` branch.
2. Repo Settings, Pages, Build and deployment, Source: **GitHub Actions**.
3. Open the Actions tab and wait for "Deploy blog to GitHub Pages" to finish.
4. Your blog is live at `https://arihanttnandi.github.io/pipeline-notes/`.

After that, every push to `main` republishes the site.

## Get it on Google

1. Open Google Search Console and add a **URL prefix** property with your blog URL.
2. Verify it: choose the HTML tag method, copy the meta tag into the `<head>` in `build.py` (inside `page()`), push, then click Verify.
3. In Sitemaps, submit `sitemap.xml`.
4. In URL Inspection, paste your home page and a post URL and click **Request indexing**.

Indexing usually takes days to a few weeks. Google does not guarantee it. Posts rank better when they have a clear title, a useful description, and real content.

Note: on a project site (`username.github.io/pipeline-notes`) Google only reads `robots.txt` at the root of `username.github.io`, so the sitemap submission above is what matters. A repo named `USERNAME.github.io` serves from the root and avoids this.

## Change the look or name

Edit `config.json` for the title, tagline, author, bio and `contact_email` (shown on the site; the GitHub build stops if it is empty). Edit `theme.css` for colors and fonts.

## Add or edit a 3D topic

Topics live in `topics.py`. Each one lists its blocks (position and size on a 900 x 520 floor, plus a colour), the arrows between them, the numbered steps shown under the diagram, and a "where it breaks" list. Add an entry and rebuild to get a new topic page.

## Shaky Stack (3D game)

Playable at `/games/dice-stack/`. Source and the list of replaceable model slots are in `game-src/` (see `game-src/README-slots.md`). The built bundle is committed at `static/games/dice-stack/game.js`, so the site build needs no Node.
