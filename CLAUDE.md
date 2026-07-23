# Project: RVV Intrinsics Viewer + Intrinsic 推荐 Agent

## RVV Intrinsic 推荐功能

当用户询问 RISC-V Vector (RVV) intrinsic 相关问题时（如"向量加法用什么指令"、"如何 gather load"、"vredsum 怎么用"），执行以下流程：

### 必须加载的文件

按顺序读取以下文件获取知识（路径相对于本项目根目录）：

1. `agent/skills/rvv-intrinsic-agent.md` — 完整工作流程和输出格式定义
2. `agent/knowledge/taxonomy.md` — 分类体系（用于 Stage 1 意图定位）
3. `agent/data/rvv-index.json` — 732 条 intrinsic 索引（用于 Stage 2 精确查询）
4. `agent/data/rvv-semantics.json` — 138 组语义数据（伪代码 + 汇编）

### 输出要求

- 遵循 skill 文件中定义的结构化输出格式
- 当用户要求 "输出参考文档"/"--trace"/"--verbose"/"给出依据" 时，在末尾附加「参考溯源」表，列出每步参考的文件和最小标题

### 外部项目引用

本知识库绝对路径: `/Users/lizhengyu/Desktop/aiInfra/demos/intrinsics-viewer/agent/`

若在其他项目目录下需要 RVV 知识，直接读取上述路径下的文件即可。
