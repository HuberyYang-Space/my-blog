# 样式、插图与写作

> 改样式、链接或全屏背景，或写文章、加插图之前读。

## 样式归属

**由样式作用的范围决定文件归属。**

| 使用者 | 写在哪 |
| :--- | :--- |
| 只有一个组件 | 该组件 SFC 的 `<style>`(**不加 `scoped`**,理由见下) |
| 多个组件,或作用于 markdown 产出的 DOM | [`app/assets/css/`](../app/assets/css/) 下对应的全局文件 |

- 一律用 `var(--c-*)` 语义变量手写 CSS,不用 UnoCSS 工具类表达组件外观 ——
  这样样式层与工具类框架解耦,将来换框架时正文与组件外观都不用动。
- **`<style>` 不要加 `scoped`**:`scoped` 对插槽内容无效(插槽内容带的是父组件的 scope 属性),
  `.callout-body > * + *` 这类作用于 slot 的规则会直接失效。
- **跨组件边界的选择器留在全局**。`.prose pre` 横跨
  [`app/pages/posts/[slug].vue`](../app/pages/posts/[slug].vue) 与
  [`app/components/content/ProsePre.vue`](../app/components/content/ProsePre.vue),
  归 [`app/assets/css/prose.css`](../app/assets/css/prose.css);`ProsePre` 自己的外框
  (`.code-block*`)才写进组件。
- **UnoCSS 会扫 `<style>` 块里的 CSS 属性值当类名候选**(`position: absolute` → 生成 `.absolute`,
  `animation: … ease-out` → `.ease-out`）。当时产物多出 8 条未使用的规则，
  `absolute` / `fixed` / `ease-in-out` / `ease-out` / `flex-shrink` / `h1` / `outline` /
  `tabular-nums`，压缩前合计 444 B，占当时工具类 CSS 的 1.5%，与手写 CSS、模板类名无碰撞。
  项目接受这部分体积，保留默认提取器。具体失效场景见
  [`uno.config.ts`](../uno.config.ts) 顶部,一句话是:正则分不清真样式块和注释里提到的 `<style>`,
  踩中时整页工具类静默消失,而构建成功、且只在 dev 复现。注意 `content.pipeline.exclude` 也
  **不管用** —— 那个按模块 id 过滤,而 UnoCSS 扫的是整个 `.vue` 文件,不是 Vite 拆出来的
  `?vue&type=style` 子模块。
- **reset 已预置 `border-style: solid; border-width: 0`**,用边框工具类直接写 `border-b` 即可,
  不需要再补 `border-0` / `border-solid`。(CSS 的 `border-style` 初始值是 `none`,而 `none` 会把
  任何宽度折算成 0 —— 不预置的话每个用边框的地方都得踩一次,还得各写一段注释解释。)
- **链接必须挂 `.tinter` 或 `.highlighter`**。全局 `a` 规则是 `color: inherit` + 无下划线,
  且没有通用 `a:hover` —— 不挂样式的链接与周围纯文本在视觉上完全无法区分,悬停也毫无反馈。
- **离开博客的链接一律 `target="_blank"`,保证博客标签页始终在**。范围是外站地址与 `/rss.xml`(同源但不是页面,
  同页打开会把博客换成一屏 XML);站内路由与页内锚点照常同页跳转,否则每点一次多一个标签页。
  文章里的 Markdown 外链由 [`ProseA.vue`](../app/components/content/ProseA.vue) 统一加,写文章不用管;
  模板里的外链要手写 `target="_blank" rel="noreferrer"`。漏写不报错,只是点了会替换掉博客标签页,
  由产物断言 `external-link` 逐页拦截。
- **页内锚点(`#id`)一律用 `NuxtLink`,不要写裸 `<a href="#id">`**。裸链接由浏览器自己跳,vue-router
  事后只收到一次 popstate、当成后退/前进,拿离开该锚点那一刻存下的滚动位置去还原 —— 同一个锚点
  第二次点击会落回上次离开时的位置,表现为"点了没反应",不报错。文章大纲踩过一次。
  正文里的 Markdown 锚点(脚注)已由 [`ProseA.vue`](../app/components/content/ProseA.vue) 走 `NuxtLink`。
  产物里两种写法都渲染成 `href="#id"`,产物断言分不出,由单测
  [`test/in-page-anchor.test.ts`](../test/in-page-anchor.test.ts) 读模板源码拦截。
- **不要留没有定义的类名**。`class="copy-contact"` 这种"看起来像钩子、实际零样式"的名字会误导下一个人
  去找它的定义。要么给它写样式,要么删掉。

## 关于页作品链接

[作品链接组件](../app/components/AboutWorks.vue)的 `works` 按显示顺序维护地址、站名和[站标组件](../app/components/WorkLogo/)。站标内联为装饰性 SVG，链接名称由可见文字提供。每个链接整体换行。站名作为链接的直接子元素使用[全局 `.highlighter`](../app/assets/css/links.css)，悬停站标、站名或用键盘聚焦链接时，底纹铺满站名，不覆盖站标。触控时点击区域至少 44px 高。

金眼猫取自工作室品牌库对应站点的 `sites/<站点>/favicon.svg`。替换时保留 `viewBox`，移除固定尺寸与标题，给各图层的眼睛加 `work-eye`。鼠标移入或键盘聚焦时眨眼一次，减少动态效果时保留文字反馈。50practice 使用该项目的 `public/logo.svg`，来源和许可见[图标声明](../public/material-icons-license.txt)。

## 图片约定

- 正文插图放 [`public/images/`](../public/images/),markdown 里用站内绝对路径引用(`/images/x.webp`)。
- **图片在提交进仓库前就要压缩和定尺寸**。正文宽度及 WebP 建议见 [插图指南](../README.zh-CN.md#插图)。
- **刻意不接图片优化模块**。那类模块靠构建期生成各尺寸落盘,而 Nitro 的预渲染爬虫只从 `href`
  属性发现链接(`extractLinks` 里 `if (!node.attributes?.href) return`),`<img src>` 与 `srcset`
  完全不在扫描范围 —— HTML 里的地址指向从未生成的文件,构建照样成功,只有线上访问才发现图裂了。
  为一点体积收益引入一个没有兜底的静默失败,不划算。
- 产物里任何 `<img src>` 指向不存在的文件都会让构建失败,见 [验证分工](verification-traps.md#守门机制与验证分工)。

## 写文章约束

- 新建文章用 `pnpm new "标题" [slug]`,不要手写 frontmatter —— `date` 手打容易错(错一天不报错,
  只会让排序与前后篇导航悄悄错位)。中文标题推导不出 ASCII slug 时脚本会要求显式传入,不擅自音译。
- ESLint 会把 Markdown 里的 `ts` / `js` 代码块当**独立源文件**解析。贴不完整的语法片段(如裸的 `theme: { ... }`
  对象字面量)会报 `Parsing error: Expression expected`,且无法自动修复。两种解法:把片段补成语法完整的代码
  (包进 `export default defineConfig({ ... })` 之类),或换用不参与 lint 的 `text` 语言标签。
- **中文引号要直接打 `“”`,不要指望自动转换**。本项目不启用 `remark-smartypants` —— 它会把 `到"标题"`
  的开引号也转成收引号(`到”标题”`),方向是错的、比不转更糟。
- **文章里的链接一律是 `.highlighter` 样式(与关于页一致),直接写 Markdown `[文字](url)` 即可**,由
  [`links.css`](../app/assets/css/links.css) 的 `.prose a:not([class]):not([data-footnote-ref])` 自动套用。
  不要逐个补 `{.highlighter}`,更不要挂 `{.tinter}` 或改写成裸 HTML `<a>`:挂了任何类都会退出这条自动规则,
  漏一个不报错,只会悄悄变样。唯一该挂类的情况是换品牌色:`[Vue](url){.highlighter .[--tint:var(--c-brand-vue)]}`。
  脚注编号(`data-footnote-ref`)是刻意的例外,留在 `.tinter`,上标数字挂常驻下划线和色块太抢眼。

## 全屏背景

背景相对视口铺满。放在带 `max-w-2xl` 一类约束的内容列中会被限宽，表现为页面中央的一块色块。

全屏常驻背景优先用 `position: fixed; inset: 0`，脱离文档流并随视口大小伸缩。用 `100vw`
破框时，视口宽度可能包含滚动条并造成横向滚动。核对祖先节点的 `transform`、`filter`、
`perspective` 和 `contain`，它们可能重建包含块，使固定定位改为相对祖先节点。
