<h1 align="center">
<picture>
  <source media="(max-width: 540px)" srcset="./.github/media/cover-small.png">
  <img width="100%" src="./.github/media/cover.png" alt="Hubery’s Blog · HuberyYang Studio">
</picture>
</h1>

<p align="center">Read Hubery Yang’s frontend notes or follow a Markdown post through the Nuxt build.</p>

<p align="center"><strong>English</strong> · <a href="./README.zh-CN.md">简体中文</a>　　<strong><a href="https://blog.huberyyang.site/">Read</a></strong> · <a href="https://blog.huberyyang.site/rss.xml">RSS</a> · <a href="content/blog/">Posts</a></p>

<p align="center"><a href="./package.json"><img alt="Nuxt · 4" src="https://img.shields.io/badge/Nuxt-4-485366?style=flat"></a> <a href="https://blog.huberyyang.site/rss.xml"><img alt="RSS · full" src="https://img.shields.io/badge/RSS-full-485366?style=flat"></a> <a href="./package.json"><img alt="Node · 22.12+" src="https://img.shields.io/badge/Node-22.12%2B-485366?style=flat"></a> <a href="./LICENSE"><img alt="Code · MIT" src="https://img.shields.io/badge/Code-MIT-c89627?style=flat"></a></p>

## From a paragraph to its source

Open the [blog](https://blog.huberyyang.site/) and press `⌘K` or `Ctrl+K`. Search for a phrase from an article. Use the arrow keys and Enter to open a matching section, or Esc to close search.

The filename determines the URL. A file named `hello.md` in [content/blog](content/blog/) becomes `/posts/hello`. Compare the Markdown with the rendered headings and examples. The [RSS feed](https://blog.huberyyang.site/rss.xml) carries full posts.

## Preview a draft

Use Node.js 22.12.0 or later and pnpm. Start in the project root. The development server normally listens on `http://localhost:3000`.

```sh
pnpm install
pnpm dev
```

In a second terminal, create a draft with an explicit slug. For a title that produces a usable slug you can omit the second argument.

```sh
pnpm new "布局笔记" layout-notes
```

The generator sets the date and marks the post as a draft. Keep `draft: true` while editing. Drafts appear locally and stay out of the production pages and RSS. Files beginning with an underscore are ignored.

```yaml
---
title: 布局笔记
description: 记录一行卡片的宽度变化
date: 2026-07-26
tags: [CSS]
draft: true
---
```

`title`, `description` and `date` are required. `updatedDate` is optional. Tags create archive links. Status badges follow the order in [app/config.ts](app/config.ts). Choose up to three of `wip`, `translated`, `outdated`, `featured` and `readingNote`. Never put `draft` in the badge list. The build adds it from the draft field.

### Writing with MDC

Nuxt Content reads the Markdown collection. MDC embeds Vue components and Shiki highlights code in both themes. Use Chinese quotation marks directly when writing in Chinese.

| Content | Syntax or directory |
| --- | --- |
| Callouts | `::note`, `::tip`, `::warning`, `::caution` |
| Examples | `::demo` with `:demo-counter` or `:demo-motion` |
| Figures | `::illustration` with `src`, `alt`, `width`, `height` |
| Code annotations | `[!code highlight]`, `[!code ++]`, `[!code --]`, `[!code focus]` |

Use `app/components/mdc/` for custom components and `app/components/content/` for Prose overrides.

### Illustrations

Resize and compress illustrations before adding them to `public/images/`. A 1344px WebP is a useful starting point for a full-width figure. Reference it as `/images/name.webp`.

## Search and installation

The build splits posts at second- and third-level headings. The [search dialog](app/components/SearchDialog.vue) loads the static index on first use. [Matching](app/utils/search.ts) requires every space-separated term and ranks title matches above tags, breadcrumbs and body text. Substring matching also finds short phrases inside longer Chinese terms.

The [installation manifest](public/pwa-b00/manifest.json) opens the homepage in a separate window. Reading still needs a connection. The site does not register a service worker.

## Build and verify

Chrome or Chromium renders the social images during the Nuxt static build. The output goes to `.output/public/`.

```sh
pnpm lint
pnpm typecheck
pnpm test
pnpm build
pnpm preview
```

`pnpm verify:build` repeats the [output checks](scripts/verify-build.ts) for missing images, draft leakage, component rendering and code blocks. Check `robots.txt`, `sitemap.xml`, `rss.xml`, `404.html` and `_og/s/` in the output.

[GitHub Actions](.github/workflows/deploy.yml) checks pushes and pull requests. Changes to the site publish from `main` after the checks pass. Documentation edits skip deployment. Search notifications run on schedule or by request and use the last published snapshot. Read the [SEO notes](.docs/seo.md) before using `pnpm search:submit` or `pnpm search:restore`.

## Reuse

See the [MIT license](LICENSE) for the code. Check the rights to articles, images and third-party material separately before republishing.

---

[**HuberyYang Studio**](https://github.com/HuberyYang-Studio) · [MIT](./LICENSE) · [Hubery Yang](https://github.com/Hub-yang)
