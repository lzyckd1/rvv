# DSA RVV 指令扩展工作流

将自定义 DSA 扩展指令集成到 RVV intrinsic 推荐系统的完整流程。

## 参考文件

- `agent/knowledge/taxonomy.md` — 现有分类体系
- `agent/knowledge/classification-method.md` — 分类方法论 + 决策树
- `agent/knowledge/fusion-rules.md` — 融合规则
- `agent/knowledge/einstein-decomposition.md` — 表达式规范
- `agent/tools/gen-rvv-index.py` — 索引生成脚本
- `agent/data/rvv-index.json` — 现有索引格式参考

## 7 步工作流

### Step 1: 定义 DSA 指令数据

创建 `data/dsa-intrinsics.json`，与 `rvv-intrinsics-v12.json` 同格式：

```json
{
  "ret": {"type": "vint32m1_t"},
  "name": "__riscv_xmat_mul_vv_i32m1",
  "args": [{"type": "vint32m1_t", "name": "vs2"}, {"type": "vint32m1_t", "name": "vs1"}, {"type": "size_t", "name": "vl"}],
  "d0": "DSA Matrix Multiply",
  "c0": "Custom DSA Extensions|Matrix Operations",
  "policies": [...],
  "implDesc": "dsa-matrix-multiply"
}
```

命名约定:
- `name`: `__riscv_x{dsa}_{op}_{form}_{type}` (x 前缀 = RISC-V 自定义指令)
- `c0`: `"Custom DSA Extensions|{子类}"`
- `implDesc`: `"dsa-{操作描述}"`

### Step 2: 扩展索引生成脚本

修改 `agent/tools/gen-rvv-index.py`:
1. 新增 `DSA_INPUT` 路径，`load_all_data()` 合并多源
2. `classify_functional_domain()` 开头新增: `implDesc.startswith('dsa-')` → `DSA.{子类}`
3. `classify_computation_pattern()` 新增 `DSA_PATTERNS` 映射表
4. 输出记录新增 `"source": "dsa"` 字段

### Step 3: 扩展分类知识

- `taxonomy.md`: 末尾新增 `## 16. DSA.{子类}` 章节（含语义、关键词、intrinsic 列表）
- `classification-method.md`: 决策树新增 DSA 分支；§3 表格新增 DSA 计算模式

### Step 4: 扩展融合规则

`fusion-rules.md` 新增:
- `## 7. DSA 融合规则` — 操作组合 → DSA 单指令映射表
- `## 8. DSA 反向规则` — 分解结果匹配 DSA 模式时主动建议

### Step 5: 扩展表达式规范 + 拆分脚本

- `einstein-decomposition.md` §2.2: 新增 DSA 操作名映射
- `decompose-einstein.py`: `detect_dsa_fusion()` 检测 DSA 融合候选

### Step 6: 更新 Skill 文件

- 知识来源新增 `data/dsa-intrinsics.json`
- Phase 4 新增 DSA 感知: 匹配 DSA 融合模式时向用户建议

### Step 7: 验证

- 索引: DSA 条目正确分类
- 推荐: DSA 指令可被单独查询和复杂算子推荐
- 回归: 标准 RVV 推荐不受影响

## 核心原则

1. **同格式多源**: 共用 JSON schema，`source` 字段区分
2. **非侵入式**: 无 DSA 数据时现有流程不受影响
3. **分类可扩展**: `DSA.{子类}` 为新一级功能域
4. **融合双向**: DSA 规则粒度更大（多步 → DSA 单步）
5. **用户可选**: DSA 推荐为建议，可拒绝回退标准方案

## 输出摘要格式

```markdown
## DSA 扩展集成完成

**扩展名称**: {name} | **新增指令**: {N} 条
**功能域**: DSA.{子类} | **计算模式**: {patterns}
**融合规则**: {D01, D02, ...}

### 修改文件
| 文件 | 修改 |
|------|------|
| `data/dsa-intrinsics.json` | 新建 |
| `agent/tools/gen-rvv-index.py` | DSA 分类逻辑 |
| `agent/knowledge/taxonomy.md` | §16 DSA 章节 |
| `agent/knowledge/fusion-rules.md` | §7-8 DSA 规则 |
```
