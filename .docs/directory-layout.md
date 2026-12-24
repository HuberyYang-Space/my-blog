# 目录结构

> 新增文件，或修改取数、正文结构、MDC 组件与配置前读。常驻约束见 [AGENTS.md](../AGENTS.md)。

```
content.config.ts        # collection schema(根级)
content/blog/*.md        # 文章正文
vitest.config.ts         # 运行 test/ 下的逻辑单测与源码守卫
test/                    # 纯逻辑、模板与 CSS 等源码契约的守卫
scripts/
├── new-post.ts          # pnpm new
├── verify-build.ts      # 产物断言(构建钩子调用 + pnpm verify:build 单独跑)
└── lib/                 # slugify.ts / post-template.ts,供 new-post 与单测共用
                         # (new-post 顶层有副作用,不能直接 import)
public/pwa-b00/          # 安装清单、金眼猫站标和 iOS 启动图，入口见 scripts/lib/pwa.ts
public/images/           # 正文插图(见 AGENTS.md「图片约定」)
shared/utils/            # app 与 server 双向自动导入(草稿过滤真源放这里)
server/
├── routes/              # Nitro 路由(rss.xml.ts、search-index.json.ts)
└── utils/               # server 侧自动导入(xml.ts 的 escapeXml —— 抽出来才可单测)
app/
├── app.vue
├── error.vue            # nuxt generate 据此产出根级 404.html
├── config.ts            # 站点级常量,同时被 nuxt.config.ts 导入 → 只能放纯常量
├── mdc.config.ts        # Shiki transformer;**必须在 app/ 下**,见下方说明
├── router.options.ts    # 滚动行为
├── assets/css/          # 只放"不属于任何单个组件"的样式,见 AGENTS.md「样式归属」
│   ├── global.css       # 入口,只做 @import 汇总,不写规则
│   ├── tokens.css       # 双主题语义变量
│   ├── reset.css        # 手写 reset
│   ├── links.css        # 三种可点击文本样式(多组件共用)
│   └── prose.css        # 正文排版,作用于 markdown 产出的 DOM
├── components/          # 自动导入,含 BaseLayout / PostLayout / SearchTrigger / SearchDialog
│   ├── OgImage/         # nuxt-og-image 的模板(Browser 渲染器)
│   ├── content/         # 覆写内置 Prose 组件(ProsePre / ProseTable / ProseImg)
│   └── mdc/             # 自定义 MDC 组件(Callout 族 / Demo 族 / Illustration)
├── pages/               # 文件路由
└── utils/               # 仅 app 侧自动导入:
                         #   posts.ts(取数层)、search.ts(搜索匹配)、badges.ts(徽章解析)、
                         #   clipboard.ts、error-copy.ts、animation.ts、
                         #   ambient-glow.ts(首页氛围光轨迹)
```

## 安装资源

[站点头部](../nuxt.config.ts)统一注入[安装声明](../scripts/lib/pwa.ts)。名称和主题色来自[安装清单](../public/pwa-b00/manifest.json)，入口和作用域均为根路径。图标来自 Hubery 的金眼猫定稿，透明 SVG、根目录 ICO、Apple 180 和两组普通与可裁切 PNG 直接使用原件。

启动图按 20 组屏幕逻辑尺寸和像素比分别输出横竖屏。用 Sharp 以 `72 × 像素比` 的边长渲染透明 SVG，居中合成到清单背景色的画布上，按 PNG 压缩等级 9 输出，单图不超过 100 KiB。桌面贴纸独立保留，无需参与合成。

## `app/mdc.config.ts` 不能放仓库根

MDC 按 `srcDir` 扫描该文件,Nuxt 4 的 srcDir 是 `app/`;放错位置**不报错**,只是配置被静默忽略
(`.nuxt/mdc-configs.mjs` 里仍是空数组),代码块照常渲染而标记语法不生效。

注意它与 [`content.config.ts`](../content.config.ts) 的位置规则**相反** —— 后者由 Content 模块
从仓库根扫描。

## 页面取数和正文边界

- **页面不直接调 `queryCollection`**。取数一律走 [`app/utils/posts.ts`](../app/utils/posts.ts),
  页面只负责渲染。三处各写各的取数会让"文章数据从哪来"没有统一答案,是新人最容易迷路的地方。
- **取数函数拆成两半**:`xxx()` 碰数据库,`pureXxx()` 只做计算(排序、分组、找相邻)。
  拆开是为了纯逻辑能单测 —— 而这些恰恰是最容易写错、错了又最难一眼看出的部分(顺序反了、边界少一项)。
  **一个函数"没法单测",通常就是这两半缠在一起的信号。**
- **草稿过滤的唯一真源是 [`shared/utils/posts.ts`](../shared/utils/posts.ts) 的 `isPublishedPost()`**。
  RSS 是 Nitro 路由,拿不到 app 侧的取数函数;若在两边各写一遍过滤条件,改动其一就会出现
  "站点上看不到、订阅源里却推送了"的漏网。
  同样拆成两半:`isVisiblePost(post, includeDrafts)` 是纯判定,`isPublishedPost()` 只负责把
  `import.meta.dev` 喂进去 —— 环境判断写死在判定里的话,单测永远只能覆盖到生产那一支。
- 正文容器 `.prose` 由 `ContentRenderer` 自己承担(`<ContentRenderer class="prose">`),
  **不要再在外面套一层 `<div class="prose">`** —— ContentRenderer 自带根元素,
  外面再包一层会让 `.prose > * + *` 只匹配到那个包装层,全文段落间距整体丢失。
- **路径一律不带尾斜杠**(`/about`、`/posts/<slug>`),链接、canonical、sitemap、RSS 四者对齐。
  不要为了"看起来像目录"去加尾斜杠:Nuxt 会把静态页按原生形式自动加入预渲染,爬虫又会从带斜杠的
  链接发现另一种形式,**两条路由抢写同一个 `index.html`**,产出末尾带残留字节的畸形 HTML,且不报错。
  这个坑已经踩过一次。

## MDC 组件约定

- **两个目录分工不同,不能混放**:

  | 目录 | 注册方式 | 放什么 |
  | :--- | :--- | :--- |
  | [`app/components/mdc/`](../app/components/mdc/) | MDC 模块注册,带 `global: true` | 自定义组件(`::note`、`::demo`、`::illustration`) |
  | [`app/components/content/`](../app/components/content/) | Content 模块注册,**不带 global** | 覆写内置 Prose 组件(`ProsePre`/`ProseTable`/`ProseImg`/`ProseA`) |

  `MDCRenderer` 运行时走 Vue 的 `resolveComponent`,只认全局注册。自定义组件放进 `content/`
  不会报错,只会在页面上留下原样的 `::组件名`。

- **组件名不能与任何 HTML 标签重名**。MDC 解析节点时先查一遍原生标签表(`ignoreTag()`),命中的
  名字直接按元素渲染,压根不去找同名组件 —— `::figure` 会变成一个裸 `<figure>`,props 原样挂成
  属性、内容完全不渲染,**且不报错**。`figure` / `header` / `aside` / `section` / `main` / `dialog`
  / `menu` 都在表里。插图组件因此叫 `Illustration` 而非 `Figure`。

- **组件属性值里不要用转义引号**(`title="…\"x\""`)。`\"` 不会被识别成转义,整个块直接不解析、
  原样当普通文字输出,同样不报错。需要引号时换个说法绕开。

- **新增 MDC 组件要同时在 [`server/utils/feed.ts`](../server/utils/feed.ts) 加 RSS 转换规则**。
  RSS 全文是从正文 AST 直接序列化的,不经过 Vue 组件 —— 没有规则的组件会原样变成阅读器不认识的
  `<组件名>` 标签,里面的内容要么裸露、要么(交互演示)是一片空白。漏了由产物断言 `rss` 拦下,
  组件名直接取自 `app/components/mdc/` 目录,不需要另外登记。

- 图标类名必须是**源码里的字面量**(`'i-ph-info'`),不能拼接(`` `i-ph-${type}` ``)。UnoCSS 靠扫描
  源码文本收集候选类名,拼接结果不在源码里,产物中就没有对应规则,图标是空的。

## 文档目录

| 目录 | 内容 |
| :--- | :--- |
| `.docs/` | 叙述性文档,索引见 [`README.md`](README.md) |
| [`docs/agents/`](../docs/agents/) | agent skill 的运行时配置。**路径被 skill 硬编码,不能挪** |
