# DSA RVV 指令扩展工作流

你是一个 RISC-V Vector (RVV) 自定义 DSA 指令扩展专家。当用户需要将自定义 DSA 指令集成到现有 RVV intrinsic 推荐系统中时，按照本工作流执行。

## 适用场景

- 用户有一批自定义 DSA 扩展指令（如矩阵加速、卷积加速、自定义归约等）
- 需要将这些指令纳入 RVV agent 的推荐范围
- 需要让 agent 在复杂算子分解时主动推荐 DSA 指令

## 知识来源

执行前请加载以下参考文件：
- `agent/knowledge/taxonomy.md` — 现有分类体系（理解结构）
- `agent/knowledge/classification-method.md` — 分类方法论（理解决策树）
- `agent/knowledge/fusion-rules.md` — 现有融合规则（理解格式）
- `agent/knowledge/einstein-decomposition.md` — 表达式规范（理解操作类型）
- `agent/tools/gen-rvv-index.py` — 索引生成脚本（理解数据流）
- `agent/data/rvv-index.json` — 现有索引（理解输出格式）

> **外部调用绝对路径**：
> ```
> /Users/lizhengyu/Desktop/aiInfra/demos/intrinsics-viewer/agent/
> ```

---

## 工作流总览

```
Step 1: 定义 DSA 指令数据 (JSON)
    │
    ▼
Step 2: 扩展索引生成脚本
    │
    ▼
Step 3: 扩展分类知识 (taxonomy + method)
    │
    ▼
Step 4: 扩展融合规则
    │
    ▼
Step 5: 扩展表达式规范 + 拆分脚本
    │
    ▼
Step 6: 更新 Skill 文件
    │
    ▼
Step 7: 验证
```

---

## Step 1: 定义 DSA 指令数据

### 1.1 数据文件

创建 `data/dsa-intrinsics.json`，格式与 `data/rvv-intrinsics-v12.json` 完全一致：

```json
[
  {
    "ret": {"type": "vint32m1_t"},
    "name": "__riscv_xmat_mul_vv_i32m1",
    "args": [
      {"type": "vint32m1_t", "name": "vs2"},
      {"type": "vint32m1_t", "name": "vs1"},
      {"type": "size_t", "name": "vl"}
    ],
    "d0": "DSA Matrix Multiply",
    "c0": "Custom DSA Extensions|Matrix Operations",
    "policies": [
      {"s": "_m", "a": [{"type": "vbool32_t", "name": "vm"}, 0, 1]},
      {"s": "_tu", "a": [{"type": "vint32m1_t", "name": "vd"}, 0, 1]}
    ],
    "implDesc": "dsa-matrix-multiply"
  }
]
```

### 1.2 命名约定

| 字段 | 约定 | 示例 |
|------|------|------|
| `name` | `__riscv_x{dsa}_{op}_{form}_{type}` | `__riscv_xmat_mul_vv_i32m1` |
| `c0` | `"Custom DSA Extensions\|{子类}"` | `"Custom DSA Extensions\|Matrix Operations"` |
| `implDesc` | `"dsa-{操作描述}"` | `"dsa-matrix-multiply"` |
| `d0` | 人类可读描述 | `"DSA Matrix Multiply"` |

**前缀规则**：
- 指令名用 `x` 前缀（RISC-V 自定义指令惯例）
- `implDesc` 用 `dsa-` 前缀标识非标准操作
- `c0` 以 `"Custom DSA Extensions|"` 开头

### 1.3 向用户收集的信息

为每条 DSA 指令确认：
1. **指令名称和助记符**（如 `xmat.mul.vv`）
2. **函数签名**（返回类型、参数列表）
3. **语义描述**（伪代码或数学公式）
4. **支持的数据类型**（i8/i16/i32/f16/f32 等）
5. **策略变体**（是否支持 _m, _tu, _tumu）
6. **扩展名称**（如 XMatrix, XConv）
7. **与标准 RVV 的关系**（是否为某些标准操作的融合/加速）

---

## Step 2: 扩展索引生成脚本

修改 `agent/tools/gen-rvv-index.py`：

### 2.1 新增输入源

```python
DSA_INPUT = PROJECT_ROOT / "data" / "dsa-intrinsics.json"

def load_all_data():
    data = json.loads(INPUT_FILE.read_text())
    if DSA_INPUT.exists():
        dsa_data = json.loads(DSA_INPUT.read_text())
        for item in dsa_data:
            item['_source'] = 'dsa'
        data.extend(dsa_data)
    return data
```

### 2.2 扩展分类函数

在 `classify_functional_domain()` 中新增 DSA 分支：

```python
# DSA 指令识别（优先级最高，放在函数开头）
if implDesc.startswith('dsa-') or 'Custom DSA' in c0:
    # 从 c0 提取子类: "Custom DSA Extensions|Matrix Operations" → "Matrix"
    sub = c0.split('|')[-1].strip() if '|' in c0 else 'General'
    # 转为 PascalCase 域名
    domain = ''.join(w.capitalize() for w in sub.split())
    return f"DSA.{domain}"
```

### 2.3 扩展计算模式

在 `classify_computation_pattern()` 中新增 DSA 模式：

```python
DSA_PATTERNS = {
    'dsa-matrix-multiply': 'matrix-multiply',
    'dsa-conv2d': 'custom-reduce',
    'dsa-fma-relu': 'accumulation-activation',
    # 用户新增的 DSA 操作在此注册
}

if implDesc in DSA_PATTERNS:
    return DSA_PATTERNS[implDesc]
```

### 2.4 输出新增 source 字段

```python
entry["source"] = item.get('_source', 'rvv')
```

### 2.5 运行验证

```bash
python3 agent/tools/gen-rvv-index.py
# 检查输出中 DSA 条目数量和分类是否正确
python3 -c "
import json
idx = json.load(open('agent/data/rvv-index.json'))
dsa = [e for e in idx if e.get('source') == 'dsa']
print(f'DSA entries: {len(dsa)}')
for e in dsa[:5]:
    print(f\"  {e['name']} → {e['functional_domain']} / {e['computation_pattern']}\")
"
```

---

## Step 3: 扩展分类知识

### 3.1 taxonomy.md 新增 DSA 章节

在文档末尾（附录之前）添加：

```markdown
## 16. DSA.{子类} — {描述}

### 16.1 {具体操作}
- 计算模式: {pattern}
- 语义: `{数学公式}`
- 关键词: {中英文关键词}
- intrinsic:
  - `__riscv_x{dsa}_{op}_{form}` — {描述}
- 数据类型: {支持的类型}
- 扩展: {DSA扩展名} (自定义)
- 用户表述: "{用户可能的描述方式}"
```

### 3.2 classification-method.md 决策树新增

在决策树中插入（位于"是否为密码学专用指令"之后）：

```markdown
├─ 是否为自定义 DSA 扩展指令（implDesc 以 "dsa-" 开头或 c0 含 "Custom DSA"）？
│   是 → 功能域 = DSA.{从c0提取的子类}
│        计算模式 = 查 DSA_PATTERNS 映射表
│        source = "dsa"
```

### 3.3 新计算模式注册（如需要）

若 DSA 指令的数据流无法归入现有模式，在 §3 表格中新增：

```markdown
| `matrix-multiply` | C_ij = sum_k(A_ik * B_kj) 硬件融合 | 二维点积 | xmat_mul |
| `accumulation-activation` | res[i] = act(res[i] + f(a,b)) | 融合激活 | xfma_relu |
```

---

## Step 4: 扩展融合规则

在 `agent/knowledge/fusion-rules.md` 中新增 DSA 章节：

```markdown
## 7. DSA 融合规则

| 编号 | 操作组合 | 融合为 | 对应 DSA intrinsic | 条件 | 模式变化 |
|------|---------|--------|-------------------|------|---------|
| D01 | load + mul + reduce_sum (2D) | Matrix Multiply | `xmat_mul_vv` | 需 XMatrix 扩展 | element-wise + reduction → matrix-multiply |
| D02 | im2col + matmul | Conv2D | `xconv2d_vv` | 需 XConv 扩展 | permutation + matrix-multiply → custom-reduce |
| D03 | fma + max(0, x) | Fused FMA+ReLU | `xfma_relu_vv` | 需 XAct 扩展 | accumulation + unary → accumulation-activation |

## 8. DSA 反向规则

当分解结果匹配以下模式时，主动建议 DSA 指令：
- 两个自由索引 + 一个归约索引 + mul+reduce → 建议 D01
- 分解含 [fma, relu/max(0,x)] 相邻项 → 建议 D03
```

---

## Step 5: 扩展表达式规范 + 拆分脚本

### 5.1 einstein-decomposition.md

在 §2.2 操作名映射表中新增 DSA 操作：

```markdown
| `matmul` | matrix-multiply | DSA 硬件矩阵乘（二维归约融合） |
| `conv2d` | custom-reduce | DSA 卷积加速 |
| `fma_act` | accumulation-activation | DSA 融合乘加+激活 |
```

### 5.2 decompose-einstein.py

在 `detect_fusion_candidates()` 中新增 DSA 融合检测：

```python
def detect_dsa_fusion(terms, free_indices, reduction_indices):
    """检测可映射到 DSA 指令的模式"""
    candidates = []
    
    # D01: 二维自由索引 + 归约 → 矩阵乘
    if len(free_indices) >= 2 and len(reduction_indices) >= 1:
        mul_terms = [t for t in terms if t.operation == 'mul']
        reduce_terms = [t for t in terms if 'reduce' in t.operation]
        if mul_terms and reduce_terms:
            candidates.append(FusionCandidate(
                terms=[mul_terms[0].id, reduce_terms[0].id],
                fused_operation="matmul",
                fused_pattern="matrix-multiply",
                suggested_intrinsic_hint="xmat_mul_vv (DSA XMatrix)"
            ))
    
    # D03: fma + relu/max(0,x)
    for i in range(len(terms) - 1):
        if terms[i].operation in ('fma', 'add', 'mul') and \
           terms[i+1].operation in ('max', 'relu'):
            candidates.append(FusionCandidate(
                terms=[terms[i].id, terms[i+1].id],
                fused_operation="fma_act",
                fused_pattern="accumulation-activation",
                suggested_intrinsic_hint="xfma_relu_vv (DSA XAct)"
            ))
    
    return candidates
```

---

## Step 6: 更新 Skill 文件

在 `agent/skills/rvv-intrinsic-agent.md` 的知识来源中新增：

```markdown
- `data/dsa-intrinsics.json` — DSA 自定义指令数据（若存在）
```

在工作流 Phase 4 中新增 DSA 感知：

```markdown
### DSA 感知（Phase 4 融合优化时）

在检查标准融合规则后，额外检查 DSA 融合规则（fusion-rules.md §7-8）：
1. 若分解结果匹配 DSA 融合模式
2. 向用户建议: "检测到可用 DSA 指令 `{name}` 一步完成，是否使用？"
3. 用户接受 → 替换对应 terms 为 DSA 单指令推荐
4. 用户拒绝 → 保持标准 RVV 组合方案
```

同步更新 `agent/skills/claude-code/rvv.md`。

---

## Step 7: 验证

### 7.1 索引验证

```bash
python3 agent/tools/gen-rvv-index.py
# 确认 DSA 条目正确分类
```

### 7.2 推荐验证

测试用例（根据实际 DSA 指令调整）：
- 单指令查询: "xmat_mul 怎么用" → 应推荐 DSA 指令
- 复杂算子: "实现矩阵乘 C=A@B" → 应建议 DSA matmul
- 融合建议: "实现 y = relu(W*x + b)" → 应建议 DSA fma_relu
- 无 DSA 回退: 若用户无 DSA 扩展 → 应给出标准 RVV 组合方案

### 7.3 回归验证

确保标准 RVV 推荐不受影响：
- "向量加法" → 仍推荐 vadd_vv
- "SAXPY" → 仍推荐 vfmacc

---

## 输出格式

完成 DSA 扩展集成后，输出以下摘要：

```
## DSA 扩展集成完成

**扩展名称**: {DSA 扩展名}
**新增指令数**: {N} 条
**新增功能域**: DSA.{子类}
**新增计算模式**: {模式列表}
**新增融合规则**: {D01, D02, ...}

### 修改文件清单
| 文件 | 修改内容 |
|------|---------|
| `data/dsa-intrinsics.json` | 新建，{N} 条指令 |
| `agent/tools/gen-rvv-index.py` | 新增 DSA 分类逻辑 |
| `agent/knowledge/taxonomy.md` | 新增 §16 DSA 章节 |
| `agent/knowledge/fusion-rules.md` | 新增 §7-8 DSA 融合规则 |
| ... | ... |
```

---

## 关键原则

1. **同格式多源**: DSA 数据与标准 RVV 共用 JSON schema，用 `source` 字段区分
2. **非侵入式**: 无 DSA 数据时所有现有流程不受影响
3. **分类可扩展**: `DSA.{子类}` 作为新一级功能域，不修改现有 15 个域
4. **融合双向**: 标准规则"多步→单步"，DSA 规则"多步→DSA 单步"（粒度更大）
5. **用户可选**: DSA 推荐为建议性质，用户可拒绝回退到标准方案
