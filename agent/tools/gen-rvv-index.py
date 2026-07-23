#!/usr/bin/env python3
"""
gen-rvv-index.py - Generate a condensed RVV intrinsic index from the raw JSON data.

Reads: data/rvv-intrinsics-v12.json (16K+ entries with type variants)
Outputs: agent/data/rvv-index.json (~831 base intrinsics, deduplicated)

Each entry in the output contains:
- name: base intrinsic name (e.g. __riscv_vadd_vv)
- functional_domain: hierarchical classification (e.g. Arithmetic.Integer.Add)
- computation_pattern: data flow pattern (e.g. element-wise)
- implDesc: original operation type identifier
- desc: short semantic description
- signature_example: one representative full signature
- operand_form: vv/vx/vf/vi etc.
- extensions: required ISA extensions
- data_types: supported element types
- policies: available policy suffixes (_m, _tu, etc.)
- keywords: searchable terms
"""

import json
import re
import sys
from pathlib import Path
from collections import defaultdict

# Resolve paths relative to project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
INPUT_FILE = PROJECT_ROOT / "data" / "rvv-intrinsics-v12.json"
OUTPUT_FILE = PROJECT_ROOT / "agent" / "data" / "rvv-index.json"


def strip_type_suffix(name: str) -> str:
    """Remove ALL trailing type suffixes from intrinsic name to get base name.
    e.g. __riscv_vadd_vv_i32m1 -> __riscv_vadd_vv
         __riscv_vle32_v_f32m1 -> __riscv_vle32_v
         __riscv_vmseq_vv_i32m1_b8 -> __riscv_vmseq_vv (two suffixes)
         __riscv_vredsum_vs_i32m1_i32m1 -> __riscv_vredsum_vs
         __riscv_vget_v_i32m1_i32mf2 -> __riscv_vget_v
         __riscv_vsetvl_e16m1 -> __riscv_vsetvl (config)
    """
    if 'vsetvl' in name:
        return '__riscv_vsetvl'
    # Repeatedly strip trailing type suffixes:
    # _i8mf8, _u32m2, _f16mf4, _bf16m1, _f64m1, _b8, _b16, _b32, _b64
    # _f8e4m3m1, _f8e5m2mf2 (OFP8 types)
    # There can be multiple (e.g. _i32m1_b8 for compare ops returning mask)
    result = re.sub(r'(_(i|u|bf)\d+m(f?\d+)(x\d+)?|_f\d+(e\d+m\d+)?m(f?\d+)?(x\d+)?|_b\d+)+$', '', name)
    return result


def extract_operand_form(name: str) -> str:
    """Extract operand form from intrinsic name.
    e.g. __riscv_vadd_vv -> vv, __riscv_vadd_vx -> vx
    """
    # Common patterns: _vv, _vx, _vi, _vf, _vs, _v, _vvm, _vxm, _vim
    parts = name.replace('__riscv_', '').split('_')
    if len(parts) >= 2:
        # The second part often contains the operand form
        op_part = parts[1] if len(parts) > 1 else ''
        # Check for known operand forms
        for form in ['vvm', 'vxm', 'vim', 'vvf', 'vv', 'vx', 'vi', 'vf', 'vs', 'v']:
            if op_part == form or op_part.startswith(form):
                return form
    # Fallback: try to find in the full name
    for form in ['vvm', 'vxm', 'vim', 'vvf', 'vv', 'vx', 'vi', 'vf', 'vs']:
        if f'_{form}_' in name or name.endswith(f'_{form}'):
            return form
    return ''


def extract_data_types(items: list) -> list:
    """Extract supported data types from a group of type variants."""
    types = set()
    for item in items:
        ret_type = item.get('ret', {}).get('type', '')
        # Extract element type from vector type: vint32m1_t -> i32, vfloat16mf4_t -> f16
        m = re.search(r'v(int|uint|float|bfloat)(\d+)', ret_type)
        if m:
            prefix = {'int': 'i', 'uint': 'u', 'float': 'f', 'bfloat': 'bf'}[m.group(1)]
            types.add(f"{prefix}{m.group(2)}")
        # Also check args for scalar types
        for arg in item.get('args', []):
            arg_type = arg.get('type', '')
            m2 = re.match(r'(u?int|float|bfloat|float16|bfloat16)(\d+)?_t', arg_type)
            if m2:
                pass  # We mainly care about vector element types
    return sorted(types)


def extract_extensions(item: dict, name: str) -> list:
    """Determine required ISA extensions."""
    exts = set()
    c0 = item.get('c0', '')
    
    # Check from category
    if 'Zvbb' in c0 or 'Zvkb' in c0:
        exts.add('Zvbb')
    if 'Zvbc' in c0:
        exts.add('Zvbc')
    if 'Zvfh' in c0:
        exts.add('Zvfh')
    if 'Zvfbf' in c0 or 'bfloat' in str(item.get('ret', {})):
        exts.add('Zvfbfmin')
    if 'Zvkned' in c0:
        exts.add('Zvkned')
    if 'Zvknh' in c0:
        exts.add('Zvknh')
    if 'Zvksed' in c0:
        exts.add('Zvksed')
    if 'Zvksh' in c0:
        exts.add('Zvksh')
    if 'Zvkg' in c0:
        exts.add('Zvkg')
    if 'Zvabd' in c0:
        exts.add('Zvabd')
    if 'Zvzip' in c0:
        exts.add('Zvzip')
    if 'Zvdot' in c0 or 'zvdot' in name:
        exts.add('Zvdot4a8i')
    if 'Zvqw' in c0 or 'zvqw' in name:
        exts.add('Zvqwdota')
    if 'Zvfw' in c0 and 'dota' in name:
        exts.add('Zvfwdota')
    if 'Zvfb' in c0 and 'dota' in name:
        exts.add('Zvfwbdota')
    if 'ofp8' in c0.lower() or 'fp8' in c0.lower():
        exts.add('Zvfofp8min')
    
    # Check from name patterns
    if '_vandn_' in name or '_vbrev' in name or '_vrol_' in name or '_vror_' in name:
        exts.add('Zvbb')
    if '_vclmul' in name:
        exts.add('Zvbc')
    if '_vaes' in name:
        exts.add('Zvkned')
    if '_vsha2' in name:
        exts.add('Zvknh')
    if '_vsm4' in name:
        exts.add('Zvksed')
    if '_vsm3' in name:
        exts.add('Zvksh')
    if '_vghsh' in name or '_vgmul' in name:
        exts.add('Zvkg')
    
    if not exts:
        exts.add('v')
    
    return sorted(exts)


# === Classification mappings ===

def classify_functional_domain(impl_desc: str, name: str, c0: str) -> str:
    """Map an intrinsic to its functional domain classification."""
    impl = impl_desc.lower() if impl_desc else ''
    n = name.lower()
    
    # Memory operations
    if 'load' in impl or 'store' in impl:
        if 'segment' in impl or 'seg' in n:
            if 'load' in impl:
                if 'strided' in impl:
                    return 'Memory.Segment.StridedLoad'
                elif 'indexed' in impl:
                    return 'Memory.Segment.IndexedLoad'
                else:
                    return 'Memory.Segment.UnitStrideLoad'
            else:
                if 'strided' in impl:
                    return 'Memory.Segment.StridedStore'
                elif 'indexed' in impl:
                    return 'Memory.Segment.IndexedStore'
                else:
                    return 'Memory.Segment.UnitStrideStore'
        if 'fault-only-first' in impl:
            return 'Memory.FaultOnlyFirst'
        if 'indexed' in impl:
            return 'Memory.Indexed.Load' if 'load' in impl else 'Memory.Indexed.Store'
        if 'strided' in impl:
            return 'Memory.Strided.Load' if 'load' in impl else 'Memory.Strided.Store'
        if 'mask' in impl:
            return 'Memory.Mask'
        return 'Memory.UnitStride.Load' if 'load' in impl else 'Memory.UnitStride.Store'
    
    # Reduction
    if 'reduction' in impl:
        if 'float' in impl:
            if 'widening' in impl:
                return 'Reduction.Float.Widening'
            return 'Reduction.Float'
        if 'widening' in impl:
            return 'Reduction.Integer.Widening'
        return 'Reduction.Integer'
    
    # Permutation
    if 'slide' in impl:
        if 'slide1' in impl:
            return 'Permutation.Slide1'
        if 'slidedown' in impl:
            return 'Permutation.SlideDown'
        return 'Permutation.SlideUp'
    if 'gather' in impl:
        return 'Permutation.Gather'
    if 'compress' in impl:
        return 'Permutation.Compress'
    if 'zip' in impl:
        if 'unzip' in impl:
            return 'Permutation.Unzip'
        return 'Permutation.Zip'
    
    # Conversion
    if 'reinterpret' in impl:
        return 'Conversion.Reinterpret'
    if 'ofp8' in impl or 'fp8' in impl or 'f8e4m3' in impl or 'f8e5m2' in impl:
        return 'Conversion.OFP8'
    if 'convert' in impl or 'cvt' in impl:
        if 'narrow' in impl:
            if 'float' in impl and 'int' not in impl:
                return 'Conversion.Float.Narrow'
            if 'int' in impl and 'float' not in impl:
                return 'Conversion.Integer.Narrow'
            if 'float' in impl and 'int' in impl:
                return 'Conversion.FloatToInt.Narrow'
            return 'Conversion.Narrow'
        if 'widen' in impl:
            if 'float' in impl and 'int' not in impl:
                return 'Conversion.Float.Widen'
            if 'int' in impl and 'float' not in impl:
                return 'Conversion.Integer.Widen'
            if 'int' in impl and 'float' in impl:
                return 'Conversion.IntToFloat.Widen'
            return 'Conversion.Widen'
        if 'single-width' in impl:
            if 'float' in impl:
                return 'Conversion.IntFloat.SameWidth'
            return 'Conversion.IntFloat.SameWidth'
        if 'bf16' in impl or 'bfloat' in impl:
            return 'Conversion.BFloat16'
        if 'ofp8' in impl or 'fp8' in impl:
            return 'Conversion.OFP8'
        return 'Conversion.General'
    
    # Dot product
    if 'dot' in impl or 'dota' in n:
        if 'bf16' in impl or 'bf16' in n:
            if 'batch' in impl:
                return 'DotProduct.BF16.Batched'
            return 'DotProduct.BF16'
        if 'fp8' in impl:
            if 'batch' in impl:
                return 'DotProduct.FP8.Batched'
            return 'DotProduct.FP8'
        if 'batch' in impl:
            return 'DotProduct.Integer.Batched'
        return 'DotProduct.Integer'
    
    # Crypto
    if 'aes' in n or 'zvkned' in c0.lower():
        return 'Crypto.AES'
    if 'sha2' in n or 'zvknh' in c0.lower():
        return 'Crypto.SHA2'
    if 'sm3' in n or 'zvksh' in c0.lower():
        return 'Crypto.SM3'
    if 'sm4' in n or 'zvksed' in c0.lower():
        return 'Crypto.SM4'
    if 'ghsh' in n or 'gmul' in n or 'zvkg' in c0.lower():
        return 'Crypto.GCM'
    
    # Mask operations
    if 'mask' in impl and 'logical' in impl:
        return 'Mask.Logical'
    if 'find-first' in impl or 'vfirst' in impl:
        return 'Mask.FindFirst'
    if 'population' in impl or 'vcpop' in impl:
        return 'Mask.PopCount'
    if 'set-before' in impl or 'vmsbf' in impl:
        return 'Mask.SetBeforeFirst'
    if 'set-including' in impl or 'vmsif' in impl:
        return 'Mask.SetIncludingFirst'
    if 'set-only' in impl or 'vmsof' in impl:
        return 'Mask.SetOnlyFirst'
    if 'iota' in impl:
        return 'Mask.Iota'
    if 'element-index' in impl:
        return 'Utility.ElementIndex'
    
    # Comparison
    if 'comparison' in impl or 'compare' in impl:
        if 'float' in impl or 'bfloat' in impl:
            return 'Compare.Float'
        return 'Compare.Integer'
    
    # Config
    if 'set-vl' in impl or 'vsetvl' in n:
        return 'Config.SetVL'
    
    # Utility
    if 'creation' in impl:
        return 'Utility.Creation'
    if 'initialization' in impl:
        return 'Utility.Initialization'
    if 'scalar-move' in impl:
        return 'Utility.ScalarMove'
    if 'merge' in impl:
        return 'Utility.Merge'
    if 'move' in impl:
        return 'Utility.Move'
    if 'extraction' in impl:
        return 'Utility.Extraction'
    if 'insertion' in impl:
        return 'Utility.Insertion'
    if 'lmul-extension' in impl or 'lmul-ext' in impl:
        return 'Utility.LMULExtension'
    if 'lmul-truncation' in impl or 'lmul-trunc' in impl:
        return 'Utility.LMULTruncation'
    if 'extension' in impl and 'integer' in impl:
        return 'Arithmetic.Integer.Extension'
    if 'vpair' in impl:
        return 'Utility.Pair'
    
    # Fixed-point
    if 'saturating' in impl:
        if 'add' in impl:
            return 'Arithmetic.FixedPoint.SaturatingAdd'
        if 'sub' in impl:
            return 'Arithmetic.FixedPoint.SaturatingSub'
        return 'Arithmetic.FixedPoint.Saturating'
    if 'averaging' in impl:
        return 'Arithmetic.FixedPoint.Averaging'
    if 'fractional-multiply' in impl:
        return 'Arithmetic.FixedPoint.FractionalMul'
    if 'scaling-shift' in impl:
        return 'Arithmetic.FixedPoint.ScalingShift'
    if 'clip' in impl:
        return 'Arithmetic.FixedPoint.Clip'
    if 'narrowing-integer-right-shift' in impl:
        return 'Arithmetic.FixedPoint.NarrowingShift'
    
    # Bitwise
    if 'bitwise' in impl:
        if 'unary' in impl or 'not' in n:
            return 'Bitwise.NOT'
        if 'andn' in n:
            return 'Bitwise.ANDN'
        if 'and' in n:
            return 'Bitwise.AND'
        if 'or' in n:
            return 'Bitwise.OR'
        if 'xor' in n:
            return 'Bitwise.XOR'
        return 'Bitwise.Binary'
    if 'vandn' in n:
        return 'Bitwise.ANDN'
    if 'shift' in impl or 'bit-shift' in impl:
        if 'left' in impl:
            return 'Bitwise.ShiftLeft'
        if 'right' in impl:
            return 'Bitwise.ShiftRight'
        return 'Bitwise.Shift'
    if 'rotate' in impl or 'vrol' in n or 'vror' in n:
        return 'Bitwise.Rotate'
    if 'clmul' in n or 'carryless' in impl:
        return 'Bitwise.CarrylessMul'
    if 'rev8' in n or 'brev8' in n:
        return 'Bitwise.ByteReverse'
    if 'brev' in n:
        return 'Bitwise.BitReverse'
    if 'clz' in n or 'ctz' in n or 'cpop' in n:
        return 'Bitwise.CountLeadingTrailing'
    
    # Arithmetic - Integer
    if 'integer-add' in impl or ('add' in impl and 'integer' in impl):
        if 'widening' in impl:
            return 'Arithmetic.Integer.WideningAdd'
        return 'Arithmetic.Integer.Add'
    if 'integer-subtract' in impl or ('sub' in impl and 'integer' in impl):
        if 'widening' in impl:
            return 'Arithmetic.Integer.WideningSub'
        return 'Arithmetic.Integer.Sub'
    if 'add-and-subtract' in impl:
        if 'widening' in impl:
            if 'float' in impl:
                return 'Arithmetic.Float.WideningAddSub'
            return 'Arithmetic.Integer.WideningAddSub'
        if 'float' in impl:
            return 'Arithmetic.Float.AddSub'
        if 'bfloat' in impl:
            return 'Arithmetic.BFloat16.AddSub'
        return 'Arithmetic.Integer.AddSub'
    if 'multiply-add' in impl or 'multiply-accumulate' in impl:
        if 'widening' in impl:
            if 'float' in impl:
                return 'Arithmetic.Float.WideningFMA'
            return 'Arithmetic.Integer.WideningMulAdd'
        if 'float' in impl:
            return 'Arithmetic.Float.FMA'
        return 'Arithmetic.Integer.MulAdd'
    if 'multiply' in impl or 'mul' in impl:
        if 'widening' in impl:
            if 'float' in impl:
                return 'Arithmetic.Float.WideningMul'
            return 'Arithmetic.Integer.WideningMul'
        if 'float' in impl:
            return 'Arithmetic.Float.Mul'
        if 'bfloat' in impl:
            return 'Arithmetic.BFloat16.Mul'
        return 'Arithmetic.Integer.Mul'
    if 'divide' in impl or 'div' in impl:
        if 'float' in impl:
            return 'Arithmetic.Float.Div'
        return 'Arithmetic.Integer.Div'
    if 'minmax' in impl or 'min' in impl or 'max' in impl:
        if 'float' in impl or 'bfloat' in impl:
            return 'Arithmetic.Float.MinMax'
        return 'Arithmetic.Integer.MinMax'
    if 'neg' in impl or 'negate' in impl:
        if 'float' in impl or 'bfloat' in impl:
            return 'Arithmetic.Float.Neg'
        return 'Arithmetic.Integer.Neg'
    if 'abs' in impl:
        if 'float' in impl or 'bfloat' in impl:
            return 'Arithmetic.Float.Abs'
        return 'Arithmetic.Integer.Abs'
    if 'abd' in impl or 'absolute-difference' in impl:
        if 'widening' in impl:
            return 'Arithmetic.Integer.WideningAbsDiff'
        return 'Arithmetic.Integer.AbsDiff'
    if 'carry' in impl or 'borrow' in impl:
        return 'Arithmetic.Integer.CarryBorrow'
    if 'sign-injection' in impl:
        return 'Arithmetic.Float.SignInjection'
    if 'sqrt' in impl or 'square-root' in impl:
        return 'Arithmetic.Float.Sqrt'
    if 'reciprocal' in impl and 'square' not in impl:
        return 'Arithmetic.Float.Reciprocal'
    if 'reciprocal-square' in impl or 'rsqrt' in impl:
        return 'Arithmetic.Float.ReciprocalSqrt'
    if 'classify' in impl:
        return 'Arithmetic.Float.Classify'
    if 'fma' in impl or 'fused-multiply' in impl:
        if 'widening' in impl:
            return 'Arithmetic.Float.WideningFMA'
        return 'Arithmetic.Float.FMA'
    
    # Floating-point specific
    if 'float' in impl:
        if 'add' in impl or 'sub' in impl:
            if 'widening' in impl:
                return 'Arithmetic.Float.WideningAddSub'
            return 'Arithmetic.Float.AddSub'
        if 'mul' in impl:
            if 'widening' in impl:
                return 'Arithmetic.Float.WideningMul'
            return 'Arithmetic.Float.Mul'
        if 'div' in impl:
            return 'Arithmetic.Float.Div'
        return 'Arithmetic.Float.General'
    
    # BFloat16
    if 'bfloat' in impl or 'bf16' in impl:
        if 'add' in impl or 'sub' in impl:
            return 'Arithmetic.BFloat16.AddSub'
        if 'mul' in impl:
            return 'Arithmetic.BFloat16.Mul'
        if 'fma' in impl or 'multiply-accumulate' in impl:
            return 'Arithmetic.BFloat16.FMA'
        return 'Arithmetic.BFloat16.General'
    
    # Narrowing shift
    if 'narrowing' in impl:
        return 'Arithmetic.FixedPoint.NarrowingShift'
    
    # Memory - mask load/store
    if 'unit-stride' in impl and ('vlm' in n or 'vsm' in n):
        return 'Memory.Mask'
    
    # Integer widening (sign/zero extension)
    if 'integer-widening' in impl or ('vwcvt' in n):
        return 'Conversion.Integer.Widen'
    
    # Widening shift
    if 'vwsll' in n:
        return 'Bitwise.WideningShiftLeft'
    
    # Fallback: try to classify by name
    if '_vadd_' in n or '_vsub_' in n:
        return 'Arithmetic.Integer.AddSub'
    if '_vmul_' in n:
        return 'Arithmetic.Integer.Mul'
    if '_vfadd_' in n or '_vfsub_' in n:
        return 'Arithmetic.Float.AddSub'
    if '_vfmul_' in n:
        return 'Arithmetic.Float.Mul'
    
    return 'Unclassified'


def classify_computation_pattern(impl_desc: str, name: str, functional_domain: str) -> str:
    """Determine the computation pattern (data flow) of an intrinsic."""
    impl = impl_desc.lower() if impl_desc else ''
    fd = functional_domain
    
    # Memory
    if fd.startswith('Memory'):
        if 'Load' in fd or 'load' in impl:
            return 'memory-load'
        return 'memory-store'
    
    # Reduction
    if fd.startswith('Reduction') or 'reduction' in impl:
        return 'reduction'
    
    # Permutation
    if fd.startswith('Permutation'):
        return 'permutation'
    
    # Conversion
    if fd.startswith('Conversion'):
        if 'Widen' in fd:
            return 'widening'
        if 'Narrow' in fd:
            return 'narrowing'
        return 'conversion'
    
    # Config
    if fd.startswith('Config'):
        return 'config'
    
    # Utility - varies
    if fd.startswith('Utility'):
        if 'Merge' in fd:
            return 'element-wise'  # merge is element-wise with mask
        if 'ScalarMove' in fd:
            return 'scalar-move'
        if 'Move' in fd:
            return 'element-wise-unary'
        if 'Creation' in fd or 'Initialization' in fd:
            return 'creation'
        return 'utility'
    
    # Mask operations
    if fd.startswith('Mask'):
        if 'Logical' in fd:
            return 'element-wise'
        return 'mask-operation'
    
    # Comparison
    if fd.startswith('Compare'):
        return 'comparison'
    
    # DotProduct
    if fd.startswith('DotProduct'):
        return 'dot-product'
    
    # Crypto
    if fd.startswith('Crypto'):
        return 'element-wise'
    
    # Arithmetic - check operand form (must be at the end before type suffix)
    # Use the already-extracted operand_form for accuracy
    op_form = extract_operand_form(name)
    if op_form in ('vx', 'vf', 'vi'):
        # Scalar-vector operation
        if 'acc' in name or 'madd' in name or 'msac' in name or 'msub' in name:
            return 'accumulation'
        return 'scalar-broadcast'
    
    if op_form in ('vv', 'vs'):
        if 'acc' in name or 'madd' in name or 'msac' in name or 'msub' in name:
            return 'accumulation'
        # Check if unary
        if fd.endswith(('.Neg', '.Abs', '.Sqrt', '.Reciprocal', '.ReciprocalSqrt', '.Classify')):
            return 'element-wise-unary'
        if 'NOT' in fd or 'ByteReverse' in fd or 'BitReverse' in fd:
            return 'element-wise-unary'
        if 'CountLeading' in fd:
            return 'element-wise-unary'
        return 'element-wise'
    
    # Widening operations
    if 'Widening' in fd or 'widen' in impl:
        return 'widening'
    if 'Narrowing' in fd or 'narrow' in impl:
        return 'narrowing'
    
    # Unary operations
    if fd.endswith(('.Neg', '.Abs', '.Sqrt', '.Reciprocal', '.ReciprocalSqrt', '.NOT')):
        return 'element-wise-unary'
    
    # Default for arithmetic
    if fd.startswith('Arithmetic') or fd.startswith('Bitwise'):
        if 'Widening' in fd:
            return 'widening'
        return 'element-wise'
    
    return 'element-wise'


def generate_keywords(name: str, impl_desc: str, c0: str, d0: str, functional_domain: str) -> list:
    """Generate searchable keywords for an intrinsic."""
    keywords = set()
    
    # From name: extract operation part
    op_part = name.replace('__riscv_', '')
    keywords.add(op_part)
    
    # From functional domain: add leaf and parent
    parts = functional_domain.split('.')
    for p in parts:
        keywords.add(p.lower())
    
    # Common Chinese/English mappings - only match on operation part of name
    op_name = name.replace('__riscv_', '').split('_')[0] if '_' in name else name
    kw_map = {
        'add': ['加法', 'plus', '相加'],
        'sub': ['减法', 'minus', '相减'],
        'mul': ['乘法', 'multiply', '相乘'],
        'div': ['除法', 'divide', '相除'],
        'min': ['最小值', 'minimum'],
        'max': ['最大值', 'maximum'],
        'load': ['加载', '读取', 'read'],
        'store': ['存储', '写入', 'write'],
        'shift': ['移位', 'shift'],
        'compare': ['比较', 'comparison'],
        'reduce': ['归约', 'fold'],
        'sum': ['求和', '累加'],
        'convert': ['转换', 'cast'],
        'merge': ['合并', 'select'],
        'slide': ['滑动', 'shift elements'],
        'gather': ['聚集', 'indexed read'],
        'scatter': ['分散', 'indexed write'],
        'mask': ['掩码', 'predicate'],
        'sqrt': ['平方根', 'square root'],
        'abs': ['绝对值', 'absolute'],
        'neg': ['取反', 'negate'],
    }
    
    name_lower = name.lower()
    for key, synonyms in kw_map.items():
        if key in name_lower:
            keywords.update(synonyms)
    
    # From d0
    if d0:
        # Extract key words from description
        for word in d0.replace('-', ' ').split():
            if len(word) > 3 and word[0].isupper():
                keywords.add(word.lower())
    
    return sorted(keywords)


def build_signature(item: dict) -> str:
    """Build a C function signature string from an intrinsic entry."""
    ret_type = item.get('ret', {}).get('type', 'void')
    name = item['name']
    args = []
    for arg in item.get('args', []):
        args.append(f"{arg['type']} {arg['name']}")
    return f"{ret_type} {name}({', '.join(args)})"


def main():
    if not INPUT_FILE.exists():
        print(f"Error: Input file not found: {INPUT_FILE}")
        print("Run 'make download-riscv' first to fetch the data.")
        sys.exit(1)
    
    print(f"Reading {INPUT_FILE}...")
    with open(INPUT_FILE, 'r') as f:
        data = json.load(f)
    print(f"  Total entries: {len(data)}")
    
    # Group by base name
    groups = defaultdict(list)
    for item in data:
        base = strip_type_suffix(item['name'])
        groups[base].append(item)
    
    print(f"  Unique base intrinsics: {len(groups)}")
    
    # Build index
    index = []
    for base_name, items in sorted(groups.items()):
        representative = items[0]  # Use first variant as representative
        
        impl_desc = representative.get('implDesc', '')
        c0 = representative.get('c0', '')
        d0 = representative.get('d0', '')
        
        functional_domain = classify_functional_domain(impl_desc, base_name, c0)
        computation_pattern = classify_computation_pattern(impl_desc, base_name, functional_domain)
        operand_form = extract_operand_form(base_name)
        data_types = extract_data_types(items)
        extensions = extract_extensions(representative, base_name)
        keywords = generate_keywords(base_name, impl_desc, c0, d0, functional_domain)
        
        # Collect policies from all items
        policies = set()
        for item in items:
            for policy in item.get('policies', []):
                policies.add(policy.get('s', ''))
        policies = sorted(p for p in policies if p)
        
        entry = {
            "name": base_name,
            "functional_domain": functional_domain,
            "computation_pattern": computation_pattern,
            "implDesc": impl_desc,
            "desc": d0,
            "signature_example": build_signature(representative),
            "operand_form": operand_form,
            "extensions": extensions,
            "data_types": data_types,
            "policies": policies,
            "keywords": keywords,
        }
        index.append(entry)
    
    # Write output
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(index, f, indent=2, ensure_ascii=False)
    
    print(f"\nOutput written to: {OUTPUT_FILE}")
    print(f"  Total base intrinsics indexed: {len(index)}")
    
    # Print statistics
    domains = defaultdict(int)
    patterns = defaultdict(int)
    for entry in index:
        top_domain = entry['functional_domain'].split('.')[0]
        domains[top_domain] += 1
        patterns[entry['computation_pattern']] += 1
    
    print("\n  Functional domain distribution:")
    for d, c in sorted(domains.items(), key=lambda x: -x[1]):
        print(f"    {d}: {c}")
    
    print("\n  Computation pattern distribution:")
    for p, c in sorted(patterns.items(), key=lambda x: -x[1]):
        print(f"    {p}: {c}")


if __name__ == '__main__':
    main()
