# WASM架构支持

<cite>
**本文引用的文件**   
- [README.md](file://README.md)
- [index.html](file://index.html)
- [main.js](file://main.js)
- [arch/wasm.js](file://arch/wasm.js)
- [arch/x86.js](file://arch/x86.js)
- [arch/arm.js](file://arch/arm.js)
- [arch/riscv.js](file://arch/riscv.js)
- [arch/rvv_ops.js](file://arch/rvv_ops.js)
- [scripts/gen-wasm-data/process.bqn](file://scripts/gen-wasm-data/process.bqn)
- [scripts/makefile](file://scripts/makefile)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构总览](#架构总览)
5. [详细组件分析](#详细组件分析)
6. [依赖关系分析](#依赖关系分析)
7. [性能考量](#性能考量)
8. [故障排查指南](#故障排查指南)
9. [结论](#结论)
10. [附录](#附录)

## 简介
本仓库围绕“WebAssembly（WASM）架构支持”展开，提供对WASM内在函数定义、SIMD扩展与跨平台兼容性的可视化与生成能力。项目通过统一的架构描述与数据生成脚本，将WASM指令/内在函数语义映射到具体后端（如x86、ARM、RISC-V/RVV），并借助前端页面进行展示与交互。文档重点覆盖：
- WASM内在函数的定义结构与类型系统
- SIMD扩展支持与向量化优化策略
- 浏览器兼容性考虑
- 内存模型与性能特性
- 调试与性能分析工具推荐

## 项目结构
仓库采用“架构描述 + 数据生成 + 前端展示”的分层组织方式：
- arch：各目标架构的内在函数与操作描述（含wasm.js作为WASM侧的核心描述）
- scripts：用于生成WASM相关数据的脚本（BQN等）
- 前端：index.html、main.js、样式与压缩库

```mermaid
graph TB
subgraph "前端"
HTML["index.html"]
JS["main.js"]
CSS["style.css"]
PAKO["pako.min.js"]
end
subgraph "架构描述"
WASM["arch/wasm.js"]
X86["arch/x86.js"]
ARM["arch/arm.js"]
RISCV["arch/riscv.js"]
RVVOPS["arch/rvv_ops.js"]
end
subgraph "脚本"
GENWASM["scripts/gen-wasm-data/process.bqn"]
MK["scripts/makefile"]
end
HTML --> JS
JS --> WASM
JS --> X86
JS --> ARM
JS --> RISCV
JS --> RVVOPS
MK --> GENWASM
GENWASM --> WASM
```

图表来源
- [index.html:1-200](file://index.html#L1-L200)
- [main.js:1-200](file://main.js#L1-L200)
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)
- [arch/x86.js:1-200](file://arch/x86.js#L1-L200)
- [arch/arm.js:1-200](file://arch/arm.js#L1-L200)
- [arch/riscv.js:1-200](file://arch/riscv.js#L1-L200)
- [arch/rvv_ops.js:1-200](file://arch/rvv_ops.js#L1-L200)
- [scripts/gen-wasm-data/process.bqn:1-200](file://scripts/gen-wasm-data/process.bqn#L1-L200)
- [scripts/makefile:1-200](file://scripts/makefile#L1-L200)

章节来源
- [README.md:1-200](file://README.md#L1-L200)
- [index.html:1-200](file://index.html#L1-L200)
- [main.js:1-200](file://main.js#L1-L200)
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)
- [scripts/gen-wasm-data/process.bqn:1-200](file://scripts/gen-wasm-data/process.bqn#L1-L200)
- [scripts/makefile:1-200](file://scripts/makefile#L1-L200)

## 核心组件
- WASM内在函数描述（arch/wasm.js）
  - 负责定义WASM内在函数的元信息、类型签名、SIMD向量宽度、操作类别与可选属性（如是否可并行、是否需要特定扩展）。
  - 为前端渲染与后端代码生成提供统一的数据源。
- 目标架构映射（arch/x86.js, arch/arm.js, arch/riscv.js, arch/rvv_ops.js）
  - 将WASM内在函数映射到具体ISA的指令或操作序列，包含寄存器/向量布局、对齐要求、SIMD通道数等。
- 数据生成脚本（scripts/gen-wasm-data/process.bqn）
  - 从权威源或中间表示生成WASM内在函数表，确保前后端一致性。
- 前端入口（index.html, main.js）
  - 加载并解析内在函数描述，渲染表格/详情视图，提供搜索、过滤、示例切换等功能。

章节来源
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)
- [arch/x86.js:1-200](file://arch/x86.js#L1-L200)
- [arch/arm.js:1-200](file://arch/arm.js#L1-L200)
- [arch/riscv.js:1-200](file://arch/riscv.js#L1-L200)
- [arch/rvv_ops.js:1-200](file://arch/rvv_ops.js#L1-L200)
- [scripts/gen-wasm-data/process.bqn:1-200](file://scripts/gen-wasm-data/process.bqn#L1-L200)
- [index.html:1-200](file://index.html#L1-L200)
- [main.js:1-200](file://main.js#L1-L200)

## 架构总览
整体流程：数据生成脚本产出WASM内在函数描述；前端加载描述并进行展示；用户选择某内在函数后，前端根据当前目标架构显示对应的SIMD/向量化实现细节与兼容性提示。

```mermaid
sequenceDiagram
participant Dev as "开发者"
participant Gen as "数据生成脚本<br/>process.bqn"
participant FS as "文件系统"
participant FE as "前端页面<br/>index.html/main.js"
participant Arch as "架构描述<br/>wasm.js/x86.js/arm.js/riscv.js/rvv_ops.js"
Dev->>Gen : 运行生成任务
Gen->>FS : 输出WASM内在函数描述
FE->>FS : 加载描述数据
FE->>Arch : 读取目标架构映射
FE-->>Dev : 渲染内在函数详情与SIMD用法
```

图表来源
- [scripts/gen-wasm-data/process.bqn:1-200](file://scripts/gen-wasm-data/process.bqn#L1-L200)
- [index.html:1-200](file://index.html#L1-L200)
- [main.js:1-200](file://main.js#L1-L200)
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)
- [arch/x86.js:1-200](file://arch/x86.js#L1-L200)
- [arch/arm.js:1-200](file://arch/arm.js#L1-L200)
- [arch/riscv.js:1-200](file://arch/riscv.js#L1-L200)
- [arch/rvv_ops.js:1-200](file://arch/rvv_ops.js#L1-L200)

## 详细组件分析

### WASM内在函数定义结构
- 设计要点
  - 每个内在函数条目包含：名称、类别（标量/SIMD）、输入/输出类型签名、向量宽度与通道数、对齐与内存访问模式、所需扩展标志、目标平台限制等。
  - 类型系统以“标量类型 + 向量包装”为核心，便于在x86/ARM/RISC-V上统一表达。
  - 面向SIMD的操作通常附带“元素粒度”、“掩码支持”、“饱和/舍入模式”等元数据。
- 数据结构关系（概念类图）
```mermaid
classDiagram
class Intrinsic {
+string name
+string category
+Type[] inputs
+Type output
+int vectorWidth
+int lanes
+bool maskSupported
+string[] requiredExtensions
+Platform[] platforms
}
class Type {
+string kind
+int bits
+bool isVector
+int laneCount
}
class Platform {
+string arch
+string featureFlag
+int alignment
}
Intrinsic --> Type : "使用"
Intrinsic --> Platform : "限定"
```

图表来源
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)

章节来源
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)

### SIMD扩展支持与向量化策略
- 向量化策略
  - 按目标架构的向量宽度与通道数选择最优实现路径（例如x86 AVX2/AVX-512、ARM NEON/SVE、RISC-V V）。
  - 针对标量热点路径与SIMD路径进行分支调度，结合运行时特性探测决定最佳实现。
- 掩码与对齐
  - 掩码操作用于条件更新与选择性融合；对齐要求影响内存访问效率与异常行为。
- 典型调用流程（以某个SIMD内在函数为例）
```mermaid
sequenceDiagram
participant FE as "前端"
participant W as "wasm.js"
participant A as "目标架构映射<br/>x86/arm/riscv/rvv"
participant UI as "UI渲染"
FE->>W : 查询内在函数元信息
W-->>FE : 返回类型/向量宽度/掩码/扩展标志
FE->>A : 获取目标架构实现细节
A-->>FE : 返回寄存器/对齐/通道数
FE->>UI : 渲染SIMD用法与兼容性提示
```

图表来源
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)
- [arch/x86.js:1-200](file://arch/x86.js#L1-L200)
- [arch/arm.js:1-200](file://arch/arm.js#L1-L200)
- [arch/riscv.js:1-200](file://arch/riscv.js#L1-L200)
- [arch/rvv_ops.js:1-200](file://arch/rvv_ops.js#L1-L200)

章节来源
- [arch/x86.js:1-200](file://arch/x86.js#L1-L200)
- [arch/arm.js:1-200](file://arch/arm.js#L1-L200)
- [arch/riscv.js:1-200](file://arch/riscv.js#L1-L200)
- [arch/rvv_ops.js:1-200](file://arch/rvv_ops.js#L1-L200)

### 类型系统与内存模型
- 类型系统
  - 标量类型：整型、浮点、指针等，带位宽信息。
  - 向量类型：由标量类型与通道数组合而成，用于表达SIMD向量。
- 内存模型
  - 对齐约束：不同架构/指令集的对齐要求不同，需在前端提示并在生成阶段校验。
  - 边界检查：SIMD批量访问时需注意越界与未对齐导致的性能退化或异常。
- 流程图（类型与内存校验）
```mermaid
flowchart TD
Start(["开始"]) --> LoadMeta["加载内在函数元信息"]
LoadMeta --> CheckTypes["校验输入/输出类型匹配"]
CheckTypes --> TypesOK{"类型有效?"}
TypesOK --> |否| Error["报错并提示修正"]
TypesOK --> |是| CheckAlign["检查对齐与内存布局"]
CheckAlign --> AlignOK{"满足对齐?"}
AlignOK --> |否| Warn["警告潜在性能问题"]
AlignOK --> |是| Done["完成"]
Warn --> Done
Error --> End(["结束"])
Done --> End
```

图表来源
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)

章节来源
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)

### 浏览器兼容性考虑
- 特性探测
  - 前端应在加载时探测目标SIMD扩展可用性（如WebAssembly SIMD API、浏览器版本矩阵），并根据结果动态调整展示与可用选项。
- 降级策略
  - 当目标SIMD不可用时，回退到标量实现或提示用户升级环境。
- 兼容性矩阵展示
  - 基于内在函数元信息中的requiredExtensions字段，渲染各浏览器的支持状态。

章节来源
- [index.html:1-200](file://index.html#L1-L200)
- [main.js:1-200](file://main.js#L1-L200)
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)

### 代码示例与使用方法（路径指引）
- 内在函数定义格式参考
  - 查看内在函数条目结构及字段说明：[arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)
- SIMD操作使用示例
  - 查看目标架构映射中SIMD通道的配置与掩码使用：[arch/x86.js:1-200](file://arch/x86.js#L1-L200)、[arch/arm.js:1-200](file://arch/arm.js#L1-L200)、[arch/riscv.js:1-200](file://arch/riscv.js#L1-L200)、[arch/rvv_ops.js:1-200](file://arch/rvv_ops.js#L1-L200)
- 数据生成与集成
  - 查看生成脚本如何产出内在函数描述：[scripts/gen-wasm-data/process.bqn:1-200](file://scripts/gen-wasm-data/process.bqn#L1-L200)

章节来源
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)
- [arch/x86.js:1-200](file://arch/x86.js#L1-L200)
- [arch/arm.js:1-200](file://arch/arm.js#L1-L200)
- [arch/riscv.js:1-200](file://arch/riscv.js#L1-L200)
- [arch/rvv_ops.js:1-200](file://arch/rvv_ops.js#L1-L200)
- [scripts/gen-wasm-data/process.bqn:1-200](file://scripts/gen-wasm-data/process.bqn#L1-L200)

## 依赖关系分析
- 模块耦合
  - 前端main.js依赖所有架构描述模块，形成一对多的依赖关系。
  - 数据生成脚本独立于前端，仅产出描述文件，降低耦合度。
- 外部依赖
  - 前端可能依赖浏览器API进行特性探测与渲染；压缩库pako.min.js用于资源压缩。

```mermaid
graph LR
MainJS["main.js"] --> WASM["arch/wasm.js"]
MainJS --> X86["arch/x86.js"]
MainJS --> ARM["arch/arm.js"]
MainJS --> RISCV["arch/riscv.js"]
MainJS --> RVVOPS["arch/rvv_ops.js"]
IndexHTML["index.html"] --> MainJS
Makefile["scripts/makefile"] --> ProcessBQN["scripts/gen-wasm-data/process.bqn"]
```

图表来源
- [main.js:1-200](file://main.js#L1-L200)
- [index.html:1-200](file://index.html#L1-L200)
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)
- [arch/x86.js:1-200](file://arch/x86.js#L1-L200)
- [arch/arm.js:1-200](file://arch/arm.js#L1-L200)
- [arch/riscv.js:1-200](file://arch/riscv.js#L1-L200)
- [arch/rvv_ops.js:1-200](file://arch/rvv_ops.js#L1-L200)
- [scripts/makefile:1-200](file://scripts/makefile#L1-L200)
- [scripts/gen-wasm-data/process.bqn:1-200](file://scripts/gen-wasm-data/process.bqn#L1-L200)

章节来源
- [main.js:1-200](file://main.js#L1-L200)
- [index.html:1-200](file://index.html#L1-L200)
- [scripts/makefile:1-200](file://scripts/makefile#L1-L200)

## 性能考量
- 向量化收益
  - 合理选择向量宽度与通道数，避免不必要的标量回退。
  - 利用掩码减少分支，提升流水线吞吐。
- 内存访问
  - 尽量保证对齐与顺序访问，减少缓存未命中。
- 运行时探测
  - 在启动阶段探测SIMD能力，选择最优实现路径，避免无效尝试。
- 构建与打包
  - 使用脚本生成稳定数据，减少前端解析开销；按需加载架构描述以降低首屏体积。

## 故障排查指南
- 常见问题
  - 内在函数类型不匹配：检查输入/输出类型签名与向量宽度。
  - 对齐错误导致性能下降：确认内存布局与对齐参数。
  - 浏览器不支持SIMD：根据requiredExtensions字段判断并提示降级。
- 定位步骤
  - 打开控制台查看加载的内在函数元信息是否正确。
  - 核对目标架构映射中的通道数与掩码支持。
  - 验证生成脚本的输出是否与预期一致。

章节来源
- [arch/wasm.js:1-200](file://arch/wasm.js#L1-L200)
- [arch/x86.js:1-200](file://arch/x86.js#L1-L200)
- [arch/arm.js:1-200](file://arch/arm.js#L1-L200)
- [arch/riscv.js:1-200](file://arch/riscv.js#L1-L200)
- [arch/rvv_ops.js:1-200](file://arch/rvv_ops.js#L1-L200)
- [scripts/gen-wasm-data/process.bqn:1-200](file://scripts/gen-wasm-data/process.bqn#L1-L200)

## 结论
本项目通过统一的内在函数描述与多架构映射，实现了WASM内在函数与SIMD扩展的可视化与跨平台适配。类型系统与内存模型的规范化有助于提升正确性与性能；浏览器兼容性探测与降级策略保障了在不同环境下的可用性。建议持续完善特性矩阵与性能基准，并结合调试与性能分析工具进行闭环优化。

## 附录
- 调试与性能分析工具推荐
  - 浏览器开发者工具：性能面板、内存快照、控制台日志
  - WebAssembly调试器：wasm-debugger、Chrome DevTools的WASM支持
  - 性能基准：自定义基准套件、对比不同SIMD实现的吞吐与时延
  - 静态检查：lint规则校验内在函数元信息的完整性与一致性