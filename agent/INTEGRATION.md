# RVV Intrinsic Agent — 外部集成指南

本文档说明如何从**其他项目**调用本 RVV intrinsic 推荐知识库。

## 知识库位置

```
/Users/lizhengyu/Desktop/aiInfra/demos/intrinsics-viewer/agent/
├── skills/rvv-intrinsic-agent.md   # Agent 指令（工作流程 + 输出格式）
├── knowledge/taxonomy.md           # 分类知识（732 条 intrinsic 的功能域分类）
├── knowledge/classification-method.md  # 分类方法论
├── data/rvv-index.json             # 结构化索引（机器可读）
└── data/rvv-semantics.json         # 语义参考（伪代码 + 汇编）
```

## 集成方式

### 方式 1: 外部项目的 CLAUDE.md 中引用

在你其他项目的 `CLAUDE.md` 中添加：

```markdown
## RVV 知识支持

当需要 RISC-V Vector intrinsic 推荐时，读取以下文件：
- `/Users/lizhengyu/Desktop/aiInfra/demos/intrinsics-viewer/agent/skills/rvv-intrinsic-agent.md`
- `/Users/lizhengyu/Desktop/aiInfra/demos/intrinsics-viewer/agent/knowledge/taxonomy.md`
- `/Users/lizhengyu/Desktop/aiInfra/demos/intrinsics-viewer/agent/data/rvv-index.json`
- `/Users/lizhengyu/Desktop/aiInfra/demos/intrinsics-viewer/agent/data/rvv-semantics.json`

按照 skill 文件中的工作流程进行推荐。
```

### 方式 2: Qoder 中作为 subagent 调用

在外部项目的 Qoder 对话中，提示 agent：

```
请读取 /Users/lizhengyu/Desktop/aiInfra/demos/intrinsics-viewer/agent/skills/rvv-intrinsic-agent.md
中的指令，然后按照其工作流程回答我的 RVV 问题：[你的问题]
```

### 方式 3: Qoder 全局规则

在 `~/.qoder/rules/` 下创建全局规则文件（如 `rvv-knowledge.md`）：

```markdown
# RVV 知识库引用

当用户询问 RISC-V Vector / RVV intrinsic 相关问题时：
1. 读取 `/Users/lizhengyu/Desktop/aiInfra/demos/intrinsics-viewer/agent/skills/rvv-intrinsic-agent.md`
2. 按其中的工作流程执行推荐
3. 知识文件位于 `/Users/lizhengyu/Desktop/aiInfra/demos/intrinsics-viewer/agent/` 下
```

### 方式 4: 直接作为上下文粘贴

将 `taxonomy.md` 的内容直接粘贴到对话上下文中（约 700 行），然后提问。
适合不支持文件读取的场景。

## 文件加载优先级

并非每次都需要加载全部文件。按需加载：

| 场景 | 需要加载的文件 |
|------|--------------|
| 简单查询（"vadd 怎么用"） | skill + taxonomy 对应章节 |
| 精确推荐（"i32 向量加法，需要掩码"） | skill + taxonomy + rvv-index.json |
| 需要语义解释（"vredsum 的伪代码是什么"） | + rvv-semantics.json |
| 需要分类依据（"为什么这样分类"） | + classification-method.md |
| 溯源模式（--trace） | 全部文件 |

## 更新知识库

当 RVV 数据更新后（`make download-riscv` 拉取新版本），重新运行：

```bash
cd /Users/lizhengyu/Desktop/aiInfra/demos/intrinsics-viewer
python3 agent/tools/gen-rvv-index.py
python3 agent/tools/gen-rvv-semantics.py
```

`taxonomy.md` 和 `classification-method.md` 为手工维护文档，仅在新增扩展指令时需更新。
