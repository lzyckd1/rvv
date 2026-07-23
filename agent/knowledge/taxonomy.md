# RVV Intrinsic 分类知识 (Taxonomy)

本文档是 RVV intrinsic 推荐 agent 的核心分类参考。按功能域组织，每个节点包含语义、关键词、intrinsic 列表和用户表述示例。

> 数据来源: `agent/data/rvv-index.json` (732 条基础 intrinsic, 由 gen-rvv-index.py 生成)

---

## 1. Arithmetic.Integer — 整数算术运算

### 1.1 Add / Sub (加减法)
- 计算模式: element-wise / scalar-broadcast
- 语义: `res[i] = op1[i] + op2[i]` 或 `res[i] = op1[i] - op2[i]`
- 关键词: add, sub, plus, minus, 加法, 减法, 逐元素加减
- intrinsic:
  - `__riscv_vadd_vv` / `__riscv_vadd_vx` — 向量+向量 / 向量+标量
  - `__riscv_vsub_vv` / `__riscv_vsub_vx` — 减法
  - `__riscv_vrsub_vx` — 标量-向量 (reverse sub)
  - `__riscv_vadc_vvm` / `__riscv_vadc_vxm` — 带进位加
  - `__riscv_vsbc_vvm` / `__riscv_vsbc_vxm` — 带借位减
- 数据类型: i8/i16/i32/i64, u8/u16/u32/u64
- 扩展: v
- 用户表述: "向量加法", "element-wise add", "逐元素相加", "vector plus scalar"

### 1.2 Mul (乘法)
- 计算模式: element-wise / scalar-broadcast
- 语义: `res[i] = op1[i] * op2[i]`
- 关键词: mul, multiply, 乘法, 逐元素乘
- intrinsic:
  - `__riscv_vmul_vv` / `__riscv_vmul_vx` — 低半乘积
  - `__riscv_vmulh_vv` / `__riscv_vmulh_vx` — 有符号高半
  - `__riscv_vmulhu_vv` / `__riscv_vmulhu_vx` — 无符号高半
  - `__riscv_vmulhsu_vv` / `__riscv_vmulhsu_vx` — 有符号*无符号高半
- 数据类型: i8/i16/i32/i64, u8/u16/u32/u64
- 扩展: v
- 用户表述: "向量乘法", "multiply two vectors", "逐元素相乘"

### 1.3 MulAdd (乘加)
- 计算模式: accumulation
- 语义: `res[i] = (vs1 * vs2[i]) + vd[i]` 等变体
- 关键词: multiply-add, mac, madd, 乘加, 乘累加
- intrinsic:
  - `__riscv_vmacc_vv` / `__riscv_vmacc_vx` — vd += vs1 * vs2
  - `__riscv_vnmsac_vv` / `__riscv_vnmsac_vx` — vd -= vs1 * vs2
  - `__riscv_vmadd_vv` / `__riscv_vmadd_vx` — vd = vd * vs1 + vs2
  - `__riscv_vnmsub_vv` / `__riscv_vnmsub_vx` — vd = -(vd * vs1) + vs2
- 扩展: v
- 用户表述: "整数乘加", "multiply accumulate", "MAC operation"

### 1.4 Div / Rem (除法/取余)
- 计算模式: element-wise / scalar-broadcast
- 语义: `res[i] = op1[i] / op2[i]` 或 `res[i] = op1[i] % op2[i]`
- 关键词: div, divide, rem, remainder, 除法, 取余, 取模
- intrinsic:
  - `__riscv_vdiv_vv` / `__riscv_vdiv_vx` — 有符号除
  - `__riscv_vdivu_vv` / `__riscv_vdivu_vx` — 无符号除
  - `__riscv_vrem_vv` / `__riscv_vrem_vx` — 有符号余
  - `__riscv_vremu_vv` / `__riscv_vremu_vx` — 无符号余
- 扩展: v
- 用户表述: "向量除法", "integer divide", "取余数"

### 1.5 MinMax (最值)
- 计算模式: element-wise / scalar-broadcast
- 语义: `res[i] = min(op1[i], op2[i])` 或 `max(...)`
- 关键词: min, max, minimum, maximum, 最小值, 最大值
- intrinsic:
  - `__riscv_vmin_vv` / `__riscv_vmin_vx` — 有符号最小
  - `__riscv_vminu_vv` / `__riscv_vminu_vx` — 无符号最小
  - `__riscv_vmax_vv` / `__riscv_vmax_vx` — 有符号最大
  - `__riscv_vmaxu_vv` / `__riscv_vmaxu_vx` — 无符号最大
- 扩展: v
- 用户表述: "取最小值", "element-wise max", "逐元素最值"

### 1.6 Neg / Abs (取反/绝对值)
- 计算模式: element-wise-unary
- 语义: `res[i] = -op1[i]` 或 `res[i] = |op1[i]|`
- 关键词: neg, negate, abs, absolute, 取反, 绝对值
- intrinsic:
  - `__riscv_vneg_v` — 取反
  - `__riscv_vabs_v` — 绝对值 (需 Zvabd)
- 扩展: v / Zvabd
- 用户表述: "向量取反", "absolute value", "求绝对值"

### 1.7 AbsDiff (绝对差)
- 计算模式: element-wise
- 语义: `res[i] = |op1[i] - op2[i]|`
- 关键词: absolute difference, abd, 绝对差
- intrinsic:
  - `__riscv_vabd_vv` — 有符号绝对差
  - `__riscv_vabdu_vv` — 无符号绝对差
  - `__riscv_vwabda_vv` / `__riscv_vwabdau_vv` — 宽化绝对差累加
- 扩展: Zvabd
- 用户表述: "绝对差", "absolute difference", "SAD"

### 1.8 CarryBorrow (进位/借位)
- 计算模式: element-wise / scalar-broadcast
- 语义: 产生进位/借位掩码
- 关键词: carry, borrow, 进位, 借位
- intrinsic:
  - `__riscv_vmadc_vv` / `__riscv_vmadc_vx` / `__riscv_vmadc_vvm` / `__riscv_vmadc_vxm`
  - `__riscv_vmsbc_vv` / `__riscv_vmsbc_vx` / `__riscv_vmsbc_vvm` / `__riscv_vmsbc_vxm`
- 扩展: v

### 1.9 Widening (宽化整数运算)
- 计算模式: widening / element-wise / scalar-broadcast / accumulation
- 语义: 结果为输入宽度的 2 倍
- 关键词: widening, widen, 宽化, 扩展加法, 扩展乘法
- intrinsic:
  - `__riscv_vwadd_vv/vx/wv/wx` — 宽化有符号加
  - `__riscv_vwaddu_vv/vx/wv/wx` — 宽化无符号加
  - `__riscv_vwsub_vv/vx/wv/wx` — 宽化有符号减
  - `__riscv_vwsubu_vv/vx/wv/wx` — 宽化无符号减
  - `__riscv_vwmul_vv/vx` — 宽化有符号乘
  - `__riscv_vwmulu_vv/vx` — 宽化无符号乘
  - `__riscv_vwmulsu_vv/vx` — 宽化有符号*无符号乘
  - `__riscv_vwmacc_vv/vx` — 宽化乘累加
  - `__riscv_vwmaccu_vv/vx` — 宽化无符号乘累加
- 扩展: v
- 用户表述: "宽化加法", "widening multiply", "16位乘得到32位结果"

### 1.10 Extension (符号/零扩展)
- 计算模式: widening (特殊)
- 语义: `res[i] = sext(op1[i])` 或 `res[i] = zext(op1[i])`
- 关键词: sign extend, zero extend, sext, zext, 符号扩展, 零扩展
- intrinsic:
  - `__riscv_vsext_vf2` / `__riscv_vsext_vf4` / `__riscv_vsext_vf8`
  - `__riscv_vzext_vf2` / `__riscv_vzext_vf4` / `__riscv_vzext_vf8`
- 扩展: v
- 用户表述: "符号扩展", "zero extend vector", "i8扩展到i32"

---

## 2. Arithmetic.Float — 浮点算术运算

### 2.1 AddSub (浮点加减)
- 计算模式: element-wise / scalar-broadcast
- 语义: `res[i] = op1[i] + op2[i]` (浮点)
- 关键词: float add, float sub, 浮点加, 浮点减
- intrinsic:
  - `__riscv_vfadd_vv` / `__riscv_vfadd_vf`
  - `__riscv_vfsub_vv` / `__riscv_vfsub_vf`
  - `__riscv_vfrsub_vf` — 标量-向量
- 数据类型: f16, f32, f64
- 扩展: v (f16 需 Zvfh)
- 用户表述: "浮点向量加法", "float vector add", "逐元素浮点相加"

### 2.2 Mul / Div (浮点乘除)
- 计算模式: element-wise / scalar-broadcast
- 语义: `res[i] = op1[i] * op2[i]` 或 `/ `
- 关键词: float mul, float div, 浮点乘, 浮点除
- intrinsic:
  - `__riscv_vfmul_vv` / `__riscv_vfmul_vf`
  - `__riscv_vfdiv_vv` / `__riscv_vfdiv_vf`
  - `__riscv_vfrdiv_vf` — 标量/向量
- 扩展: v
- 用户表述: "浮点乘法", "float divide", "向量浮点除"

### 2.3 FMA (融合乘加)
- 计算模式: accumulation
- 语义: `res[i] = (vs1 * vs2[i]) + vd[i]` (fused, 单次舍入)
- 关键词: fma, fused multiply-add, 融合乘加, multiply accumulate
- intrinsic:
  - `__riscv_vfmacc_vv` / `__riscv_vfmacc_vf` — vd += vs1 * vs2
  - `__riscv_vfnmacc_vv` / `__riscv_vfnmacc_vf` — vd = -(vs1*vs2) - vd
  - `__riscv_vfmsac_vv` / `__riscv_vfmsac_vf` — vd = vs1*vs2 - vd
  - `__riscv_vfnmsac_vv` / `__riscv_vfnmsac_vf` — vd = -(vs1*vs2) + vd
  - `__riscv_vfmadd_vv` / `__riscv_vfmadd_vf` — vd = vd*vs1 + vs2
  - `__riscv_vfnmadd_vv` / `__riscv_vfnmadd_vf`
  - `__riscv_vfmsub_vv` / `__riscv_vfmsub_vf`
  - `__riscv_vfnmsub_vv` / `__riscv_vfnmsub_vf`
- 扩展: v
- 用户表述: "浮点乘加", "FMA", "fused multiply add", "a*b+c"

### 2.4 MinMax (浮点最值)
- 计算模式: element-wise / scalar-broadcast
- 语义: `res[i] = min(op1[i], op2[i])`
- 关键词: float min, float max, 浮点最值
- intrinsic:
  - `__riscv_vfmin_vv` / `__riscv_vfmin_vf`
  - `__riscv_vfmax_vv` / `__riscv_vfmax_vf`
- 扩展: v

### 2.5 Neg / Abs (浮点取反/绝对值)
- 计算模式: element-wise-unary
- 语义: `res[i] = -op1[i]` 或 `|op1[i]|`
- 关键词: float neg, float abs, 浮点取反, 浮点绝对值
- intrinsic: `__riscv_vfneg_v`, `__riscv_vfabs_v`
- 扩展: v

### 2.6 Sqrt / Reciprocal (平方根/倒数)
- 计算模式: element-wise-unary
- 语义: `res[i] = sqrt(op1[i])` 或 `≈ 1/op1[i]`
- 关键词: sqrt, square root, reciprocal, rsqrt, 平方根, 倒数
- intrinsic:
  - `__riscv_vfsqrt_v` — 精确平方根
  - `__riscv_vfrec7_v` — 倒数估计 (7-bit 精度)
  - `__riscv_vfrsqrt7_v` — 倒数平方根估计
- 扩展: v
- 用户表述: "向量平方根", "reciprocal estimate", "1/sqrt(x)"

### 2.7 SignInjection (符号注入)
- 计算模式: element-wise / scalar-broadcast
- 语义: 复制/取反/异或符号位
- 关键词: sign injection, sgnj, copysign, 符号注入
- intrinsic:
  - `__riscv_vfsgnj_vv` / `__riscv_vfsgnj_vf` — 复制符号
  - `__riscv_vfsgnjn_vv` / `__riscv_vfsgnjn_vf` — 取反符号
  - `__riscv_vfsgnjx_vv` / `__riscv_vfsgnjx_vf` — 异或符号
- 扩展: v

### 2.8 Classify (浮点分类)
- 计算模式: element-wise-unary
- 语义: 返回浮点数的类别位域 (NaN/Inf/Zero/Subnormal/Normal)
- 关键词: classify, fp class, 浮点分类
- intrinsic: `__riscv_vfclass_v`
- 扩展: v

### 2.9 Widening (宽化浮点运算)
- 计算模式: widening / accumulation
- 语义: 结果宽度为输入的 2 倍
- 关键词: widening float, 宽化浮点
- intrinsic:
  - `__riscv_vfwadd_vv/vf/wv/wf` — 宽化浮点加
  - `__riscv_vfwsub_vv/vf/wv/wf` — 宽化浮点减
  - `__riscv_vfwmul_vv/vf` — 宽化浮点乘
  - `__riscv_vfwmacc_vv/vf` — 宽化浮点乘累加
  - `__riscv_vfwnmacc/vfwmsac/vfwnmsac` — 变体
- 扩展: v

---

## 3. Arithmetic.FixedPoint — 定点运算

### 3.1 SaturatingAdd/Sub (饱和加减)
- 计算模式: element-wise / scalar-broadcast
- 语义: `res[i] = clamp(op1[i] + op2[i], MIN, MAX)`
- 关键词: saturating, saturate, 饱和加, 饱和减, clamp
- intrinsic:
  - `__riscv_vsadd_vv/vx` / `__riscv_vsaddu_vv/vx`
  - `__riscv_vssub_vv/vx` / `__riscv_vssubu_vv/vx`
- 扩展: v
- 用户表述: "饱和加法", "saturating add", "溢出截断"

### 3.2 Averaging (平均加减)
- 计算模式: element-wise / scalar-broadcast
- 语义: `res[i] = (op1[i] + op2[i] + 1) >> 1`
- 关键词: averaging, average, 平均, 均值
- intrinsic:
  - `__riscv_vaadd_vv/vx` / `__riscv_vaaddu_vv/vx`
  - `__riscv_vasub_vv/vx` / `__riscv_vasubu_vv/vx`
- 扩展: v

### 3.3 FractionalMul (小数乘法)
- 计算模式: element-wise / scalar-broadcast
- 语义: `res[i] = (op1[i] * op2[i]) >> (SEW-1)` (Q格式定点乘)
- 关键词: fractional multiply, smul, 小数乘, 定点乘
- intrinsic: `__riscv_vsmul_vv` / `__riscv_vsmul_vx`
- 扩展: v

### 3.4 ScalingShift / NarrowingShift (缩放移位/窄化移位)
- 计算模式: narrowing
- 语义: 带舍入和饱和的窄化移位
- 关键词: narrowing shift, round, clip, 窄化移位, 舍入移位
- intrinsic:
  - `__riscv_vnsrl_wv/wx/wi` — 窄化逻辑右移
  - `__riscv_vnsra_wv/wx/wi` — 窄化算术右移
  - `__riscv_vnclipu_wv/wx/wi` — 窄化无符号舍入裁剪
  - `__riscv_vnclip_wv/wx/wi` — 窄化有符号舍入裁剪
  - `__riscv_vncvt_x_x_w` — 窄化类型转换
- 扩展: v

---

## 4. Bitwise — 位操作

### 4.1 AND / OR / XOR / NOT
- 计算模式: element-wise / scalar-broadcast / element-wise-unary
- 语义: 逐位逻辑运算
- 关键词: and, or, xor, not, 与, 或, 异或, 非, 按位
- intrinsic:
  - `__riscv_vand_vv/vx` — AND
  - `__riscv_vor_vv/vx` — OR
  - `__riscv_vxor_vv/vx` — XOR
  - `__riscv_vnot_v` — NOT
  - `__riscv_vandn_vv/vx` — ANDN (需 Zvbb)
- 扩展: v / Zvbb
- 用户表述: "按位与", "bitwise AND", "向量异或"

### 4.2 Shift (移位)
- 计算模式: element-wise / scalar-broadcast
- 语义: `res[i] = op1[i] << shift` 或 `>> shift`
- 关键词: shift, left shift, right shift, 左移, 右移, 逻辑移位, 算术移位
- intrinsic:
  - `__riscv_vsll_vv/vx/vi` — 逻辑左移
  - `__riscv_vsrl_vv/vx/vi` — 逻辑右移
  - `__riscv_vsra_vv/vx/vi` — 算术右移
  - `__riscv_vssrl_vv/vx/vi` — 带舍入逻辑右移
  - `__riscv_vssra_vv/vx/vi` — 带舍入算术右移
  - `__riscv_vwsll_vv/vx/vi` — 宽化逻辑左移
- 扩展: v
- 用户表述: "左移", "shift left", "算术右移", "shr"

### 4.3 Rotate (循环移位)
- 计算模式: element-wise / scalar-broadcast
- 语义: 循环左移/右移
- 关键词: rotate, rol, ror, 循环移位
- intrinsic: `__riscv_vrol_vv/vx`, `__riscv_vror_vv/vx/vi`
- 扩展: Zvbb
- 用户表述: "循环左移", "rotate right"

### 4.4 CarrylessMul (无进位乘法)
- 计算模式: element-wise / scalar-broadcast
- 语义: GF(2) 上的多项式乘法
- 关键词: carryless multiply, clmul, GF(2), 无进位乘
- intrinsic: `__riscv_vclmul_vv/vx`, `__riscv_vclmulh_vv/vx`
- 扩展: Zvbc

### 4.5 ByteReverse / BitReverse (字节/位反转)
- 计算模式: element-wise-unary
- 语义: 反转字节顺序或位顺序
- 关键词: byte reverse, bit reverse, endian swap, 字节反转, 位反转
- intrinsic: `__riscv_vrev8_v`, `__riscv_vbrev8_v`, `__riscv_vbrev_v`
- 扩展: Zvbb

### 4.6 CountLeadingTrailing (前导/尾随计数)
- 计算模式: element-wise-unary
- 语义: 计数前导零/尾随零/置位位
- 关键词: clz, ctz, cpop, count leading zeros, 前导零
- intrinsic: `__riscv_vclz_v`, `__riscv_vctz_v`, `__riscv_vcpop_v`
- 扩展: Zvbb

---

## 5. Compare — 比较运算

### 5.1 Integer Compare
- 计算模式: comparison
- 语义: `mask[i] = (op1[i] cmp op2[i])` → 产生掩码
- 关键词: compare, equal, less than, greater than, 比较, 等于, 小于, 大于
- intrinsic:
  - `__riscv_vmseq_vv/vx/vi` — ==
  - `__riscv_vmsne_vv/vx/vi` — !=
  - `__riscv_vmslt_vv/vx` — < (有符号)
  - `__riscv_vmsltu_vv/vx` — < (无符号)
  - `__riscv_vmsle_vv/vx/vi` — <=
  - `__riscv_vmsleu_vv/vx/vi` — <= (无符号)
  - `__riscv_vmsgt_vv/vx/vi` — >
  - `__riscv_vmsgtu_vv/vx/vi` — > (无符号)
  - `__riscv_vmsge_vv/vx` — >=
  - `__riscv_vmsgeu_vv/vx` — >= (无符号)
- 扩展: v
- 用户表述: "向量比较", "compare vectors", "找出大于阈值的元素"

### 5.2 Float Compare
- 计算模式: comparison
- 语义: 浮点比较产生掩码
- 关键词: float compare, 浮点比较
- intrinsic:
  - `__riscv_vmfeq_vv/vf` — ==
  - `__riscv_vmfne_vv/vf` — !=
  - `__riscv_vmflt_vv/vf` — <
  - `__riscv_vmfle_vv/vf` — <=
  - `__riscv_vmfgt_vv/vf` — >
  - `__riscv_vmfge_vv/vf` — >=
- 扩展: v

---

## 6. Mask — 掩码操作

### 6.1 Logical (掩码逻辑)
- 计算模式: element-wise (在掩码位上)
- 语义: 掩码寄存器间的逻辑运算
- 关键词: mask logical, mask and, mask or, 掩码逻辑
- intrinsic:
  - `__riscv_vmand_mm` — AND
  - `__riscv_vmnand_mm` — NAND
  - `__riscv_vmandn_mm` — ANDN
  - `__riscv_vmor_mm` — OR
  - `__riscv_vmnor_mm` — NOR
  - `__riscv_vmorn_mm` — ORN
  - `__riscv_vmxor_mm` — XOR
  - `__riscv_vmxnor_mm` — XNOR
- 扩展: v

### 6.2 FindFirst / PopCount / SetBefore/Including/OnlyFirst
- 计算模式: mask-operation
- 语义: 在掩码上执行搜索/计数操作
- 关键词: find first, popcount, set before first, 查找首个, 计数
- intrinsic:
  - `__riscv_vfirst_m` — 查找首个置位位索引
  - `__riscv_vcpop_m` — 掩码中置位位计数
  - `__riscv_vmsbf_m` — 首个置位之前的位设为1
  - `__riscv_vmsif_m` — 含首个置位的位设为1
  - `__riscv_vmsof_m` — 仅首个置位设为1
- 扩展: v

### 6.3 Iota
- 计算模式: mask-operation → element-wise
- 语义: `res[i] = popcount(mask[0:i])` (前缀和)
- 关键词: iota, prefix sum, 前缀计数
- intrinsic: `__riscv_viota_m`
- 扩展: v

---

## 7. Memory — 访存操作

### 7.1 UnitStride (连续访存)
- 计算模式: memory-load / memory-store
- 语义: `vec[i] = mem[base + i*EEW/8]`
- 关键词: load, store, unit-stride, contiguous, 连续加载, 连续存储
- intrinsic:
  - `__riscv_vle8/16/32/64_v` — 连续加载
  - `__riscv_vse8/16/32/64_v` — 连续存储
  - `__riscv_vlm_v` / `__riscv_vsm_v` — 掩码加载/存储
- 扩展: v
- 用户表述: "加载向量", "load array", "连续内存读取", "store vector"

### 7.2 Strided (跨步访存)
- 计算模式: memory-load / memory-store
- 语义: `vec[i] = mem[base + i*stride]`
- 关键词: strided, stride, 跨步, 等间距
- intrinsic:
  - `__riscv_vlse8/16/32/64_v` — 跨步加载
  - `__riscv_vsse8/16/32/64_v` — 跨步存储
- 扩展: v
- 用户表述: "跨步加载", "strided access", "每隔N个元素取一个"

### 7.3 Indexed (索引访存 / Gather / Scatter)
- 计算模式: memory-load / memory-store
- 语义: `vec[i] = mem[base + index[i]]`
- 关键词: indexed, gather, scatter, 索引加载, 聚集, 分散
- intrinsic:
  - `__riscv_vluxei8/16/32/64_v` — 无序索引加载 (gather)
  - `__riscv_vloxei8/16/32/64_v` — 有序索引加载
  - `__riscv_vsuxei8/16/32/64_v` — 无序索引存储 (scatter)
  - `__riscv_vsoxei8/16/32/64_v` — 有序索引存储
- 扩展: v
- 用户表述: "gather", "scatter", "按索引加载", "indirect access"

### 7.4 Segment (段访存 / AoS)
- 计算模式: memory-load / memory-store
- 语义: 加载/存储交错结构体 (Array of Structures)
- 关键词: segment, AoS, interleave, deinterleave, 段加载, 结构体
- intrinsic:
  - `__riscv_vlseg{2-8}e{8/16/32/64}_v` — 连续段加载
  - `__riscv_vsseg{2-8}e{8/16/32/64}_v` — 连续段存储
  - `__riscv_vlsseg{2-8}e*_v` — 跨步段加载
  - `__riscv_vssseg{2-8}e*_v` — 跨步段存储
  - `__riscv_vluxseg{2-8}ei*_v` — 索引段加载
  - `__riscv_vsoxseg{2-8}ei*_v` — 索引段存储
- 扩展: v
- 用户表述: "加载RGB像素", "deinterleave", "struct of arrays", "段加载"

### 7.5 FaultOnlyFirst (仅首个错误加载)
- 计算模式: memory-load
- 语义: 加载直到首次缺页，返回实际加载长度
- 关键词: fault-only-first, strlen, 安全加载
- intrinsic: `__riscv_vle{8/16/32/64}ff_v`
- 扩展: v
- 用户表述: "fault only first", "安全字符串加载"

---

## 8. Permutation — 排列/重排

### 8.1 Slide (滑动)
- 计算模式: permutation
- 语义: `res[i] = src[i - offset]` (上滑) 或 `src[i + offset]` (下滑)
- 关键词: slide, slideup, slidedown, 滑动, 移位
- intrinsic:
  - `__riscv_vslideup_vx/vi` — 向上滑动
  - `__riscv_vslidedown_vx/vi` — 向下滑动
  - `__riscv_vslide1up_vx` / `__riscv_vslide1down_vx` — 滑动并插入标量
  - `__riscv_vfslide1up_vf` / `__riscv_vfslide1down_vf` — 浮点版
- 扩展: v
- 用户表述: "向量滑动", "shift elements", "slide down by 1"

### 8.2 Gather (寄存器内聚集)
- 计算模式: permutation
- 语义: `res[i] = src[index[i]]`
- 关键词: gather, shuffle, vrgather, 聚集, 重排, shuffle
- intrinsic:
  - `__riscv_vrgather_vv/vx/vi` — 按索引聚集
  - `__riscv_vrgatherei16_vv` — 16位索引版
- 扩展: v
- 用户表述: "shuffle vector", "按索引重排", "permute elements"

### 8.3 Compress (压缩)
- 计算模式: permutation
- 语义: 根据掩码选择元素紧凑排列
- 关键词: compress, filter, 压缩, 筛选
- intrinsic: `__riscv_vcompress_vm`
- 扩展: v
- 用户表述: "compress by mask", "筛选元素", "去掉被掩码屏蔽的"

### 8.4 Zip / Unzip (交织/解交织)
- 计算模式: permutation
- 语义: 将两个向量交织或解交织
- 关键词: zip, unzip, interleave, deinterleave, 交织
- intrinsic: `__riscv_vzip_v`, `__riscv_vunzip_v`
- 扩展: Zvzip

---

## 9. Reduction — 归约运算

### 9.1 Integer Reduction
- 计算模式: reduction
- 语义: `scalar = fold(vec[0:vl], init)`
- 关键词: reduction, reduce, sum, fold, 归约, 求和, 累加
- intrinsic:
  - `__riscv_vredsum_vs` — 求和
  - `__riscv_vredmax_vs` / `__riscv_vredmaxu_vs` — 最大值
  - `__riscv_vredmin_vs` / `__riscv_vredminu_vs` — 最小值
  - `__riscv_vredand_vs` — AND 归约
  - `__riscv_vredor_vs` — OR 归约
  - `__riscv_vredxor_vs` — XOR 归约
- 扩展: v
- 用户表述: "向量求和", "reduce to scalar", "所有元素相加", "归约最大值"

### 9.2 Float Reduction
- 计算模式: reduction
- 语义: 浮点归约
- 关键词: float reduction, float sum, 浮点归约
- intrinsic:
  - `__riscv_vfredosum_vs` — 有序浮点求和
  - `__riscv_vfredusum_vs` — 无序浮点求和
  - `__riscv_vfredmax_vs` / `__riscv_vfredmin_vs`
- 扩展: v

### 9.3 Widening Reduction
- 计算模式: reduction (宽化)
- 语义: 归约结果宽度为输入的 2 倍
- 关键词: widening reduction, 宽化归约
- intrinsic:
  - `__riscv_vwredsum_vs` / `__riscv_vwredsumu_vs`
  - `__riscv_vfwredosum_vs` / `__riscv_vfwredusum_vs`
- 扩展: v

---

## 10. Conversion — 类型转换

### 10.1 Integer Widen / Narrow
- 计算模式: widening / narrowing
- 语义: 整数宽度转换
- 关键词: integer convert, widen, narrow, 整数转换, 宽化, 窄化
- intrinsic:
  - `__riscv_vwcvt_x_x_v` — 有符号宽化
  - `__riscv_vwcvtu_x_x_v` — 无符号宽化
  - `__riscv_vncvt_x_x_w` — 窄化
- 扩展: v

### 10.2 Int ↔ Float
- 计算模式: conversion / widening / narrowing
- 语义: 整数与浮点之间的转换
- 关键词: int to float, float to int, convert, 整数转浮点, 浮点转整数
- intrinsic:
  - `__riscv_vfcvt_f_x_v` / `__riscv_vfcvt_f_xu_v` — int → float
  - `__riscv_vfcvt_x_f_v` / `__riscv_vfcvt_xu_f_v` — float → int
  - `__riscv_vfcvt_rtz_x_f_v` / `__riscv_vfcvt_rtz_xu_f_v` — 截断模式
  - `__riscv_vfwcvt_f_x_v` / `__riscv_vfwcvt_f_xu_v` — 宽化 int → float
  - `__riscv_vfncvt_x_f_w` / `__riscv_vfncvt_xu_f_w` — 窄化 float → int
  - `__riscv_vfwcvt_f_f_v` — 宽化 float → float (f16→f32)
  - `__riscv_vfncvt_f_f_w` — 窄化 float → float (f32→f16)
  - `__riscv_vfncvt_rod_f_f_w` — 奇数舍入窄化
- 扩展: v
- 用户表述: "整数转浮点", "float to int", "f16扩展到f32", "类型转换"

### 10.3 BFloat16 / OFP8
- 计算模式: conversion / widening / narrowing
- 语义: BF16/FP8 相关转换
- 关键词: bfloat16, bf16, ofp8, fp8, e4m3, e5m2
- intrinsic:
  - `__riscv_vfwcvtbf16_f_f_v` — bf16 → f32
  - `__riscv_vfncvtbf16_f_f_w` — f32 → bf16
  - `__riscv_vfncvt_f_f_q` — f32 → ofp8
- 扩展: Zvfbfmin / Zvfofp8min

### 10.4 Reinterpret (重解释)
- 计算模式: conversion (零开销)
- 语义: 不改变位模式，仅改变类型解释
- 关键词: reinterpret, cast, bitcast, 重解释, 类型双关
- intrinsic: `__riscv_vreinterpret_v`
- 扩展: v
- 用户表述: "reinterpret cast", "把int32向量当作float32看"

---

## 11. DotProduct — 点积运算

- 计算模式: dot-product
- 语义: 硬件融合的乘累加点积
- 关键词: dot product, 点积, 内积
- intrinsic:
  - `__riscv_zvqwdota_vv` — 8-bit 四倍宽化点积 (Zvqwdota8i)
  - `__riscv_zvqwbdota_vv` — 批量四倍宽化点积
  - `__riscv_zvfwdota_vv` — BF16 宽化点积
  - `__riscv_zvfwbdota_vv` — BF16 批量宽化点积
  - `__riscv_zvfqwdota_vv` — FP8 四倍宽化点积
  - `__riscv_zvfbdota_vv` — FP32 批量点积
- 扩展: Zvqwdota8i / Zvfwdota16bf / Zvfofp8min 等
- 用户表述: "点积", "dot product", "向量内积", "int8 matmul acceleration"

---

## 12. Crypto — 密码学运算

- 计算模式: element-wise (按轮)
- 关键词: AES, SHA, SM3, SM4, GCM, crypto, 加密, 哈希
- intrinsic:
  - AES: `__riscv_vaesef/vaesem/vaesdf/vaesdm/vaesz/vaeskf1/vaeskf2` (Zvkned)
  - SHA2: `__riscv_vsha2ms/vsha2cl/vsha2ch` (Zvknh)
  - SM3: `__riscv_vsm3me/vsm3c` (Zvksh)
  - SM4: `__riscv_vsm4k/vsm4r` (Zvksed)
  - GCM: `__riscv_vghsh/vgmul` (Zvkg)
- 用户表述: "AES加密", "SHA256加速", "SM4"

---

## 13. Config — 向量配置

- 计算模式: config
- 语义: 设置 vl 和 vtype (SEW, LMUL, tail/mask policy)
- 关键词: vsetvl, set vl, configure vector, 设置向量长度
- intrinsic:
  - `__riscv_vsetvl_e{sew}m{lmul}` — 设置 vl (返回实际 vl)
  - `__riscv_vsetvlmax_e{sew}m{lmul}` — 获取 VLMAX
- 扩展: v
- 用户表述: "设置向量长度", "vsetvl", "配置SEW和LMUL"

---

## 14. Utility — 工具/数据搬运

### 14.1 Creation / Initialization
- 计算模式: creation
- 语义: 创建全零/全值向量
- 关键词: create, init, zero, undefined, 创建向量, 初始化
- intrinsic:
  - `__riscv_vmv_v_x` / `__riscv_vmv_v_v` / `__riscv_vmv_v_i` — 整数广播
  - `__riscv_vfmv_v_f` — 浮点广播
  - `__riscv_vcreate_v` — 从两个半向量创建
- 扩展: v
- 用户表述: "创建全零向量", "broadcast scalar to vector", "初始化向量"

### 14.2 ScalarMove (标量移动)
- 计算模式: scalar-move
- 语义: 向量寄存器 ↔ 标量寄存器
- 关键词: scalar move, extract element, insert element, 标量移动
- intrinsic:
  - `__riscv_vmv_x_s` — vec[0] → 整数标量
  - `__riscv_vmv_s_x` — 整数标量 → vec[0]
  - `__riscv_vfmv_f_s` — vec[0] → 浮点标量
  - `__riscv_vfmv_s_f` — 浮点标量 → vec[0]
- 扩展: v
- 用户表述: "提取第一个元素", "get scalar from vector", "设置首元素"

### 14.3 Merge / Move
- 计算模式: element-wise
- 语义: 根据掩码合并两个向量 / 无条件移动
- 关键词: merge, select, move, 合并, 选择, 移动
- intrinsic:
  - `__riscv_vmerge_vvm` / `__riscv_vmerge_vxm` — 掩码合并
  - `__riscv_vfmerge_vfm` — 浮点掩码合并
  - `__riscv_vmv_v_v` — 向量移动
- 扩展: v
- 用户表述: "根据掩码选择", "merge two vectors", "conditional select"

### 14.4 Extraction / Insertion / LMUL ext/trunc
- 计算模式: utility
- 语义: 从大 LMUL 向量中提取/插入子向量
- 关键词: extract, insert, lmul extension, lmul truncation, 提取, 插入
- intrinsic:
  - `__riscv_vget_v` — 提取子向量
  - `__riscv_vset_v` — 插入子向量
  - `__riscv_vlmul_ext_v` — LMUL 扩展
  - `__riscv_vlmul_trunc_v` — LMUL 截断
- 扩展: v

### 14.5 ElementIndex
- 计算模式: element-wise-unary
- 语义: `res[i] = i` (生成索引序列)
- 关键词: element index, vid, 索引序列
- intrinsic: `__riscv_vid_v`
- 扩展: v
- 用户表述: "生成0,1,2,3...", "element index vector"

---

## 15. BFloat16 Arithmetic — BF16 算术

- 计算模式: 同对应 Float 操作
- 语义: 在 BF16 精度下的算术运算
- 关键词: bfloat16, bf16
- intrinsic:
  - `__riscv_vfadd_vv_bf16` 等 (Zvfbfa 扩展)
  - `__riscv_vfwmaccbf16_vf/vv` — BF16 宽化乘累加
- 扩展: Zvfbfmin / Zvfbfwma

---

## 附录: 操作数形式说明

| 后缀 | 含义 | 示例 |
|------|------|------|
| `_vv` | 向量-向量 | vadd_vv: vec + vec |
| `_vx` | 向量-整数标量 | vadd_vx: vec + int |
| `_vf` | 向量-浮点标量 | vfadd_vf: vec + float |
| `_vi` | 向量-立即数 | vadd_vi: vec + imm(-16~15) |
| `_vs` | 向量-向量(归约源) | vredsum_vs |
| `_vvm`/`_vxm` | 带掩码输入 | vadc_vvm: 带进位加 |
| `_mm` | 掩码-掩码 | vmand_mm |

## 附录: 策略后缀说明

| 后缀 | 含义 |
|------|------|
| (无) | 默认: tail-agnostic, mask-agnostic |
| `_m` | 带掩码 (mask) |
| `_tu` | tail-undisturbed |
| `_mu` | mask-undisturbed |
| `_tum` | tail-undisturbed + mask |
| `_tumu` | tail-undisturbed + mask-undisturbed |
| `_rm` | 带舍入模式 (rounding mode) |
