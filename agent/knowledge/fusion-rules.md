# RVV 指令融合规则 (Fusion Rules)

本文档定义了将多个基本操作项合并为单条 RVV 指令的规则。
Agent 在 Phase 4（融合优化）中查阅本文档，主动发现融合机会或响应用户的"拆分过度"反馈。

> 配套规范: `agent/knowledge/einstein-decomposition.md`
> 分类参考: `agent/knowledge/taxonomy.md`

---

## 1. 融合规则总表

| 编号 | 操作组合 | 融合为 | 对应 intrinsic | 适用条件 | 计算模式变化 |
|------|---------|--------|---------------|---------|-------------|
| F01 | mul + add (同索引) | FMA | `vfmacc_vf/vv`, `vmacc_vv/vx` | 操作数索引一致；浮点用 vf，整数用 v | element-wise + element-wise → accumulation |
| F02 | mul + sub (同索引) | Negated FMA | `vfnmsac_vf/vv`, `vnmsac_vv/vx` | 同 F01 | element-wise + element-wise → accumulation |
| F03 | scalar_mul + vector_add | Scalar FMA | `vfmacc_vf`, `vmacc_vx` | 乘数之一为标量 | scalar-broadcast + element-wise → accumulation |
| F04 | widen(mul) + add | Widening FMA | `vfwmacc_vf/vv`, `vwmacc_vv/vx` | 结果宽度 = 输入宽度 × 2 | widening + accumulation → widening-accumulation |
| F05 | widen(mul) + widen(add) | Widening FMA | `vfwmacc_vf/vv`, `vwmacc_vv/vx` | 两个输入均为窄类型 | widening × 2 → widening-accumulation |
| F06 | mul + reduce_sum | Dot Product (循环) | `vmul` + `vredsum` 循环 | 归约维度为循环变量 | element-wise + reduction → reduction loop |
| F07 | int8_mul + int8_add + widen | Quad-Widen Dot | `zvqwdota_vv` | 输入为 8-bit，结果为 32-bit；需 Zvqwdota8i | widening + accumulation → dot-product |
| F08 | bf16_mul + f32_add | BF16 Widening FMA | `vfwmaccbf16_vf/vv` | 输入 BF16，累加到 F32；需 Zvfbfwma | widening + accumulation → widening-accumulation |
| F09 | compare + select/merge | Masked Operation | 任意 `_m` 后缀 intrinsic | mask 直接来自比较结果 | comparison + element-wise → masked element-wise |
| F10 | load + compute | Fused Load-Compute | `vle` + compute (无硬件融合，但可流水线) | 加载后立即使用 | memory-load + X → 流水线优化 |
| F11 | shift_left(k) + add | Multiply-Add (2^k) | `vmadd_vv/vx` (当 shift 量为常数) | 移位量 k 为编译期常数 | scalar-broadcast + element-wise → accumulation |
| F12 | abs + sub | Absolute Difference | `vabsdiff` (Zvabd) | 两操作数相减后取绝对值；需 Zvabd | element-wise + element-wise-unary → element-wise |
| F13 | mul + add (整数, vd = vd*vs1 + vs2) | Integer MAD | `vmadd_vv/vx` | 注意: vmadd 语义为 vd = vd * vs1 + vs2 | element-wise × 2 → accumulation |
| F14 | negate + mul + add | Negated FMA | `vfnmsub_vf/vv`, `vnmsub_vv/vx` | vd = -(vd * vs1) + vs2 | unary + element-wise × 2 → accumulation |

---

## 2. 融合条件详解

### 2.1 索引一致性 (F01-F05)

融合为 FMA 的前提：
```
# 可融合: 索引完全一致
tmp_i = alpha * X_i     # mul: scalar-broadcast
Y_i   = tmp_i + Y_i     # add: element-wise
→ Y_i = fma(alpha, X_i, Y_i)   # accumulation

# 不可融合: 索引不一致
tmp_i = A_i * B_i       # mul: element-wise (vv)
Y_j   = tmp_i + C_j     # 错误: i ≠ j，维度不匹配
```

### 2.2 数据类型约束 (F04, F05, F07, F08)

| 融合规则 | 输入类型 | 输出类型 | 扩展要求 |
|---------|---------|---------|---------|
| F04/F05 | f16/bf16/i8/i16/i32 | f32/f64/i16/i32/i64 | v (基础) |
| F07 | i8/u8 | i32 | Zvqwdota8i |
| F08 | bf16 | f32 | Zvfbfwma |

### 2.3 掩码融合 (F09)

```
# 拆分形式:
mask_i = (A_i > threshold)    # comparison → mask
Y_i    = mask_i ? B_i : C_i   # merge/select

# 融合形式:
Y_i = vmerge(B_i, C_i, mask)  # 单条 masked 操作
# 或直接用 _m 后缀:
Y_i = vadd_vv_m(mask, B_i, C_i, vl)
```

---

## 3. 反向融合查找（用户反馈修正）

当用户指出"拆分过度"时，Agent 按以下流程查找融合机会：

### 3.1 查找流程

```
用户反馈: "X 和 Y 可以用一条指令完成"
    │
    ▼
1. 识别用户提到的操作组合 (如 "mul + add")
    │
    ▼
2. 在融合规则总表中匹配:
   - 按操作组合列查找
   - 检查适用条件是否满足
    │
    ▼
3. 若匹配成功:
   - 合并对应 terms
   - 更新 computation_pattern
   - 重新推荐 intrinsic
    │
    ▼
4. 若匹配失败:
   - 告知用户当前规则库无此融合
   - 询问用户具体指令名称
   - 记录为潜在新规则（待人工确认）
```

### 3.2 常见用户反馈模式

| 用户表述 | 对应融合规则 | 处理 |
|---------|-------------|------|
| "mul 和 add 可以用 vfmacc" | F01/F03 | 合并为 FMA |
| "vwmacc 能直接宽化乘累加" | F04/F05 | 合并为 Widening FMA |
| "不需要分开比较再选择" | F09 | 使用 _m 后缀 |
| "vabsdiff 一步完成" | F12 | 合并为 AbsDiff |
| "用 zvqwdota 做点积" | F07 | 合并为 Dot Product |
| "vmadd 就是乘加" | F13 | 合并为 Integer MAD |

---

## 4. 融合优先级

当多个融合规则同时适用时，按以下优先级选择：

1. **硬件融合指令** (F07, F08) — 单条指令完成多步，性能最优
2. **FMA 类** (F01-F05, F13, F14) — 减少指令数，避免中间寄存器
3. **掩码融合** (F09) — 消除显式掩码计算
4. **代数等价** (F11, F12) — 用更高效的等价操作替代

---

## 5. 不可融合的情况

| 情况 | 原因 |
|------|------|
| 操作数索引不一致 | 无法映射到单条指令的操作数 |
| 中间结果被多处引用 | 融合后无法共享中间值 |
| 数据类型不满足约束 | 如无 widening 硬件支持 |
| 需要不同 vl 配置 | 单条指令只有一个 vl |
| 操作间有控制流依赖 | RVV 无分支融合 |

---

## 6. 扩展新融合规则

当发现新的融合机会时，按以下模板添加：

```markdown
| F{编号} | {操作组合} | {融合为} | `{intrinsic}` | {适用条件} | {模式变化} |
```

并在 §2 中补充条件详解（如需要）。

新规则来源：
- 用户反馈中指出的融合机会
- 新增 RVV 扩展指令引入的融合操作
- 性能分析发现的可优化模式
