# 爱因斯坦表达式分解规范

本文档定义了将复杂算子需求形式化为爱因斯坦求和表达式、并拆分为 RVV 基本操作项的完整规范。
Agent 在 Phase 2（形式化表达）和 Phase 3（程序化拆分）中严格遵循本规范。

> 配套工具: `agent/tools/decompose-einstein.py`（基于本规范实现）
> 融合规则: `agent/knowledge/fusion-rules.md`（独立维护）

---

## 1. 表达式语法定义

### 1.1 变量 (Tensor Variables)

| 类别 | 命名规则 | 示例 | 说明 |
|------|---------|------|------|
| 向量 | 大写字母 + 单下标 | `X_i`, `Y_i` | 一维，下标为自由索引 |
| 矩阵 | 大写字母 + 双下标 | `A_ij`, `B_kj` | 二维 |
| 标量 | 希腊字母 或 无下标小写 | `alpha`, `beta`, `s` | 广播到向量 |
| 临时变量 | `tmp` + 序号 + 下标 | `tmp1_i` | 拆分过程中产生的中间结果 |

### 1.2 索引 (Indices)

| 类别 | 含义 | 示例 |
|------|------|------|
| 自由索引 (free index) | 出现在等式两侧，表示逐元素并行 | `C_i = A_i + B_i` 中的 `i` |
| 归约索引 (reduction/dummy index) | 仅出现在右侧，被求和消去 | `s = sum_k(A_k * B_k)` 中的 `k` |

**规则**:
- 同一项中，一个索引最多出现两次（一次为自由，一次为归约）
- 自由索引必须在等式左侧出现
- 归约索引必须被 `sum_` 显式标记

### 1.3 操作符

| 操作符 | 语义 | 对应计算模式 |
|--------|------|-------------|
| `+` | 加法 | element-wise / accumulation |
| `-` | 减法 | element-wise |
| `*` | 乘法（逐元素或标量广播） | element-wise / scalar-broadcast |
| `/` | 除法 | element-wise / scalar-broadcast |
| `sum_k(...)` | 对索引 k 归约求和 | reduction |
| `max_k(...)` | 对索引 k 归约取最大 | reduction |
| `min_k(...)` | 对索引 k 归约取最小 | reduction |

### 1.4 赋值

| 赋值符 | 语义 | 说明 |
|--------|------|------|
| `=` | 覆盖写 | `Y_i = expr` → Y 被完全覆盖 |
| `+=` | 累加 | `Y_i += expr` → Y_i = Y_i + expr（隐含 FMA 融合机会） |
| `-=` | 累减 | `Y_i -= expr` → Y_i = Y_i - expr |

### 1.5 完整表达式示例

```
# SAXPY: y = alpha * x + y
Y_i = alpha * X_i + Y_i

# 点积: s = sum(x .* y)
s = sum_i(X_i * Y_i)

# 矩阵乘: C = A @ B
C_ij = sum_k(A_ik * B_kj)

# 归一化: y = x / max(|x|)
Y_i = X_i / max_j(abs(X_j))

# 残差连接 + ReLU
Y_i = max(0, X_i + R_i)

# GEMM with bias: C = alpha*A@B + beta*C
C_ij = alpha * sum_k(A_ik * B_kj) + beta * C_ij
```

---

## 2. 基本项 (Term) 定义

每个基本项代表**一个不可再分的 RVV 计算操作**。

### 2.1 项的结构

```
Term {
    id: int                    # 序号（从 1 开始）
    operation: string          # 操作名: add, sub, mul, div, fma, reduce_sum, load, store, ...
    operands: [Operand]        # 操作数列表
    result: string             # 结果变量名（含下标）
    computation_pattern: string  # 对应的计算模式（见 classification-method.md §3）
    dtype_constraint: string   # 数据类型约束描述
    notes: string              # 补充说明（如 "需要掩码"、"宽化" 等）
}

Operand {
    name: string               # 变量名
    role: "vector" | "scalar" | "mask" | "address"
    indices: string            # 下标（如 "i", "ik", 无则为 ""）
}
```

### 2.2 操作名到计算模式的映射

| operation | computation_pattern | 说明 |
|-----------|-------------------|------|
| `add`, `sub` | element-wise (vv) 或 scalar-broadcast (vx) | 根据操作数是否有下标判断 |
| `mul`, `div` | element-wise 或 scalar-broadcast | 同上 |
| `neg`, `abs` | element-wise-unary | 一元操作 |
| `fma` (mul+add 融合) | accumulation | 乘累加 |
| `reduce_sum`, `reduce_max`, `reduce_min` | reduction | 归约 |
| `load` | memory-load | 从内存加载 |
| `store` | memory-store | 存储到内存 |
| `widen_mul` | widening | 宽化乘法 |
| `convert` | conversion | 类型转换 |
| `compare` | comparison | 比较产生掩码 |
| `select` / `merge` | element-wise (masked) | 掩码选择 |
| `gather` | permutation | 按索引取 |
| `scatter` | memory-store (indexed) | 按索引存 |
| `broadcast` | creation / scalar-broadcast | 标量广播到向量 |

### 2.3 操作数角色判断规则

- 变量有下标且下标含自由索引 → `role = "vector"`
- 变量无下标（希腊字母或纯标量） → `role = "scalar"`
- 变量为比较结果 → `role = "mask"`
- 变量用作内存地址/索引 → `role = "address"`

---

## 3. 拆分规则

### 3.1 拆分优先级（从高到低）

1. **识别归约维度**: 找到 `sum_k` / `max_k` / `min_k`，确定归约索引
2. **识别赋值语义**: `=` vs `+=` vs `-=`，`+=` 暗示累加（FMA 融合候选）
3. **按运算优先级拆分**: 先乘除后加减，括号内优先
4. **识别标量广播**: 无下标变量与有下标变量运算 → scalar-broadcast
5. **识别隐式访存**: 输入/输出变量需要 load/store 包裹

### 3.2 拆分粒度原则

- **一个基本项 = 一种 computation_pattern 的一次实例化**
- 若一个子表达式涉及两种模式（如 mul 后 reduce），必须拆为两项
- 例外: FMA（mul+add）在融合后视为单一 accumulation 模式

### 3.3 拆分算法（伪代码）

```
function decompose(expr):
    1. parse(expr) → AST
    2. identify_indices(AST) → free_indices, reduction_indices
    3. identify_assignment(AST) → assign_type (=, +=, -=)
    4. split_by_precedence(AST) → sub_expressions[]
    5. for each sub_expr:
         - classify_pattern(sub_expr, free_indices)
         - determine_operands(sub_expr)
         - create Term
    6. resolve_data_dependencies(terms) → ordered_terms[]
    7. detect_fusion_candidates(ordered_terms) → fusion_candidates[]
    8. return { terms, fusion_candidates, indices }
```

### 3.4 拆分示例

**输入**: `Y_i = alpha * X_i + Y_i`

**拆分过程**:
1. 自由索引: `[i]`，归约索引: `[]`
2. 赋值: `=`（覆盖）
3. 按优先级: `alpha * X_i` 先算，`+ Y_i` 后算
4. `alpha` 无下标 → scalar; `X_i` 有下标 → vector → scalar-broadcast
5. 加法: `tmp1_i + Y_i` → element-wise

**输出**:
```json
{
  "terms": [
    {"id": 1, "operation": "mul", "operands": ["alpha(scalar)", "X_i(vector)"],
     "result": "tmp1_i", "computation_pattern": "scalar-broadcast"},
    {"id": 2, "operation": "add", "operands": ["tmp1_i(vector)", "Y_i(vector)"],
     "result": "Y_i", "computation_pattern": "element-wise"}
  ],
  "fusion_candidates": [
    {"terms": [1, 2], "fused_operation": "fma", "fused_pattern": "accumulation",
     "suggested_intrinsic_hint": "vfmacc_vf / vmacc_vx"}
  ]
}
```

**输入**: `s = sum_i(X_i * Y_i)`

**拆分过程**:
1. 自由索引: `[]`，归约索引: `[i]`
2. 赋值: `=`
3. 内层 `X_i * Y_i` → element-wise; 外层 `sum_i(...)` → reduction

**输出**:
```json
{
  "terms": [
    {"id": 1, "operation": "mul", "operands": ["X_i(vector)", "Y_i(vector)"],
     "result": "tmp1_i", "computation_pattern": "element-wise"},
    {"id": 2, "operation": "reduce_sum", "operands": ["tmp1_i(vector)"],
     "result": "s(scalar)", "computation_pattern": "reduction"}
  ],
  "fusion_candidates": []
}
```

**输入**: `C_ij = sum_k(A_ik * B_kj)`

**拆分过程**:
1. 自由索引: `[i, j]`，归约索引: `[k]`
2. 内层 `A_ik * B_kj` → 对 k 维度逐元素乘（循环体内）
3. 外层 `sum_k(...)` → 对 k 维度归约

**输出**:
```json
{
  "terms": [
    {"id": 1, "operation": "load", "operands": ["A_ik(address)"],
     "result": "va(vector)", "computation_pattern": "memory-load",
     "notes": "沿 k 维加载 A 的一行片段"},
    {"id": 2, "operation": "load", "operands": ["B_kj(address)"],
     "result": "vb(vector)", "computation_pattern": "memory-load",
     "notes": "沿 k 维加载 B 的一列片段（可能需要 strided load）"},
    {"id": 3, "operation": "fma", "operands": ["va(vector)", "vb(vector)", "C_ij(vector)"],
     "result": "C_ij(vector)", "computation_pattern": "accumulation",
     "notes": "循环累加，k 为循环变量"},
    {"id": 4, "operation": "store", "operands": ["C_ij(vector)"],
     "result": "C_ik(address)", "computation_pattern": "memory-store"}
  ],
  "fusion_candidates": [
    {"terms": [1, 2, 3], "fused_operation": "dot_product_loop",
     "fused_pattern": "dot-product",
     "suggested_intrinsic_hint": "zvqwdota (若为 int8) 或 vmul+vredsum 循环"}
  ]
}
```

---

## 4. 融合规则引用

拆分完成后，脚本自动检测融合候选。融合规则定义在独立文档中：

> 参见 `agent/knowledge/fusion-rules.md`

脚本内嵌的融合检测逻辑：
1. 相邻两项若为 `mul` + `add`（或 `mul` + `sub`），且操作数索引一致 → FMA 候选
2. `widen` + `mul` + `add` → Widening FMA 候选
3. `mul` + `reduce_sum` → Dot Product 候选（若硬件支持）
4. `compare` + `select/merge` → Masked Operation 候选
5. `+=` 赋值本身暗示累加 → 与前一项 mul 合并为 FMA

---

## 5. 约束与不可分解情况

### 5.1 维度一致性约束

- 同一项中参与运算的向量，其自由索引集合必须相同（或为标量广播）
- 归约索引必须在被归约的操作数中出现
- 矩阵运算中，收缩维度（如 `A_ik * B_kj` 中的 `k`）必须匹配

### 5.2 数据依赖约束

- 若 Term_B 的操作数引用了 Term_A 的 result → B 依赖 A，不可并行
- 无依赖关系的项可并行执行（向量化天然并行）
- 归约操作引入循环依赖（需循环展开或 strip-mining）

### 5.3 不可分解为 RVV 的情况

以下需求应返回"无法由 RVV intrinsic 组合实现"：

| 情况 | 原因 | 示例 |
|------|------|------|
| 数据依赖链过长且无并行度 | RVV 是 SIMD，需要并行元素 | 链表遍历、递归 |
| 需要控制流分支 | RVV 无分支指令 | if-else 密集型逻辑 |
| 操作在 RVV 规范中不存在 | 无对应硬件 | 排序（需组合实现）、超越函数精确计算 |
| 跨 lane 任意通信 | 仅支持有限排列 | 任意置换（超出 vrgather 能力） |

### 5.4 可分解但需循环的情况

以下需求可以用 RVV 实现，但需要外层循环（strip-mining）：

- 归约操作: `sum_i(...)` → 循环 + vredsum
- 矩阵运算: `C_ij = sum_k(...)` → 三重循环 + FMA
- 长向量操作: 当 n > VLMAX 时 → strip-mining 循环

---

## 6. Agent 使用指南

### Phase 2 中生成表达式时：
1. 将用户自然语言需求转写为本规范定义的表达式语法
2. 明确标注自由索引和归约索引
3. 向用户展示表达式并请求确认

### Phase 3 中调用脚本时：
```bash
python3 agent/tools/decompose-einstein.py "Y_i = alpha * X_i + Y_i"
```
脚本输出 JSON，agent 解析后进入 Phase 4（融合优化）。

### 处理用户反馈时：
- "表达式不对" → 修改表达式字符串，重新调用脚本
- "拆分过度" → 查看 fusion_candidates，或手动合并指定项
- "某项推荐不准" → 仅重新推荐该项，保持其他项不变
