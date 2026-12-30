# AGENTS.md

Nuxt 4 + Nuxt Content 3 的静态 Markdown 博客。全局约定见 `~/.codex/AGENTS.md`。项目资料按 [文档索引](.docs/README.md) 取用。

## 每次必读

- 开工读 [项目接续](.docs/codex-context/README.md)，按索引核对现役进度。修改子目录前先读目标路径上的 AGENTS.md。核对本次技能与工具可用性，沿用当次任务的合并、推送、发布和浏览器授权。
- 提交走 `$commit`，保留项目钩子，避免漏掉提交门禁。

## 触发式索引

| 改什么之前 | 读哪份 | 不读的后果 |
| --- | --- | --- |
| 首页 `HeroTitle.vue` 或 shader | [首页标题](.docs/hero-title.md) | 解除画布宽度约束会缩小或错位，把真文本挪进 canvas 会让搜索引擎拿到空标题 |
| 徽章的预设、解析或渲染 | [徽章](.docs/badges.md) | 静默滤掉未知 key，或误把 schema 当作已经有效的守卫 |
| 搜索索引、匹配或分段 | [搜索](.docs/search.md) | 分词可能漏掉中文，新增 fetch 路由漏列会造成线上 404 |
| 搜索引擎验证、SEO 或发布通知 | [SEO](.docs/seo.md) | 丢失端口、提交草稿、把受限接口当普通推送或部署前过早通知 |
| 改 pnpm 配置、升级 pnpm 或钩子报错 | [pnpm 与钩子](.docs/pnpm-and-hooks.md) | 误删 `verifyDepsBeforeRun: false` 会让无 TTY 提交失败 |
| 浏览器验证、Markdown 改完不更新或 dev 文章页突然 404 | [验证陷阱](.docs/verification-traps.md) | 旧模块、旧数据库或后台标签页会让验证失真 |
| 新增依赖或更换技术方案 | [技术选型](.docs/stack-decisions.md) | 重踩已验证不适用的方案 |
| 新增文件，或改 MDC 组件与配置 | [目录与 MDC](.docs/directory-layout.md) | `app/mdc.config.ts` 放错位置会静默失效 |
| 改样式、链接、页面背景，或写文章、加插图 | [样式与写作](.docs/style-and-authoring.md) | 插槽样式、页内导航、全文背景或 Markdown 样式可能静默回退 |
| 新增或修改测试、构建断言 | [验证分工](.docs/verification-traps.md#守门机制与验证分工) | 只查汇总或 HTML 可能漏掉单页坏产物、样式和正文 |

## 技术栈速览

- [`SITE.locale`](app/config.ts) 是 HTML 语言、日期格式、RSS 语言和标签排序的唯一真源。
- 锁定 `@nuxtjs/mdc` 版本与 `@nuxt/content` 的传递依赖一致，供 `app/mdc.config.ts` 在 pnpm 严格布局下直接导入。MDC 由 Content 接入，禁止重复注册模块。
- `better-sqlite3` 必须在 [allowBuilds](pnpm-workspace.yaml) 放行，Content 依赖这个原生存储后端。

## 目录结构约定

- 页面取数统一走 [posts.ts](app/utils/posts.ts)，让文章来源一致。数据库 I/O 与 `pureXxx` 纯计算分开，便于直接测排序、分组和查邻边界。
- 页面与 RSS 共用 [isPublishedPost](shared/utils/posts.ts) 过滤草稿，纯判断由 `isVisiblePost` 承担，避免发布面分叉并保持 dev／生产两支可测。
- `.prose` 由 `ContentRenderer` 直接承担。再套一层会让相邻元素选择器只匹配包装层，正文间距失效。
- 链接、canonical、sitemap 和 RSS 路径统一无尾斜杠，两种形式同时预渲染会争写同一个 `index.html`。

## MDC 组件约定

- 自定义 MDC 放 `app/components/mdc/` 并全局注册，Prose 覆写放 `app/components/content/`。自定义名避开 HTML 标签，错放或撞名会静默渲染失败。属性值避开转义引号，以免整块 MDC 留成原文。
- 新增 MDC 组件同步 [RSS 转换](server/utils/feed.ts)，RSS 序列化不经过 Vue。图标类名用字面量，否则 UnoCSS 扫不到。

## 样式归属

- 单组件样式放 SFC 的无 `scoped` 样式块，插槽选择器会受作用域限制。跨组件或 Markdown 样式放全局 CSS，组件外观用 `--c-*` 语义变量和手写 CSS。
- 保留 UnoCSS 默认提取与现有 reset。自定义提取器会误判 SFC 并静默丢工具类；reset 提供边框所需的默认样式。
- 手写链接加 `.tinter` 或 `.highlighter`，让链接有可辨识的反馈。
- 外站和 `/rss.xml` 用 `target="_blank" rel="noreferrer"`，避免读者丢失博客页。Markdown 外链由 `ProseA` 处理，模板手写。站内同页，页内锚点用 `NuxtLink`，避免重复点击时恢复到旧滚动位置。
- 移除没有定义且没有用途的类名，避免留下误导性的样式钩子。全屏背景按视口铺设，避免被正文列宽裁限。

## 图片约定

图片放 `public/images/`，Markdown 用站内绝对路径，提交前压缩，尺寸见 [插图指南](README.zh-CN.md#插图)。禁用图片优化模块，Nitro 预渲染的 `extractLinks` 只扫描 `href`，漏生成的 `src` 或 `srcset` 会导致线上裂图。

## 守门机制

- Husky 校验提交和推送，推送前跑类型检查和测试。[部署工作流](.github/workflows/deploy.yml) 独立执行全量 lint、类型检查、测试与构建，构建包含产物断言。
- 单测覆盖纯逻辑和源码契约，产物断言覆盖最终页面及发布面。逐页、逐篇核对，避免其他页面掩盖坏页。核对实际样式、正文非空和标题来源，空壳页面也能正常产出 HTML。
- 校验放外部 [verify-build 脚本](scripts/verify-build.ts)，使单项检查能在构建之外运行。

## 注释约定

当前实现的因果和禁令理由留在代码或规则旁。已经结束的迁移经过查 Git，避免在现行注释里混入历史前提。

## 文档同步规则

变更行为时同步 README 和对应的按需文档。新增文档或改变判据时同步触发索引和 [.docs 索引](.docs/README.md)，避免沿用过时判断。分工见 [协作文档布局](.docs/agent-doc-layout.md)。

## 写文章约束

新文章用 `pnpm new "标题" [slug]`，避免日期错位，中文标题无法推导时显式传 ASCII slug。中文引号直接写 `“”`，`remark-smartypants` 会转反开引号。普通正文链接直接写 Markdown，由全局 CSS 加 `.highlighter` 效果。特殊链接和代码块见 [写作约定](.docs/style-and-authoring.md#写文章约束)。

## Agent skills

- GitHub Issues 用 `gh`，入口见 [Issue tracker](docs/agents/issue-tracker.md)。
- 领域文档采用单上下文，根级 `CONTEXT.md` 和 `docs/adr/` 按需建立，见 [Domain docs](docs/agents/domain.md)。保留 `docs/agents/` 路径，技能按该位置读取配置。
