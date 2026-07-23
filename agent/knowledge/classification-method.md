# RVV Intrinsic 分类方法论

本文档定义了 RVV intrinsic 的分类原则、归类决策流程和扩展记录模板，用于指导未来新增扩展指令的归类。

## 1. 分类原则

### 双维度正交模型

每个 intrinsic 同时拥有两个独立的分类标签：

| 维度 | 名称 | 回答的问题 | 用途 |
|------|------|-----------|------|
| 维度 1 | **功能域 (functional_domain)** | "做什么运算？" | 意图匹配：将用户需求映射到具体操作 |
| 维度 2 | **计算模式 (computation_pattern)** | "数据怎么流动？" | 表达式分解：支撑复杂算子的拆解与组合 |

### 功能域划分原则

- 按**核心数学/逻辑语义**划分，而非按指令编码或寄存器类型
- 层级结构：`大类.子类.具体操作`（如 `Arithmetic.Integer.Add`）
- 同一大类下的操作共享代数性质（如整数加法满足交换律、结合律）
- 扩展指令优先归入已有功能域；仅当语义完全新颖时才新增子类

### 计算模式划分原则

- 按**输入输出的索引关系**划分，关注数据流形态
- 每种模式对应一种爱因斯坦记法中的基本操作模式
- 模式列表是有限且可扩展的（新增模式需明确定义其索引映射语义）

## 2. 功能域体系

```
Arithmetic
├── Integer: Add, Sub, AddSub, Mul, Div, MulAdd, MinMax, Neg, Abs, AbsDiff,
│            CarryBorrow, Extension, WideningAdd, WideningSub, WideningAddSub,
│            WideningMul, WideningMulAdd, WideningAbsDiff
├── Float: AddSub, Mul, Div, FMA, MinMax, Neg, Abs, Sqrt, Reciprocal,
│          ReciprocalSqrt, SignInjection, Classify, WideningAddSub, WideningMul, WideningFMA
├── FixedPoint: SaturatingAdd, SaturatingSub, Averaging, FractionalMul, ScalingShift,
│               Clip, NarrowingShift
└── BFloat16: AddSub, Mul, FMA, General

Bitwise: AND, OR, XOR, NOT, ANDN, ShiftLeft, ShiftRight, Rotate,
         CarrylessMul, ByteReverse, BitReverse, CountLeadingTrailing, WideningShiftLeft

Compare: Integer, Float

Mask: Logical, FindFirst, PopCount, SetBeforeFirst, SetIncludingFirst, SetOnlyFirst, Iota

Memory
├── UnitStride: Load, Store
├── Strided: Load, Store
├── Indexed: Load, Store
├── Segment: UnitStrideLoad, UnitStrideStore, StridedLoad, StridedStore, IndexedLoad, IndexedStore
├── FaultOnlyFirst
└── Mask

Permutation: SlideUp, SlideDown, Slide1, Gather, Compress, Zip, Unzip

Reduction
├── Integer: (sum, min, max, and, or, xor), Widening
└── Float: (sum, min, max), Widening

Conversion
├── Integer: Widen, Narrow
├── Float: Widen, Narrow
├── IntFloat: SameWidth
├── IntToFloat, FloatToInt
├── BFloat16, OFP8
└── Reinterpret

DotProduct
├── Integer: (quad-widen), Batched
├── BF16: (widen), Batched
└── FP8: (quad-widen), Batched

Crypto: AES, SHA2, SM3, SM4, GCM

Config: SetVL

Utility: Creation, Initialization, ScalarMove, Merge, Move, Extraction,
         Insertion, LMULExtension, LMULTruncation, ElementIndex, Pair
```

## 3. 计算模式体系

| 模式 | 索引映射语义 | 爱因斯坦记法 | 典型示例 |
|------|-------------|-------------|---------|
| `element-wise` | res[i] = f(a[i], b[i]) | C_i = A_i op B_i | vadd_vv, vmul_vv |
| `element-wise-unary` | res[i] = f(a[i]) | C_i = f(A_i) | vneg, vfabs, vnot |
| `scalar-broadcast` | res[i] = f(a[i], scalar) | C_i = A_i op s | vadd_vx, vfmul_vf |
| `accumulation` | res[i] = res[i] + f(a[i], b[i]) | C_i += A_i * B_i | vmacc, vfmacc |
| `reduction` | scalar = fold(a[0:vl]) | s = sum_i(A_i) | vredsum, vredmax |
| `widening` | res[i] = widen(f(a[i], ...)) | C_i = widen(A_i op B_i) | vwadd, vfwmul |
| `narrowing` | res[i] = narrow(f(a[i], ...)) | C_i = narrow(A_i) | vnsrl, vfncvt |
| `memory-load` | vec[i] = mem[addr(i)] | V_i = A[f(i)] | vle, vlse, vluxei |
| `memory-store` | mem[addr(i)] = vec[i] | A[f(i)] = V_i | vse, vsse, vsuxei |
| `permutation` | res[i] = a[perm(i)] | C_i = A_{pi(i)} | vrgather, vslide |
| `comparison` | mask[i] = (a[i] cmp b[i]) | M_i = (A_i op B_i) | vmseq, vmflt |
| `conversion` | res[i] = cast(a[i]) | C_i = cast(A_i) | vfcvt, vfwcvt |
| `dot-product` | res[i] = sum_k(a[k] * b[k]) 的硬件融合 | C = A_k * B_k | zvqwdota |
| `scalar-move` | scalar <-> vec[0] | s = A_0 / A_0 = s | vmv_x_s, vmv_s_x |
| `creation` | res[i] = value (无输入向量) | C_i = k | vmv_v_x, vfmv_v_f |
| `mask-operation` | mask_out = f(mask_in) | M' = f(M) | vfirst, vcpop |
| `config` | vl = f(avl, sew, lmul) | (控制流) | vsetvl |
| `utility` | 其他数据搬运 | (视具体操作) | vget, vset, vlmul_ext |

## 4. 归类决策树

对新出现的 RVV 扩展指令，按以下流程确定其分类：

```
新指令
│
├─ 是否访问内存（load/store）？
│   是 → 功能域 = Memory.{访问模式}
│        计算模式 = memory-load / memory-store
│
├─ 是否为逐元素二元运算（res[i] = a[i] op b[i]）？
│   是 → 功能域 = Arithmetic/Bitwise.{运算类型}
│        计算模式 = element-wise（向量-向量）
│                  / scalar-broadcast（向量-标量）
│                  / accumulation（含累加语义）
│
├─ 是否为逐元素一元运算（res[i] = f(a[i])）？
│   是 → 功能域 = Arithmetic/Bitwise.{运算类型}
│        计算模式 = element-wise-unary
│
├─ 是否涉及跨元素聚合（scalar = fold(vec)）？
│   是 → 功能域 = Reduction.{运算类型}
│        计算模式 = reduction
│
├─ 是否改变元素位置/顺序（res[i] = a[perm(i)]）？
│   是 → 功能域 = Permutation.{操作类型}
│        计算模式 = permutation
│
├─ 是否改变数据宽度或类型（不改变数值语义）？
│   是 → 功能域 = Conversion.{转换方向}
│        计算模式 = widening / narrowing / conversion
│
├─ 是否产生掩码（mask[i] = condition）？
│   是 → 功能域 = Compare.{数据类型}
│        计算模式 = comparison
│
├─ 是否操作掩码寄存器本身？
│   是 → 功能域 = Mask.{操作类型}
│        计算模式 = mask-operation
│
├─ 是否为密码学专用指令？
│   是 → 功能域 = Crypto.{算法}
│        计算模式 = element-wise（按轮操作）
│
├─ 是否为点积/乘累加融合指令？
│   是 → 功能域 = DotProduct.{数据类型}
│        计算模式 = dot-product
│
├─ 是否为向量配置/状态指令？
│   是 → 功能域 = Config
│        计算模式 = config
│
└─ 其他 → 功能域 = Utility.{具体操作}
          计算模式 = utility / creation / scalar-move
```

## 5. 新计算模式的引入标准

当新扩展指令的数据流形态无法归入现有计算模式时，需新增模式。新增标准：

1. **不可归约性**：该数据流无法用现有模式的组合表达
2. **爱因斯坦语义明确**：能用索引映射公式 `res[?] = f(src[?])` 精确描述
3. **复用性**：预期至少有 2 条以上指令属于该模式

新增时需记录：
- 模式名称
- 索引映射公式
- 对应的爱因斯坦记法表达
- 示例指令

## 6. 扩展记录模板

每次 RVV 新增扩展指令集时，填写以下模板归档：

```markdown
## 扩展名称: [e.g. Zvxxx]

### 基本信息
- 规范版本: 
- 指令数量: 
- 引入日期: 

### 归类结果
| 指令名 | 功能域 | 计算模式 | 备注 |
|--------|--------|---------|------|
| vxxx.vv | Arithmetic.Integer.Xxx | element-wise | |
| vxxx.vx | Arithmetic.Integer.Xxx | scalar-broadcast | |

### 新计算模式？
- [ ] 否，全部归入已有模式
- [ ] 是，新增模式：
  - 模式名: 
  - 索引映射: 
  - 爱因斯坦语义: 

### 关键词补充
- 中文: 
- 英文: 
```

## 7. 分类维护流程

1. 新扩展草案发布 → 使用决策树初步归类
2. 填写扩展记录模板
3. 运行 `agent/tools/gen-rvv-index.py` 更新索引
4. 更新 `agent/knowledge/taxonomy.md` 中对应节点
5. 验证 agent 推荐准确性
