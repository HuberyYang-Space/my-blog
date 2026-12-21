# .docs/

本索引记录排查过程、失败案例、选型理由和实现细节的阅读入口。
现役约束和简短理由在 [AGENTS.md](../AGENTS.md)。分工见 [协作文档布局](agent-doc-layout.md)。

| 文档 | 什么时候读 |
| :--- | :--- |
| [`stack-decisions.md`](stack-decisions.md) | 想换掉或新增一个依赖时 |
| [`nuxt-ui-evaluation.md`](nuxt-ui-evaluation.md) | 想引入 UI 组件库时 |
| [`directory-layout.md`](directory-layout.md) | 新增文件，或改取数、页面结构、MDC 组件和配置前 |
| [`pnpm-and-hooks.md`](pnpm-and-hooks.md) | 提交钩子报错、要改 pnpm 配置或升级 pnpm 时 |
| [`verification-traps.md`](verification-traps.md) | 浏览器验证前、Markdown 不更新或开发环境文章页全 404 时，以及新增测试或产物断言前 |
| [样式与写作](style-and-authoring.md) | 改样式、链接、背景，或写文章、加插图前 |
| [`hero-title.md`](hero-title.md) | 改首页标题特效之前 |
| [`badges.md`](badges.md) | 改徽章之前 |
| [`search.md`](search.md) | 改搜索之前 |
| [`seo.md`](seo.md) | 改搜索引擎验证、robots、sitemap 元信息或发布提交通知之前 |
| [`搜索引擎接入执行计划`](plans/2026-11-03-search-discovery.md) | 审核与执行搜索引擎接入方案 B 时 |
| [`agent-doc-layout.md`](agent-doc-layout.md) | 想动这套文档布局本身时 |
| [`codex-context/README.md`](codex-context/README.md) | 接续项目、查看 Codex 接入状态与协作记录时 |

agent skill 的运行时配置在 [`docs/agents/`](../docs/agents/),不在这里 —— 那个路径被
mattpocock-skills 硬编码引用,挪走会让 skill 静默找不到文件。
