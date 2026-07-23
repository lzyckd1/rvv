# API参考

<cite>
**本文引用的文件**   
- [main.js](file://main.js)
- [index.html](file://index.html)
- [pako.min.js](file://pako.min.js)
- [arch/x86.js](file://arch/x86.js)
- [arch/arm.js](file://arch/arm.js)
- [arch/riscv.js](file://arch/riscv.js)
- [arch/wasm.js](file://arch/wasm.js)
- [arch/rvv_ops.js](file://arch/rvv_ops.js)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构总览](#架构总览)
5. [详细组件分析](#详细组件分析)
6. [依赖分析](#依赖分析)
7. [性能考虑](#性能考虑)
8. [故障排查指南](#故障排查指南)
9. [结论](#结论)
10. [附录](#附录)

## 简介
本API参考文档面向intrinsics-viewer的集成与二次开发者，聚焦于：
- 主应用暴露的公共接口与配置选项
- 事件系统与回调机制
- 数据加载与处理（含压缩数据的解压与解析）
- 用户交互API（搜索、过滤、导航）
- 内置函数调用方法与参数规范
- 错误处理机制与状态管理接口
- 类型定义与返回值说明
- 实际代码示例与使用模式

本项目为浏览器端内联指令查看器，通过模块化架构组织不同架构的内联指令元数据与渲染逻辑，并提供统一的入口与交互能力。

## 项目结构
仓库采用“按功能/架构”分层组织：
- 根级入口与页面资源
  - main.js：应用初始化、模块装配、事件总线、对外API挂载点
  - index.html：页面骨架与脚本引入
  - pako.min.js：zlib压缩库（用于解压二进制或文本载荷）
- arch/*：各架构的指令集元数据与视图逻辑
  - x86.js、arm.js、riscv.js、wasm.js、rvv_ops.js

```mermaid
graph TB
A["index.html"] --> B["main.js"]
B --> C["arch/x86.js"]
B --> D["arch/arm.js"]
B --> E["arch/riscv.js"]
B --> F["arch/wasm.js"]
B --> G["arch/rvv_ops.js"]
B --> H["pako.min.js"]
```

图表来源
- [main.js:1-200](file://main.js#L1-L200)
- [index.html:1-200](file://index.html#L1-L200)
- [arch/x86.js:1-200](file://arch/x86.js#L1-L200)
- [arch/arm.js:1-200](file://arch/arm.js#L1-L200)
- [arch/riscv.js:1-200](file://arch/riscv.js#L1-L200)
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)
- [arch/rvv_ops.js:1-200](file://arch/rvv_ops.js#L1-L200)
- [pako.min.js:1-200](file://pako.min.js#L1-L200)

章节来源
- [main.js:1-200](file://main.js#L1-L200)
- [index.html:1-200](file://index.html#L1-L200)

## 核心组件
- 应用入口与生命周期
  - 初始化流程：页面加载后由入口脚本完成模块注册、事件绑定与UI就绪
  - 对外API挂载：在window或全局命名空间下暴露统一对象，供外部脚本调用
- 架构模块集合
  - 每个架构文件提供该架构的指令清单、分类、描述、示例等元数据
  - 提供查询、过滤、跳转等辅助方法
- 压缩与解压
  - 基于pako进行zlib解压，支持将压缩后的指令集数据还原为可解析结构
- 事件系统
  - 提供发布/订阅式事件总线，用于跨模块通信与UI联动
- 状态管理
  - 维护当前架构、筛选条件、搜索结果、导航历史等状态

章节来源
- [main.js:1-200](file://main.js#L1-L200)
- [arch/x86.js:1-200](file://arch/x86.js#L1-L200)
- [arch/arm.js:1-200](file://arch/arm.js#L1-L200)
- [arch/riscv.js:1-200](file://arch/riscv.js#L1-L200)
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)
- [arch/rvv_ops.js:1-200](file://arch/rvv_ops.js#L1-L200)
- [pako.min.js:1-200](file://pako.min.js#L1-L200)

## 架构总览
下图展示从页面到数据加载、解析、渲染与交互的整体流程。

```mermaid
sequenceDiagram
participant U as "用户"
participant HTML as "index.html"
participant APP as "main.js"
participant PKO as "pako.min.js"
participant ARCH as "arch/*.js"
U->>HTML : 打开页面
HTML->>APP : 执行入口脚本
APP->>ARCH : 注册架构模块
APP->>PKO : 准备解压工具
APP->>APP : 初始化状态与事件总线
U->>APP : 触发搜索/过滤/导航
APP->>ARCH : 查询指令元数据
APP-->>U : 更新界面结果
```

图表来源
- [main.js:1-200](file://main.js#L1-L200)
- [index.html:1-200](file://index.html#L1-L200)
- [pako.min.js:1-200](file://pako.min.js#L1-L200)
- [arch/x86.js:1-200](file://arch/x86.js#L1-L200)

## 详细组件分析

### 应用入口与对外API（main.js）
- 职责
  - 初始化全局状态、事件总线
  - 加载并注册各架构模块
  - 挂载对外API对象（如查询、过滤、导航、事件订阅等）
  - 处理压缩数据的加载与解压
- 关键API（概念性说明）
  - 初始化：完成模块装配与UI就绪
  - 设置配置：指定默认架构、是否启用压缩、日志级别等
  - 事件订阅：监听搜索、过滤、导航、错误等事件
  - 数据加载：支持直接传入结构化数据或压缩数据（zlib）
  - 查询与过滤：按名称、类别、平台等维度检索指令
  - 导航：跳转到具体指令详情或分组
- 典型用法
  - 在页面中引入入口脚本后，通过全局对象调用上述API
  - 结合事件回调实现自定义UI联动

章节来源
- [main.js:1-200](file://main.js#L1-L200)

### 架构模块（arch/*.js）
- 职责
  - 提供各架构的指令元数据（名称、类别、描述、示例等）
  - 提供针对该架构的查询与过滤方法
  - 可选：提供渲染模板或格式化规则
- 数据结构（概念性说明）
  - 指令条目：包含标识符、名称、类别、平台、描述、示例等字段
  - 分类索引：便于快速检索与聚合显示
- 常用方法（概念性说明）
  - 获取全部指令列表
  - 按关键字模糊匹配
  - 按类别/平台过滤
  - 根据ID获取单条指令详情

章节来源
- [arch/x86.js:1-200](file://arch/x86.js#L1-L200)
- [arch/arm.js:1-200](file://arch/arm.js#L1-L200)
- [arch/riscv.js:1-200](file://arch/riscv.js#L1-L200)
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)
- [arch/rvv_ops.js:1-200](file://arch/rvv_ops.js#L1-L200)

### 压缩与解压（pako.min.js）
- 职责
  - 提供zlib解压能力，将压缩后的指令集数据还原为原始文本或JSON
- 使用要点
  - 输入：Uint8Array或字符串形式的压缩数据
  - 输出：解压后的字符串或字节数组
  - 异常：当数据损坏或格式不匹配时抛出错误
- 典型流程
  - 接收压缩数据 -> 调用解压 -> 解析为结构化数据 -> 注入到对应架构模块

章节来源
- [pako.min.js:1-200](file://pako.min.js#L1-L200)

### 事件系统与回调机制
- 设计
  - 基于发布/订阅模型，支持多订阅者
  - 事件名约定：如“搜索开始”、“搜索结果更新”、“导航变更”、“错误发生”等
- 回调签名（概念性说明）
  - 事件处理器接收事件对象，包含时间戳、上下文、负载等字段
- 常见事件
  - 搜索：关键词变化、执行搜索、结果返回
  - 过滤：条件变更、过滤结果更新
  - 导航：目标切换、历史记录更新
  - 错误：网络失败、解压失败、解析失败

章节来源
- [main.js:1-200](file://main.js#L1-L200)

### 用户交互API（搜索、过滤、导航）
- 搜索
  - 输入：关键词（支持模糊匹配）
  - 输出：命中指令列表（含高亮片段）
- 过滤
  - 输入：类别、平台、版本等筛选条件
  - 输出：过滤后的指令子集
- 导航
  - 输入：目标ID或路径
  - 输出：定位到对应指令详情视图

章节来源
- [main.js:1-200](file://main.js#L1-L200)
- [arch/x86.js:1-200](file://arch/x86.js#L1-L200)

### 内置函数调用方法与参数规范
- 调用方式
  - 通过全局API对象调用，如查询、过滤、导航、事件订阅等
- 参数规范（概念性说明）
  - 字符串：用于名称、关键字、ID等
  - 布尔值：开关项（如是否区分大小写）
  - 对象：复杂条件（如过滤条件、排序选项）
  - 回调函数：异步结果处理
- 返回值
  - 同步：返回查询结果或操作状态
  - 异步：返回Promise或触发事件回调

章节来源
- [main.js:1-200](file://main.js#L1-L200)

### 错误处理机制
- 错误分类
  - 网络错误：数据加载失败
  - 解压错误：压缩数据损坏或格式不符
  - 解析错误：JSON或结构体不符合预期
  - 运行时错误：非法参数或空引用
- 处理方式
  - 抛出标准错误对象，包含错误码、消息、堆栈
  - 触发“错误发生”事件，供上层捕获与展示
- 建议
  - 对关键路径增加重试与降级策略
  - 记录详细日志以便定位问题

章节来源
- [main.js:1-200](file://main.js#L1-L200)

### 状态管理接口
- 状态项（概念性说明）
  - 当前架构、筛选条件、搜索结果、导航历史、主题与语言偏好
- 接口能力
  - 读取当前状态
  - 更新状态并广播变更事件
  - 重置状态至默认值
- 一致性保证
  - 状态变更集中处理，避免竞态条件

章节来源
- [main.js:1-200](file://main.js#L1-L200)

### 数据加载与处理流程（含解压与解析）
```mermaid
flowchart TD
Start(["开始"]) --> Load["加载数据源<br/>URL/本地/内存"]
Load --> CheckCompressed{"是否压缩？"}
CheckCompressed --> |是| Decompress["调用解压库解压"]
CheckCompressed --> |否| Parse["直接解析为结构化数据"]
Decompress --> Validate["校验数据结构"]
Parse --> Validate
Validate --> Valid{"结构有效？"}
Valid --> |否| Error["抛出解析错误并上报"]
Valid --> |是| Register["注册到对应架构模块"]
Register --> Ready["应用就绪"]
Error --> End(["结束"])
Ready --> End
```

图表来源
- [main.js:1-200](file://main.js#L1-L200)
- [pako.min.js:1-200](file://pako.min.js#L1-L200)

## 依赖分析
- 内部依赖
  - main.js依赖各架构模块以提供指令元数据与查询能力
  - 事件系统贯穿各模块，解耦UI与业务逻辑
- 外部依赖
  - pako.min.js：提供zlib解压能力
- 耦合与内聚
  - 架构模块相对独立，通过统一接口被main.js装配
  - 事件总线降低模块间直接耦合度

```mermaid
graph LR
MAIN["main.js"] --> X86["arch/x86.js"]
MAIN --> ARM["arch/arm.js"]
MAIN --> RISCV["arch/riscv.js"]
MAIN --> WASM["arch/wasm.js"]
MAIN --> RVV["arch/rvv_ops.js"]
MAIN --> PKO["pako.min.js"]
```

图表来源
- [main.js:1-200](file://main.js#L1-L200)
- [arch/x86.js:1-200](file://arch/x86.js#L1-L200)
- [arch/arm.js:1-200](file://arch/arm.js#L1-L200)
- [arch/riscv.js:1-200](file://arch/riscv.js#L1-L200)
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)
- [arch/rvv_ops.js:1-200](file://arch/rvv_ops.js#L1-L200)
- [pako.min.js:1-200](file://pako.min.js#L1-L200)

章节来源
- [main.js:1-200](file://main.js#L1-L200)

## 性能考虑
- 大数据量优化
  - 分页与虚拟滚动：仅渲染可视区域
  - 索引构建：对高频查询字段建立倒排索引
- 解压与解析
  - 流式解压：避免一次性加载大缓冲区
  - 增量解析：分块解析并逐步构建索引
- 事件与状态
  - 批量更新：合并多次状态变更，减少重绘
  - 防抖与节流：对搜索与过滤输入进行限频

[本节为通用指导，无需特定文件来源]

## 故障排查指南
- 常见问题
  - 数据加载失败：检查网络权限与CORS策略
  - 解压失败：确认数据是否为有效的zlib压缩
  - 解析失败：核对数据结构是否符合预期
  - 事件未触发：检查订阅是否正确且未被移除
- 诊断步骤
  - 启用调试日志，观察关键路径的错误信息
  - 使用浏览器开发者工具断点跟踪调用栈
  - 验证输入参数类型与取值范围
- 恢复策略
  - 自动重试与降级到默认数据
  - 提示用户重新上传或刷新页面

章节来源
- [main.js:1-200](file://main.js#L1-L200)

## 结论
intrinsics-viewer通过清晰的模块化设计与统一的事件/状态管理，提供了稳定的API与良好的扩展性。集成方可以借助其对外接口实现搜索、过滤、导航与数据加载等功能，并结合错误处理与性能优化策略提升用户体验。

[本节为总结性内容，无需特定文件来源]

## 附录

### 类型定义与返回值说明（概念性）
- 配置对象
  - 字段：默认架构、是否启用压缩、日志级别、超时时间等
  - 类型：键值对对象
- 查询参数
  - 字段：关键词、类别、平台、分页、排序等
  - 类型：字符串、枚举、布尔、数字、对象
- 结果对象
  - 字段：指令列表、总数、页码、耗时等
  - 类型：数组、数字、对象
- 事件对象
  - 字段：事件名、时间戳、上下文、负载
  - 类型：对象
- 错误对象
  - 字段：错误码、消息、堆栈、上下文
  - 类型：对象

[本节为概念性说明，无需特定文件来源]

### 实际代码示例与使用模式（概念性）
- 初始化与配置
  - 引入入口脚本后，调用初始化函数并传入配置对象
- 订阅事件
  - 注册事件处理器，响应搜索、过滤、导航与错误事件
- 加载数据
  - 传入结构化数据或压缩数据，触发加载与解析流程
- 执行查询与过滤
  - 构造查询参数，调用查询API并处理返回结果
- 导航到详情
  - 根据指令ID或路径调用导航API

[本节为概念性说明，无需特定文件来源]