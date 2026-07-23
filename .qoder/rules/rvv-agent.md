# RVV Intrinsic 推荐 Agent 激活规则

当用户的问题涉及以下关键词时，本规则自动激活：
- RVV、RISC-V Vector、向量指令、intrinsic
- vadd、vmul、vle、vse、vredsum、vrgather 等 RVV 指令名
- "向量加法"、"向量加载"、"归约"、"gather"、"scatter" 等操作描述

## 激活后的行为

1. **加载 skill 指令**: 读取 `agent/skills/rvv-intrinsic-agent.md` 获取完整工作流程
2. **加载知识文件**: 按需读取以下文件（不必一次性全部加载）：
   - `agent/knowledge/taxonomy.md` — Stage 1 意图分类时参考
   - `agent/data/rvv-index.json` — Stage 2 精确推荐时查询
   - `agent/data/rvv-semantics.json` — Stage 2 获取语义/汇编时查询
   - `agent/knowledge/classification-method.md` — 需要解释分类依据时参考
3. **遵循 skill 中定义的输出格式和溯源规则**

## 溯源触发

当用户输入包含以下提示时，输出末尾必须附加「参考溯源」表：
- "输出参考文档" / "给出依据" / "参考了什么"
- `--trace` / `--verbose`
- "哪一部分" / "具体章节"

## 外部调用说明

本 agent 知识库的绝对路径为：
```
/Users/lizhengyu/Desktop/aiInfra/demos/intrinsics-viewer/agent/
```

外部项目可通过此路径直接引用知识文件，无需复制。
