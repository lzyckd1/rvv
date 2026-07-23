---
kind: frontend_style
name: 原生 CSS + 主题切换的极简前端样式系统
category: frontend_style
scope:
    - '**'
source_files:
    - style.css
    - index.html
---

该仓库是一个纯前端单页应用，采用最简化的原生 CSS 方案组织样式，无任何 CSS 框架、预处理器或构建工具。

**样式架构与组织方式**
- 单一样式文件 style.css（282 行），无 SCSS/LESS/Tailwind 等预处理或原子化工具链
- HTML 模板 index.html 直接通过 link 引入样式，JS 脚本使用 defer 加载
- 布局完全基于 Flexbox（.flex-horiz、.flex-grow 等自定义类）和表格布局，未使用 Grid
- 所有交互逻辑由内联 oninput/onclick 事件驱动，无组件化框架

**主题系统**
- 通过给 body 添加 dark、light、black 三个 class 实现三套主题
- 深色主题为主色调（默认 class="dark"），浅色主题用于对比
- 主题变量以硬编码色值形式分布在 CSS 中，如 #1D1D1B（背景）、#A6E22C（高亮名）、#67D8EF（类型）
- 针对 RISC-V 文档渲染的特定样式（.note-table、.tableblock、.boring、.op-load）在 dark 主题下单独覆盖

**设计约定与模式**
- 字体：正文使用 sans-serif，代码/指令使用 DejaVu Sans Mono monospace
- 滚动条：通过 ::-webkit-scrollbar-* 伪元素定制暗色滚动条外观，Firefox 用 scrollbar-color
- 可访问性：使用 ARIA 属性（role="treeitem"、aria-expanded、role="navigation"、tabindex）
- 交互反馈：悬停提示通过 .hover-base + .hover-text 组合实现纯 CSS tooltip
- 分页按钮 .page-btn 使用圆角 + 阴影营造悬浮卡片效果
- 搜索框自动聚焦，支持快捷键 accesskey="q"

**约束与建议**
- 新增 UI 元素应复用现有 flex 类（.flex-horiz、.flex-grow）而非内联 style
- 颜色需遵循已有主题语义，避免随意引入新色值
- 复杂交互建议从内联事件迁移到模块化 JS，保持样式与行为分离
- 如需扩展主题，应在 body class 选择器下统一覆盖，而非创建独立主题文件