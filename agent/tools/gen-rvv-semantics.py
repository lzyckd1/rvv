#!/usr/bin/env python3
"""
gen-rvv-semantics.py - Generate semantic reference data for RVV intrinsic groups.

Reads: data/rvv-intrinsics-v12.json
Outputs: agent/data/rvv-semantics.json

For each implDesc group, generates:
- pseudocode: simplified C-like semantics
- asm_instruction: corresponding RISC-V assembly mnemonic
- spec_ref: specification section reference
- constraints: operand constraints (immediate ranges, etc.)
"""

import json
import re
import sys
from pathlib import Path
from collections import defaultdict

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
INPUT_FILE = PROJECT_ROOT / "data" / "rvv-intrinsics-v12.json"
OUTPUT_FILE = PROJECT_ROOT / "agent" / "data" / "rvv-semantics.json"

# Assembly instruction mapping: intrinsic name pattern -> asm mnemonic
ASM_MAP = [
    # Loads/Stores
    (r'vle(\d+)_v', r'vle\1.v'),
    (r'vse(\d+)_v', r'vse\1.v'),
    (r'vlse(\d+)_v', r'vlse\1.v'),
    (r'vsse(\d+)_v', r'vsse\1.v'),
    (r'vluxei(\d+)_v', r'vluxei\1.v'),
    (r'vloxei(\d+)_v', r'vloxei\1.v'),
    (r'vsuxei(\d+)_v', r'vsuxei\1.v'),
    (r'vsoxei(\d+)_v', r'vsoxei\1.v'),
    (r'vle(\d+)ff_v', r'vle\1ff.v'),
    (r'vlm_v', r'vlm.v'),
    (r'vsm_v', r'vsm.v'),
    (r'vlseg(\d+)e(\d+)_v', r'vlseg\1e\2.v'),
    (r'vsseg(\d+)e(\d+)_v', r'vsseg\1e\2.v'),
    # Integer arithmetic
    (r'vadd_vv', 'vadd.vv'), (r'vadd_vx', 'vadd.vx'),
    (r'vsub_vv', 'vsub.vv'), (r'vsub_vx', 'vsub.vx'),
    (r'vrsub_vx', 'vrsub.vx'),
    (r'vwadd_vv', 'vwadd.vv'), (r'vwadd_vx', 'vwadd.vx'),
    (r'vwaddu_vv', 'vwaddu.vv'), (r'vwaddu_vx', 'vwaddu.vx'),
    (r'vwsub_vv', 'vwsub.vv'), (r'vwsub_vx', 'vwsub.vx'),
    (r'vwsubu_vv', 'vwsubu.vv'), (r'vwsubu_vx', 'vwsubu.vx'),
    (r'vmul_vv', 'vmul.vv'), (r'vmul_vx', 'vmul.vx'),
    (r'vmulh_vv', 'vmulh.vv'), (r'vmulhu_vv', 'vmulhu.vv'),
    (r'vmulhsu_vv', 'vmulhsu.vv'),
    (r'vwmul_vv', 'vwmul.vv'), (r'vwmulu_vv', 'vwmulu.vv'),
    (r'vwmulsu_vv', 'vwmulsu.vv'),
    (r'vdiv_vv', 'vdiv.vv'), (r'vdivu_vv', 'vdivu.vv'),
    (r'vrem_vv', 'vrem.vv'), (r'vremu_vv', 'vremu.vv'),
    (r'vmacc_vv', 'vmacc.vv'), (r'vmacc_vx', 'vmacc.vx'),
    (r'vnmsac_vv', 'vnmsac.vv'), (r'vmadd_vv', 'vmadd.vv'),
    (r'vnmsub_vv', 'vnmsub.vv'),
    (r'vmerge_vvm', 'vmerge.vvm'), (r'vmerge_vxm', 'vmerge.vxm'),
    (r'vmv_v_v', 'vmv.v.v'), (r'vmv_v_x', 'vmv.v.x'), (r'vmv_v_i', 'vmv.v.i'),
    # Comparison
    (r'vmseq_vv', 'vmseq.vv'), (r'vmseq_vx', 'vmseq.vx'),
    (r'vmsne_vv', 'vmsne.vv'), (r'vmsne_vx', 'vmsne.vx'),
    (r'vmslt_vv', 'vmslt.vv'), (r'vmsltu_vv', 'vmsltu.vv'),
    (r'vmsle_vv', 'vmsle.vv'), (r'vmsleu_vv', 'vmsleu.vv'),
    (r'vmsgt_vv', 'vmsgt.vv'), (r'vmsgtu_vv', 'vmsgtu.vv'),
    # Bitwise
    (r'vand_vv', 'vand.vv'), (r'vand_vx', 'vand.vx'),
    (r'vor_vv', 'vor.vv'), (r'vor_vx', 'vor.vx'),
    (r'vxor_vv', 'vxor.vv'), (r'vxor_vx', 'vxor.vx'),
    (r'vnot_v', 'vnot.v'),
    (r'vsll_vv', 'vsll.vv'), (r'vsll_vx', 'vsll.vx'),
    (r'vsrl_vv', 'vsrl.vv'), (r'vsrl_vx', 'vsrl.vx'),
    (r'vsra_vv', 'vsra.vv'), (r'vsra_vx', 'vsra.vx'),
    # Float arithmetic
    (r'vfadd_vv', 'vfadd.vv'), (r'vfadd_vf', 'vfadd.vf'),
    (r'vfsub_vv', 'vfsub.vv'), (r'vfsub_vf', 'vfsub.vf'),
    (r'vfmul_vv', 'vfmul.vv'), (r'vfmul_vf', 'vfmul.vf'),
    (r'vfdiv_vv', 'vfdiv.vv'), (r'vfdiv_vf', 'vfdiv.vf'),
    (r'vfmacc_vv', 'vfmacc.vv'), (r'vfmacc_vf', 'vfmacc.vf'),
    (r'vfnmacc_vv', 'vfnmacc.vv'), (r'vfmsac_vv', 'vfmsac.vv'),
    (r'vfmadd_vv', 'vfmadd.vv'), (r'vfmsub_vv', 'vfmsub.vv'),
    (r'vfmin_vv', 'vfmin.vv'), (r'vfmax_vv', 'vfmax.vv'),
    (r'vfsqrt_v', 'vfsqrt.v'),
    (r'vfsgnj_vv', 'vfsgnj.vv'), (r'vfsgnjn_vv', 'vfsgnjn.vv'),
    (r'vfmerge_vfm', 'vfmerge.vfm'),
    (r'vfmv_v_f', 'vfmv.v.f'),
    # Reduction
    (r'vredsum_vs', 'vredsum.vs'),
    (r'vredmax_vs', 'vredmax.vs'), (r'vredmaxu_vs', 'vredmaxu.vs'),
    (r'vredmin_vs', 'vredmin.vs'), (r'vredminu_vs', 'vredminu.vs'),
    (r'vredand_vs', 'vredand.vs'), (r'vredor_vs', 'vredor.vs'),
    (r'vredxor_vs', 'vredxor.vs'),
    (r'vfredosum_vs', 'vfredosum.vs'), (r'vfredusum_vs', 'vfredusum.vs'),
    (r'vfredmax_vs', 'vfredmax.vs'), (r'vfredmin_vs', 'vfredmin.vs'),
    # Permutation
    (r'vslideup_vx', 'vslideup.vx'), (r'vslideup_vi', 'vslideup.vi'),
    (r'vslidedown_vx', 'vslidedown.vx'), (r'vslidedown_vi', 'vslidedown.vi'),
    (r'vslide1up_vx', 'vslide1up.vx'), (r'vslide1down_vx', 'vslide1down.vx'),
    (r'vrgather_vv', 'vrgather.vv'), (r'vrgather_vi', 'vrgather.vi'),
    (r'vrgatherei16_vv', 'vrgatherei16.vv'),
    (r'vcompress_vm', 'vcompress.vm'),
    # Mask
    (r'vmand_mm', 'vmand.mm'), (r'vmor_mm', 'vmor.mm'),
    (r'vmxor_mm', 'vmxor.mm'),
    (r'vfirst_m', 'vfirst.m'), (r'vcpop_m', 'vcpop.m'),
    (r'vmsbf_m', 'vmsbf.m'), (r'vmsif_m', 'vmsif.m'), (r'vmsof_m', 'vmsof.m'),
    (r'viota_m', 'viota.m'), (r'vid_v', 'vid.v'),
    # Conversion
    (r'vfcvt_f_x_v', 'vfcvt.f.x.v'), (r'vfcvt_x_f_v', 'vfcvt.x.f.v'),
    (r'vfwcvt_f_f_v', 'vfwcvt.f.f.v'), (r'vfncvt_f_f_w', 'vfncvt.f.f.w'),
    (r'vreinterpret_v', '(no instruction - compiler hint)'),
    # Fixed-point
    (r'vsadd_vv', 'vsadd.vv'), (r'vsaddu_vv', 'vsaddu.vv'),
    (r'vssub_vv', 'vssub.vv'), (r'vssubu_vv', 'vssubu.vv'),
    (r'vaadd_vv', 'vaadd.vv'), (r'vasub_vv', 'vasub.vv'),
    (r'vsmul_vv', 'vsmul.vv'),
    (r'vnsrl_wv', 'vnsrl.wv'), (r'vnsra_wv', 'vnsra.wv'),
    (r'vnclipu_wv', 'vnclipu.wv'), (r'vnclip_wv', 'vnclip.wv'),
    # Config
    (r'vsetvl', 'vsetvl/vsetvli/vsetivli'),
]

# Pseudocode generation based on operation name patterns
PSEUDOCODE_MAP = [
    # Memory
    (r'vle\d+_v', 'for (i = 0; i < vl; i++) res[i] = base[i];'),
    (r'vse\d+_v', 'for (i = 0; i < vl; i++) base[i] = value[i];'),
    (r'vlse\d+_v', 'for (i = 0; i < vl; i++) res[i] = *(T*)((char*)base + i*stride);'),
    (r'vsse\d+_v', 'for (i = 0; i < vl; i++) *(T*)((char*)base + i*stride) = value[i];'),
    (r'vluxei\d+_v', 'for (i = 0; i < vl; i++) res[i] = *(T*)((char*)base + bindex[i]);'),
    (r'vsuxei\d+_v', 'for (i = 0; i < vl; i++) *(T*)((char*)base + bindex[i]) = value[i];'),
    (r'vle\d+ff_v', 'new_vl = impl_chosen; for (i = 0; i < new_vl; i++) res[i] = base[i];'),
    # Integer add/sub
    (r'vadd_v', 'for (i = 0; i < vl; i++) res[i] = op1[i] + op2[i];'),
    (r'vsub_v', 'for (i = 0; i < vl; i++) res[i] = op1[i] - op2[i];'),
    (r'vrsub_v', 'for (i = 0; i < vl; i++) res[i] = scalar - op1[i];'),
    (r'vwadd', 'for (i = 0; i < vl; i++) res[i] = (wider_t)op1[i] + (wider_t)op2[i];'),
    (r'vwsub', 'for (i = 0; i < vl; i++) res[i] = (wider_t)op1[i] - (wider_t)op2[i];'),
    # Integer mul
    (r'vmul_v', 'for (i = 0; i < vl; i++) res[i] = (op1[i] * op2[i])[lo];'),
    (r'vmulh', 'for (i = 0; i < vl; i++) res[i] = (op1[i] * op2[i])[hi];'),
    (r'vwmul', 'for (i = 0; i < vl; i++) res[i] = (wider_t)op1[i] * (wider_t)op2[i];'),
    (r'vmacc_v', 'for (i = 0; i < vl; i++) res[i] = (vs1 * vs2[i]) + vd[i];'),
    (r'vnmsac_v', 'for (i = 0; i < vl; i++) res[i] = -(vs1 * vs2[i]) + vd[i];'),
    (r'vmadd_v', 'for (i = 0; i < vl; i++) res[i] = (vd[i] * vs1) + vs2[i];'),
    (r'vnmsub_v', 'for (i = 0; i < vl; i++) res[i] = -(vd[i] * vs1) + vs2[i];'),
    # Integer div
    (r'vdiv_v', 'for (i = 0; i < vl; i++) res[i] = op1[i] / op2[i];'),
    (r'vdivu_v', 'for (i = 0; i < vl; i++) res[i] = op1[i] / op2[i]; // unsigned'),
    (r'vrem_v', 'for (i = 0; i < vl; i++) res[i] = op1[i] % op2[i];'),
    (r'vremu_v', 'for (i = 0; i < vl; i++) res[i] = op1[i] % op2[i]; // unsigned'),
    # Min/Max
    (r'vmin_v', 'for (i = 0; i < vl; i++) res[i] = min(op1[i], op2[i]);'),
    (r'vmax_v', 'for (i = 0; i < vl; i++) res[i] = max(op1[i], op2[i]);'),
    # Merge/Move
    (r'vmerge_v', 'for (i = 0; i < vl; i++) res[i] = mask[i] ? op2[i] : op1[i];'),
    (r'vmv_v_v', 'for (i = 0; i < vl; i++) res[i] = src[i];'),
    (r'vmv_v_x', 'for (i = 0; i < vl; i++) res[i] = scalar;'),
    (r'vmv_v_i', 'for (i = 0; i < vl; i++) res[i] = imm;'),
    # Comparison
    (r'vmseq_v', 'for (i = 0; i < vl; i++) mask[i] = (op1[i] == op2[i]);'),
    (r'vmsne_v', 'for (i = 0; i < vl; i++) mask[i] = (op1[i] != op2[i]);'),
    (r'vmslt_v', 'for (i = 0; i < vl; i++) mask[i] = (op1[i] < op2[i]);'),
    (r'vmsle_v', 'for (i = 0; i < vl; i++) mask[i] = (op1[i] <= op2[i]);'),
    (r'vmsgt_v', 'for (i = 0; i < vl; i++) mask[i] = (op1[i] > op2[i]);'),
    (r'vmsge_v', 'for (i = 0; i < vl; i++) mask[i] = (op1[i] >= op2[i]);'),
    # Bitwise
    (r'vand_v', 'for (i = 0; i < vl; i++) res[i] = op1[i] & op2[i];'),
    (r'vor_v', 'for (i = 0; i < vl; i++) res[i] = op1[i] | op2[i];'),
    (r'vxor_v', 'for (i = 0; i < vl; i++) res[i] = op1[i] ^ op2[i];'),
    (r'vnot_v', 'for (i = 0; i < vl; i++) res[i] = ~op1[i];'),
    (r'vsll_v', 'for (i = 0; i < vl; i++) res[i] = op1[i] << shift;'),
    (r'vsrl_v', 'for (i = 0; i < vl; i++) res[i] = op1[i] >> shift; // logical'),
    (r'vsra_v', 'for (i = 0; i < vl; i++) res[i] = op1[i] >> shift; // arithmetic'),
    # Float arithmetic
    (r'vfadd_v', 'for (i = 0; i < vl; i++) res[i] = op1[i] + op2[i]; // FP'),
    (r'vfsub_v', 'for (i = 0; i < vl; i++) res[i] = op1[i] - op2[i]; // FP'),
    (r'vfmul_v', 'for (i = 0; i < vl; i++) res[i] = op1[i] * op2[i]; // FP'),
    (r'vfdiv_v', 'for (i = 0; i < vl; i++) res[i] = op1[i] / op2[i]; // FP'),
    (r'vfmacc_v', 'for (i = 0; i < vl; i++) res[i] = fma(vs1, vs2[i], vd[i]); // fused'),
    (r'vfnmacc_v', 'for (i = 0; i < vl; i++) res[i] = -fma(vs1, vs2[i], vd[i]);'),
    (r'vfmsac_v', 'for (i = 0; i < vl; i++) res[i] = fma(vs1, vs2[i], -vd[i]);'),
    (r'vfmadd_v', 'for (i = 0; i < vl; i++) res[i] = fma(vd[i], vs1, vs2[i]);'),
    (r'vfmin_v', 'for (i = 0; i < vl; i++) res[i] = fmin(op1[i], op2[i]);'),
    (r'vfmax_v', 'for (i = 0; i < vl; i++) res[i] = fmax(op1[i], op2[i]);'),
    (r'vfsqrt_v', 'for (i = 0; i < vl; i++) res[i] = sqrt(op1[i]);'),
    (r'vfrec7_v', 'for (i = 0; i < vl; i++) res[i] ~= 1.0 / op1[i]; // 7-bit estimate'),
    (r'vfrsqrt7_v', 'for (i = 0; i < vl; i++) res[i] ~= 1.0 / sqrt(op1[i]);'),
    (r'vfsgnj_v', 'for (i = 0; i < vl; i++) res[i] = copysign(op1[i], op2[i]);'),
    (r'vfmerge_v', 'for (i = 0; i < vl; i++) res[i] = mask[i] ? scalar : op1[i];'),
    (r'vfmv_v_f', 'for (i = 0; i < vl; i++) res[i] = scalar;'),
    # Float compare
    (r'vmfeq_v', 'for (i = 0; i < vl; i++) mask[i] = (op1[i] == op2[i]); // FP'),
    (r'vmfne_v', 'for (i = 0; i < vl; i++) mask[i] = (op1[i] != op2[i]); // FP'),
    (r'vmflt_v', 'for (i = 0; i < vl; i++) mask[i] = (op1[i] < op2[i]); // FP'),
    (r'vmfle_v', 'for (i = 0; i < vl; i++) mask[i] = (op1[i] <= op2[i]); // FP'),
    (r'vmfgt_v', 'for (i = 0; i < vl; i++) mask[i] = (op1[i] > op2[i]); // FP'),
    (r'vmfge_v', 'for (i = 0; i < vl; i++) mask[i] = (op1[i] >= op2[i]); // FP'),
    # Reduction
    (r'vredsum_vs', 'acc = init; for (i = 0; i < vl; i++) acc += vs2[i]; res[0] = acc;'),
    (r'vredmax_vs', 'acc = init; for (i = 0; i < vl; i++) acc = max(acc, vs2[i]); res[0] = acc;'),
    (r'vredmin_vs', 'acc = init; for (i = 0; i < vl; i++) acc = min(acc, vs2[i]); res[0] = acc;'),
    (r'vredand_vs', 'acc = init; for (i = 0; i < vl; i++) acc &= vs2[i]; res[0] = acc;'),
    (r'vredor_vs', 'acc = init; for (i = 0; i < vl; i++) acc |= vs2[i]; res[0] = acc;'),
    (r'vredxor_vs', 'acc = init; for (i = 0; i < vl; i++) acc ^= vs2[i]; res[0] = acc;'),
    (r'vfredosum_vs', 'acc = init; for (i = 0; i < vl; i++) acc += vs2[i]; res[0] = acc; // ordered FP'),
    (r'vfredusum_vs', 'acc = init; /* unordered */ for (i = 0; i < vl; i++) acc += vs2[i]; res[0] = acc;'),
    # Permutation
    (r'vslideup_v', 'for (i = offset; i < vl; i++) res[i] = src[i - offset];'),
    (r'vslidedown_v', 'for (i = 0; i < vl-offset; i++) res[i] = src[i + offset];'),
    (r'vslide1up_v', 'res[0] = scalar; for (i = 1; i < vl; i++) res[i] = src[i-1];'),
    (r'vslide1down_v', 'for (i = 0; i < vl-1; i++) res[i] = src[i+1]; res[vl-1] = scalar;'),
    (r'vrgather_v', 'for (i = 0; i < vl; i++) res[i] = src[index[i]];'),
    (r'vcompress_vm', 'j = 0; for (i = 0; i < vl; i++) if (mask[i]) res[j++] = src[i];'),
    # Mask operations
    (r'vmand_mm', 'for (i = 0; i < vl; i++) res[i] = vs2[i] & vs1[i]; // mask regs'),
    (r'vmor_mm', 'for (i = 0; i < vl; i++) res[i] = vs2[i] | vs1[i];'),
    (r'vmxor_mm', 'for (i = 0; i < vl; i++) res[i] = vs2[i] ^ vs1[i];'),
    (r'vfirst_m', 'res = -1; for (i = 0; i < vl; i++) if (vs2[i]) { res = i; break; }'),
    (r'vcpop_m', 'res = 0; for (i = 0; i < vl; i++) res += vs2[i];'),
    (r'vmsbf_m', 'found=0; for (i=0; i<vl; i++) { res[i] = !found && !vs2[i]; if(vs2[i]) found=1; }'),
    (r'vmsif_m', 'found=0; for (i=0; i<vl; i++) { res[i] = !found; if(vs2[i]) found=1; }'),
    (r'vmsof_m', 'found=0; for (i=0; i<vl; i++) { res[i] = !found && vs2[i]; if(vs2[i]) found=1; }'),
    (r'viota_m', 'acc = 0; for (i = 0; i < vl; i++) { res[i] = acc; acc += mask[i]; }'),
    (r'vid_v', 'for (i = 0; i < vl; i++) res[i] = i;'),
    # Conversion
    (r'vfcvt_f_x_v', 'for (i = 0; i < vl; i++) res[i] = (float)op1[i];'),
    (r'vfcvt_x_f_v', 'for (i = 0; i < vl; i++) res[i] = (int)round(op1[i]);'),
    (r'vfwcvt_f_f_v', 'for (i = 0; i < vl; i++) res[i] = (wider_float)op1[i];'),
    (r'vfncvt_f_f_w', 'for (i = 0; i < vl; i++) res[i] = (narrower_float)op1[i];'),
    (r'vwcvt_x_x_v', 'for (i = 0; i < vl; i++) res[i] = (wider_int)op1[i]; // sign extend'),
    (r'vwcvtu_x_x_v', 'for (i = 0; i < vl; i++) res[i] = (wider_uint)op1[i]; // zero extend'),
    (r'vncvt_x_x_w', 'for (i = 0; i < vl; i++) res[i] = (narrower_int)op1[i];'),
    (r'vreinterpret_v', '// no-op: reinterpret bits as different type'),
    # Fixed-point
    (r'vsadd_v', 'for (i = 0; i < vl; i++) res[i] = clamp(op1[i] + op2[i], MIN, MAX);'),
    (r'vssub_v', 'for (i = 0; i < vl; i++) res[i] = clamp(op1[i] - op2[i], MIN, MAX);'),
    (r'vaadd_v', 'for (i = 0; i < vl; i++) res[i] = (op1[i] + op2[i] + 1) >> 1;'),
    (r'vasub_v', 'for (i = 0; i < vl; i++) res[i] = (op1[i] - op2[i] + 1) >> 1;'),
    (r'vsmul_v', 'for (i = 0; i < vl; i++) res[i] = (op1[i] * op2[i]) >> (SEW-1); // Q-format'),
    (r'vnsrl_w', 'for (i = 0; i < vl; i++) res[i] = (narrow)(op1[i] >> shift);'),
    (r'vnsra_w', 'for (i = 0; i < vl; i++) res[i] = (narrow)(op1[i] >> shift); // arithmetic'),
    (r'vnclip', 'for (i = 0; i < vl; i++) res[i] = clamp(round_shift(op1[i], shift), MIN, MAX);'),
    # Widening float
    (r'vfwadd_v', 'for (i = 0; i < vl; i++) res[i] = (wider)op1[i] + (wider)op2[i]; // FP'),
    (r'vfwsub_v', 'for (i = 0; i < vl; i++) res[i] = (wider)op1[i] - (wider)op2[i]; // FP'),
    (r'vfwmul_v', 'for (i = 0; i < vl; i++) res[i] = (wider)op1[i] * (wider)op2[i]; // FP'),
    (r'vfwmacc_v', 'for (i = 0; i < vl; i++) res[i] = fma((wider)vs1, (wider)vs2[i], vd[i]);'),
    # Scalar move
    (r'vmv_x_s', 'res = vs2[0]; // extract element 0 to scalar'),
    (r'vmv_s_x', 'res[0] = rs1; // insert scalar to element 0'),
    (r'vfmv_f_s', 'res = vs2[0]; // FP extract'),
    (r'vfmv_s_f', 'res[0] = fs1; // FP insert'),
    # Config
    (r'vsetvl', 'vl = min(avl, VLMAX); set_vtype(sew, lmul); return vl;'),
]

# Spec reference mapping
SPEC_REF_MAP = {
    'vector-unit-stride-load': '_vector_unit_stride_instructions',
    'vector-unit-stride-store': '_vector_unit_stride_instructions',
    'vector-unit-stride': '_vector_unit_stride_instructions',
    'vector-strided-load': '_vector_strided_instructions',
    'vector-strided-store': '_vector_strided_instructions',
    'vector-indexed-load': '_vector_indexed_instructions',
    'vector-indexed-store': '_vector_indexed_instructions',
    'unit-stride-fault-only-first-loads': '_unit_stride_fault_only_first_loads',
    'vector-single-width-integer-add-and-subtract': '_vector_single_width_integer_add_and_subtract',
    'vector-widening-integer-add-subtract': '_vector_widening_integer_addsubtract',
    'vector-single-width-integer-multiply': '_vector_single_width_integer_multiply_instructions',
    'vector-widening-integer-multiply': '_vector_widening_integer_multiply_instructions',
    'vector-single-width-integer-multiply-add': '_vector_single_width_integer_multiply_add_instructions',
    'vector-widening-integer-multiply-add': '_vector_widening_integer_multiply_add_instructions',
    'vector-integer-divide': '_vector_integer_divide_instructions',
    'vector-integer-minmax': '_vector_integer_minmax_instructions',
    'vector-integer-comparison': '_vector_integer_compare_instructions',
    'vector-bitwise-binary-logical': '_vector_bitwise_logical_instructions',
    'vector-bitwise-unary-logical': '_vector_bitwise_logical_instructions',
    'vector-single-width-bit-shift': '_vector_single_width_bit_shift_instructions',
    'vector-single-width-floating-point-add-subtract': '_vector_single_width_floating_point_addsubtract_instructions',
    'vector-widening-floating-point-add-subtract': '_vector_widening_floating_point_addsubtract_instructions',
    'vector-single-width-floating-point-multiply-divide': '_vector_single_width_floating_point_multiplydivide_instructions',
    'vector-widening-floating-point-multiply': '_vector_widening_floating_point_multiply',
    'vector-single-width-floating-point-fused-multiply-add': '_vector_single_width_floating_point_fused_multiply_add_instructions',
    'vector-widening-floating-point-fused-multiply-add': '_vector_widening_floating_point_fused_multiply_add_instructions',
    'vector-floating-point-minmax': '_vector_floating_point_minmax_instructions',
    'vector-floating-point-compare': '_vector_floating_point_compare_instructions',
    'vector-floating-point-square-root': '_vector_floating_point_square_root_instruction',
    'vector-single-width-integer-reduction': '_vector_single_width_integer_reduction_instructions',
    'vector-widening-integer-reduction': '_vector_widening_integer_reduction_instructions',
    'vector-single-width-floating-point-reduction': '_vector_single_width_floating_point_reduction_instructions',
    'vector-widening-floating-point-reduction': '_vector_widening_floating_point_reduction_instructions',
    'vector-slideup': '_vector_slide_instructions',
    'vector-slidedown': '_vector_slide_instructions',
    'vector-slide1up-and-slide1down': '_vector_slide1up_and_vector_slide1down_instructions',
    'vector-register-gather': '_vector_register_gather_instructions',
    'vector-compress': '_vector_compress_instruction',
    'vector-mask-register-logical': '_mask_register_logical_instructions',
    'vfirst-find-first-set-mask-bit': 'vfirst-find-first-set-mask-bit',
    'vector-count-population-in-mask-vcpopm': 'vcpop-vector-count-population-in-mask-vcpopm',
    'vector-creation': '_vector_creation',
    'vector-initialization': '_vector_initialization',
    'integer-scalar-move': '_integer_scalar_move_instructions',
    'vector-integer-merge': '_vector_merge_instruction',
    'vector-integer-move': '_vector_move_instruction',
    'reinterpret-cast-conversion': '_reinterpret_cast_conversion',
    'set-vl-and-vtype': '_configuration_setting_instructions',
}


def get_asm(name: str) -> str:
    """Get assembly instruction for an intrinsic name."""
    base = name.replace('__riscv_', '')
    for pattern, asm in ASM_MAP:
        if re.search(pattern, base):
            return re.sub(pattern, asm, base) if '\\' in asm else asm
    return ''


def get_pseudocode(name: str) -> str:
    """Get pseudocode semantics for an intrinsic name."""
    base = name.replace('__riscv_', '')
    for pattern, code in PSEUDOCODE_MAP:
        if re.search(pattern, base):
            return code
    return ''


def get_spec_ref(impl_desc: str) -> str:
    """Get specification reference for an implDesc."""
    if impl_desc in SPEC_REF_MAP:
        return f"v-spec.html#{SPEC_REF_MAP[impl_desc]}"
    return ''


def main():
    if not INPUT_FILE.exists():
        print(f"Error: Input file not found: {INPUT_FILE}")
        sys.exit(1)

    print(f"Reading {INPUT_FILE}...")
    with open(INPUT_FILE, 'r') as f:
        data = json.load(f)

    # Group by implDesc
    groups = defaultdict(list)
    for item in data:
        impl = item.get('implDesc', '')
        if impl:
            groups[impl].append(item)

    print(f"  Unique implDesc groups: {len(groups)}")

    # Build semantics
    semantics = {}
    for impl_desc, items in sorted(groups.items()):
        representative = items[0]
        name = representative['name']

        asm = get_asm(name)
        pseudocode = get_pseudocode(name)
        spec_ref = get_spec_ref(impl_desc)

        # Collect all base names in this group
        base_names = sorted(set(
            re.sub(r'(_(i|u|bf)\d+m(f?\d+)(x\d+)?|_f\d+(e\d+m\d+)?m(f?\d+)?(x\d+)?|_b\d+)+$', '',
                   it['name'])
            for it in items
        ))

        entry = {
            "implDesc": impl_desc,
            "description": representative.get('d0', ''),
            "category": representative.get('c0', ''),
            "pseudocode": pseudocode,
            "asm_instruction": asm,
            "spec_ref": spec_ref,
            "base_intrinsics": base_names[:20],  # limit for readability
            "variant_count": len(items),
        }
        semantics[impl_desc] = entry

    # Write output
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(semantics, f, indent=2, ensure_ascii=False)

    print(f"\nOutput written to: {OUTPUT_FILE}")
    print(f"  Total semantic entries: {len(semantics)}")

    # Stats
    with_asm = sum(1 for v in semantics.values() if v['asm_instruction'])
    with_pseudo = sum(1 for v in semantics.values() if v['pseudocode'])
    with_spec = sum(1 for v in semantics.values() if v['spec_ref'])
    print(f"  With assembly mapping: {with_asm}/{len(semantics)}")
    print(f"  With pseudocode: {with_pseudo}/{len(semantics)}")
    print(f"  With spec reference: {with_spec}/{len(semantics)}")


if __name__ == '__main__':
    main()
