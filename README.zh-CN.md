<h1 align="center">
<picture>
  <source media="(max-width: 540px)" srcset="./.github/media/cover-small.png">
  <img width="100%" src="./.github/media/cover.png" alt="Hubery’s Blog · HuberyYang Studio">
</picture>
</h1>

<p align="center">读 Hubery Yang 的前端笔记，或从 Markdown 源文件看一篇文章如何生成。</p>

<p align="center"><a href="./README.md">English</a> · <strong>简体中文</strong>　　<strong><a href="https://blog.huberyyang.site/">读博客</a></strong> · <a href="https://blog.huberyyang.site/rss.xml">订阅</a> · <a href="content/blog/">文章源码</a></p>

<p align="center"><a href="./package.json"><img alt="Nuxt · 4" src="https://img.shields.io/badge/Nuxt-4-485366?style=flat"></a> <a href="https://blog.huberyyang.site/rss.xml"><img alt="RSS · full" src="https://img.shields.io/badge/RSS-full-485366?style=flat"></a> <a href="./package.json"><img alt="Node · 22.12+" src="https://img.shields.io/badge/Node-22.12%2B-485366?style=flat"></a> <a href="./LICENSE"><img alt="Code · MIT" src="https://img.shields.io/badge/Code-MIT-c89627?style=flat"></a></p>

## 从一段文字找到源码

打开[博客](https://blog.huberyyang.site/)，按 `⌘K` 或 `Ctrl+K`，输入文中记得的几个字。方向键选择结果，回车直达小节，Esc 关闭搜索。

文章路径由文件名决定。[content/blog](content/blog/) 里的 `hello.md` 对应 `/posts/hello`。可以对照 Markdown 源码和页面上的标题、示例。订阅 [RSS](https://blog.huberyyang.site/rss.xml) 可阅读文章全文。

## 预览草稿

使用 Node.js 22.12.0 或更高版本和 pnpm，在项目根目录启动。开发服务器默认使用 `http://localhost:3000`。

```sh
pnpm install
pnpm dev
```

另开一个终端，给中文标题指定英文路径。标题本身能生成合适的路径时，可以省略第二个参数。

```sh
pnpm new "布局笔记" layout-notes
```

脚本会填入当天日期并默认设为草稿。写作时保留 `draft: true`，草稿仅在开发模式可见，不进入正式页面和 RSS。文件名以下划线开头时会跳过收录。

```yaml
---
title: 布局笔记
description: 记录一行卡片的宽度变化
date: 2026-07-26
tags: [CSS]
draft: true
---
```

标题、摘要和发布日期必填，可用 `updatedDate` 标记更新时间。标签生成归档链接。状态徽章按 [app/config.ts](app/config.ts) 的顺序显示，可从 `wip`、`translated`、`outdated`、`featured` 和 `readingNote` 中选至多三个。`draft` 由草稿字段自动生成，手写进徽章列表会导致构建失败。

### 在 Markdown 里用组件

Nuxt Content 读取文章集合。MDC 负责在正文中嵌入 Vue 组件，Shiki 提供深浅两套代码高亮。中文引号请直接输入“”这对字符。

| 内容 | 写法或位置 |
| --- | --- |
| 提示框 | `::note`、`::tip`、`::warning`、`::caution` |
| 交互示例 | `::demo` 内放 `:demo-counter` 或 `:demo-motion` |
| 插图 | `::illustration` 配合 `src`、`alt`、`width`、`height` |
| 代码标记 | `[!code highlight]`、`[!code ++]`、`[!code --]`、`[!code focus]` |

自定义组件放在 `app/components/mdc/`，覆盖 Prose 组件时使用 `app/components/content/`。

### 插图

插图先压缩再放到 `public/images/`，通栏图可从 1344px 宽的 WebP 开始，正文用 `/images/name.webp` 引用。

## 搜索与安装

构建时按二、三级标题切分文章。[搜索框](app/components/SearchDialog.vue)首次打开才加载静态索引。[匹配逻辑](app/utils/search.ts)要求命中全部空格分隔的关键词，依次优先考虑标题、标签、面包屑和正文。用子串匹配，搜索「标注」也能找到「高亮标注」。

通过[安装清单](public/pwa-b00/manifest.json)添加到主屏幕后，点击图标会在独立窗口打开首页。站点没有注册 Service Worker，阅读仍需联网。

## 构建与核验

Nuxt 生成静态站点时需要 Chrome 或 Chromium 渲染分享图，产物写入 `.output/public/`。

```sh
pnpm lint
pnpm typecheck
pnpm test
pnpm build
pnpm preview
```

`pnpm verify:build` 可单独重跑[产物检查](scripts/verify-build.ts)，排查图片缺失、草稿误入订阅、组件与代码块渲染问题。还要检查 `robots.txt`、`sitemap.xml`、`rss.xml`、`404.html` 和 `_og/s/`。

[GitHub Actions](.github/workflows/deploy.yml) 检查推送和拉取请求。站点内容合入 `main` 并通过检查后自动发布，纯文档变更跳过部署。搜索通知按原计划运行，也可手动触发，使用最近一次已发布的快照。执行 `pnpm search:submit` 或 `pnpm search:restore` 前先查看[接入说明](.docs/seo.md)。

## 内容使用

代码许可见 [MIT](LICENSE)。转载文章、图片或第三方素材前，请分别确认相应授权。

---

[**HuberyYang Studio**](https://github.com/HuberyYang-Studio) · [MIT](./LICENSE) · [Hubery Yang](https://github.com/Hub-yang)
