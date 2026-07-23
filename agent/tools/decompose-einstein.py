#!/usr/bin/env python3
"""
爱因斯坦表达式分解工具 (Einstein Expression Decomposer)

基于 agent/knowledge/einstein-decomposition.md 规范实现。
将爱因斯坦求和表达式拆分为 RVV 基本操作项，并检测融合候选。

用法:
    python3 decompose-einstein.py "Y_i = alpha * X_i + Y_i"
    python3 decompose-einstein.py "s = sum_i(X_i * Y_i)"
    python3 decompose-einstein.py "C_ij = sum_k(A_ik * B_kj)"
    python3 decompose-einstein.py --pretty "Y_i += alpha * X_i"

输出: JSON 格式的拆分结果（terms + fusion_candidates）
"""

import sys
import json
import re
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Tuple
from enum import Enum


# ============================================================
# Token 定义
# ============================================================

class TokenType(Enum):
    VARIABLE = "VARIABLE"       # X_i, A_ik, alpha
    NUMBER = "NUMBER"           # 0, 1, 3.14
    PLUS = "PLUS"              # +
    MINUS = "MINUS"            # -
    MUL = "MUL"                # *
    DIV = "DIV"                # /
    LPAREN = "LPAREN"          # (
    RPAREN = "RPAREN"          # )
    ASSIGN = "ASSIGN"          # =
    PLUS_ASSIGN = "PLUS_ASSIGN"  # +=
    MINUS_ASSIGN = "MINUS_ASSIGN"  # -=
    COMMA = "COMMA"            # ,
    REDUCTION = "REDUCTION"    # sum_k, max_k, min_k
    FUNC = "FUNC"              # abs, max, min (element-wise)
    EOF = "EOF"


@dataclass
class Token:
    type: TokenType
    value: str
    pos: int = 0


# ============================================================
# AST 节点
# ============================================================

@dataclass
class ASTNode:
    pass

@dataclass
class VarNode(ASTNode):
    name: str           # 变量名 (X, A, alpha)
    indices: str = ""   # 下标 (i, ik, "")

@dataclass
class NumNode(ASTNode):
    value: str

@dataclass
class BinOpNode(ASTNode):
    op: str             # +, -, *, /
    left: ASTNode = None
    right: ASTNode = None

@dataclass
class UnaryNode(ASTNode):
    op: str             # -, abs
    operand: ASTNode = None

@dataclass
class ReductionNode(ASTNode):
    op: str             # sum, max, min
    index: str          # 归约索引 (k, i)
    operand: ASTNode = None

@dataclass
class FuncNode(ASTNode):
    name: str           # abs, max, min
    args: List[ASTNode] = field(default_factory=list)

@dataclass
class AssignNode(ASTNode):
    target: VarNode = None
    op: str = "="       # =, +=, -=
    expr: ASTNode = None


# ============================================================
# Tokenizer
# ============================================================

def tokenize(expr: str) -> List[Token]:
    tokens = []
    i = 0
    n = len(expr)

    while i < n:
        # 跳过空白
        if expr[i].isspace():
            i += 1
            continue

        # +=, -=
        if expr[i] == '+' and i + 1 < n and expr[i+1] == '=':
            tokens.append(Token(TokenType.PLUS_ASSIGN, "+=", i))
            i += 2
            continue
        if expr[i] == '-' and i + 1 < n and expr[i+1] == '=':
            tokens.append(Token(TokenType.MINUS_ASSIGN, "-=", i))
            i += 2
            continue

        # 单字符操作符
        if expr[i] == '+':
            tokens.append(Token(TokenType.PLUS, "+", i)); i += 1; continue
        if expr[i] == '-':
            tokens.append(Token(TokenType.MINUS, "-", i)); i += 1; continue
        if expr[i] == '*':
            tokens.append(Token(TokenType.MUL, "*", i)); i += 1; continue
        if expr[i] == '/':
            tokens.append(Token(TokenType.DIV, "/", i)); i += 1; continue
        if expr[i] == '(':
            tokens.append(Token(TokenType.LPAREN, "(", i)); i += 1; continue
        if expr[i] == ')':
            tokens.append(Token(TokenType.RPAREN, ")", i)); i += 1; continue
        if expr[i] == '=':
            tokens.append(Token(TokenType.ASSIGN, "=", i)); i += 1; continue
        if expr[i] == ',':
            tokens.append(Token(TokenType.COMMA, ",", i)); i += 1; continue

        # 数字
        if expr[i].isdigit() or (expr[i] == '.' and i + 1 < n and expr[i+1].isdigit()):
            j = i
            while j < n and (expr[j].isdigit() or expr[j] == '.'):
                j += 1
            tokens.append(Token(TokenType.NUMBER, expr[i:j], i))
            i = j
            continue

        # 标识符 (变量、函数、归约)
        if expr[i].isalpha() or expr[i] == '_':
            j = i
            while j < n and (expr[j].isalnum() or expr[j] == '_'):
                j += 1
            word = expr[i:j]

            # 检查归约: sum_k, max_k, min_k
            reduction_match = re.match(r'^(sum|max|min)_([a-z])$', word)
            if reduction_match:
                tokens.append(Token(TokenType.REDUCTION, word, i))
                i = j
                continue

            # 检查函数: abs, max, min (后跟 '(')
            if word in ('abs', 'max', 'min', 'sqrt', 'exp', 'log'):
                # 看后面是否跟 '('
                k = j
                while k < n and expr[k].isspace():
                    k += 1
                if k < n and expr[k] == '(':
                    tokens.append(Token(TokenType.FUNC, word, i))
                    i = j
                    continue

            # 普通变量 (可能带下标)
            # 检查是否紧跟 _下标
            if j < n and expr[j] == '_':
                k = j + 1
                while k < n and (expr[k].isalnum() or expr[k] == '_'):
                    k += 1
                full = expr[i:k]
                tokens.append(Token(TokenType.VARIABLE, full, i))
                i = k
                continue

            tokens.append(Token(TokenType.VARIABLE, word, i))
            i = j
            continue

        raise ValueError(f"Unexpected character '{expr[i]}' at position {i}")

    tokens.append(Token(TokenType.EOF, "", len(expr)))
    return tokens


# ============================================================
# Parser (递归下降)
# ============================================================

class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Token:
        return self.tokens[self.pos]

    def advance(self) -> Token:
        t = self.tokens[self.pos]
        self.pos += 1
        return t

    def expect(self, tt: TokenType) -> Token:
        t = self.advance()
        if t.type != tt:
            raise ValueError(f"Expected {tt}, got {t.type} ('{t.value}') at pos {t.pos}")
        return t

    def parse(self) -> AssignNode:
        """解析完整赋值表达式"""
        target = self.parse_variable()
        # 赋值操作符
        t = self.peek()
        if t.type == TokenType.ASSIGN:
            op = "="
        elif t.type == TokenType.PLUS_ASSIGN:
            op = "+="
        elif t.type == TokenType.MINUS_ASSIGN:
            op = "-="
        else:
            raise ValueError(f"Expected assignment operator, got '{t.value}'")
        self.advance()
        expr = self.parse_expr()
        return AssignNode(target=target, op=op, expr=expr)

    def parse_variable(self) -> VarNode:
        t = self.expect(TokenType.VARIABLE)
        # 分离名称和下标
        if '_' in t.value:
            parts = t.value.split('_', 1)
            return VarNode(name=parts[0], indices=parts[1])
        return VarNode(name=t.value, indices="")

    def parse_expr(self) -> ASTNode:
        """解析加减法 (最低优先级)"""
        left = self.parse_term()
        while self.peek().type in (TokenType.PLUS, TokenType.MINUS):
            op = self.advance().value
            right = self.parse_term()
            left = BinOpNode(op=op, left=left, right=right)
        return left

    def parse_term(self) -> ASTNode:
        """解析乘除法"""
        left = self.parse_unary()
        while self.peek().type in (TokenType.MUL, TokenType.DIV):
            op = self.advance().value
            right = self.parse_unary()
            left = BinOpNode(op=op, left=left, right=right)
        return left

    def parse_unary(self) -> ASTNode:
        """解析一元操作"""
        if self.peek().type == TokenType.MINUS:
            self.advance()
            operand = self.parse_primary()
            return UnaryNode(op="neg", operand=operand)
        return self.parse_primary()

    def parse_primary(self) -> ASTNode:
        """解析基本元素"""
        t = self.peek()

        # 归约: sum_k(...)
        if t.type == TokenType.REDUCTION:
            self.advance()
            match = re.match(r'^(sum|max|min)_([a-z])$', t.value)
            op = match.group(1)
            idx = match.group(2)
            self.expect(TokenType.LPAREN)
            operand = self.parse_expr()
            self.expect(TokenType.RPAREN)
            return ReductionNode(op=op, index=idx, operand=operand)

        # 函数: abs(...), max(...), min(...)
        if t.type == TokenType.FUNC:
            self.advance()
            self.expect(TokenType.LPAREN)
            args = [self.parse_expr()]
            while self.peek().type == TokenType.COMMA:
                self.advance()
                args.append(self.parse_expr())
            self.expect(TokenType.RPAREN)
            return FuncNode(name=t.value, args=args)

        # 括号
        if t.type == TokenType.LPAREN:
            self.advance()
            expr = self.parse_expr()
            self.expect(TokenType.RPAREN)
            return expr

        # 数字
        if t.type == TokenType.NUMBER:
            self.advance()
            return NumNode(value=t.value)

        # 变量
        if t.type == TokenType.VARIABLE:
            return self.parse_variable()

        raise ValueError(f"Unexpected token '{t.value}' ({t.type}) at pos {t.pos}")


# ============================================================
# 分析器: 提取索引信息
# ============================================================

def collect_indices(node: ASTNode) -> set:
    """收集表达式中所有出现的索引"""
    indices = set()
    if isinstance(node, VarNode):
        for c in node.indices:
            if c.isalpha():
                indices.add(c)
    elif isinstance(node, BinOpNode):
        indices |= collect_indices(node.left)
        indices |= collect_indices(node.right)
    elif isinstance(node, UnaryNode):
        indices |= collect_indices(node.operand)
    elif isinstance(node, ReductionNode):
        indices |= collect_indices(node.operand)
        indices.discard(node.index)  # 归约索引不算自由索引
    elif isinstance(node, FuncNode):
        for arg in node.args:
            indices |= collect_indices(arg)
    return indices


def get_reduction_indices(node: ASTNode) -> set:
    """收集所有归约索引"""
    indices = set()
    if isinstance(node, ReductionNode):
        indices.add(node.index)
        indices |= get_reduction_indices(node.operand)
    elif isinstance(node, BinOpNode):
        indices |= get_reduction_indices(node.left)
        indices |= get_reduction_indices(node.right)
    elif isinstance(node, UnaryNode):
        indices |= get_reduction_indices(node.operand)
    elif isinstance(node, FuncNode):
        for arg in node.args:
            indices |= get_reduction_indices(arg)
    return indices


# ============================================================
# 拆分器: AST → Terms
# ============================================================

@dataclass
class Term:
    id: int
    operation: str
    operands: List[str]
    result: str
    computation_pattern: str
    dtype_constraint: str = ""
    notes: str = ""


@dataclass
class FusionCandidate:
    terms: List[int]
    fused_operation: str
    fused_pattern: str
    suggested_intrinsic_hint: str


def classify_operand(var: VarNode, free_indices: set) -> str:
    """判断操作数角色"""
    if not var.indices:
        return "scalar"
    var_idx = set(var.indices)
    if var_idx & free_indices:
        return "vector"
    return "vector"  # 有下标但无自由索引 → 仍为向量（归约循环内）


def operand_str(var: VarNode, free_indices: set) -> str:
    """格式化操作数字符串"""
    role = classify_operand(var, free_indices)
    if var.indices:
        return f"{var.name}_{var.indices}({role})"
    return f"{var.name}({role})"


class Decomposer:
    def __init__(self, free_indices: set, reduction_indices: set):
        self.free_indices = free_indices
        self.reduction_indices = reduction_indices
        self.terms: List[Term] = []
        self.tmp_counter = 0

    def next_tmp(self, indices: str = "") -> str:
        self.tmp_counter += 1
        if indices:
            return f"tmp{self.tmp_counter}_{indices}"
        return f"tmp{self.tmp_counter}"

    def decompose_node(self, node: ASTNode, target: str = "") -> str:
        """递归拆分 AST 节点，返回结果变量名"""
        if isinstance(node, VarNode):
            return operand_str(node, self.free_indices)

        if isinstance(node, NumNode):
            return f"{node.value}(scalar)"

        if isinstance(node, UnaryNode):
            operand_result = self.decompose_node(node.operand)
            if node.op == "neg":
                result = target or self.next_tmp(self._get_indices_str(node))
                self.terms.append(Term(
                    id=len(self.terms) + 1,
                    operation="negate",
                    operands=[operand_result],
                    result=result,
                    computation_pattern="element-wise-unary",
                    dtype_constraint="same as input"
                ))
                return result
            return operand_result

        if isinstance(node, FuncNode):
            return self._decompose_func(node, target)

        if isinstance(node, ReductionNode):
            return self._decompose_reduction(node, target)

        if isinstance(node, BinOpNode):
            return self._decompose_binop(node, target)

        raise ValueError(f"Unknown node type: {type(node)}")

    def _get_indices_str(self, node: ASTNode) -> str:
        """获取节点相关的自由索引字符串"""
        idx = collect_indices(node) & self.free_indices
        return "".join(sorted(idx))

    def _decompose_func(self, node: FuncNode, target: str) -> str:
        """拆分函数调用"""
        args_results = [self.decompose_node(arg) for arg in node.args]
        result = target or self.next_tmp(self._get_indices_str(node))

        if node.name == "abs":
            self.terms.append(Term(
                id=len(self.terms) + 1,
                operation="abs",
                operands=args_results,
                result=result,
                computation_pattern="element-wise-unary",
                dtype_constraint="same as input"
            ))
        elif node.name in ("max", "min"):
            if len(args_results) == 2:
                self.terms.append(Term(
                    id=len(self.terms) + 1,
                    operation=f"{node.name}",
                    operands=args_results,
                    result=result,
                    computation_pattern="element-wise",
                    dtype_constraint="same as inputs"
                ))
            else:
                self.terms.append(Term(
                    id=len(self.terms) + 1,
                    operation=f"{node.name}",
                    operands=args_results,
                    result=result,
                    computation_pattern="element-wise-unary",
                    dtype_constraint="same as input"
                ))
        elif node.name == "sqrt":
            self.terms.append(Term(
                id=len(self.terms) + 1,
                operation="sqrt",
                operands=args_results,
                result=result,
                computation_pattern="element-wise-unary",
                dtype_constraint="float"
            ))
        else:
            self.terms.append(Term(
                id=len(self.terms) + 1,
                operation=node.name,
                operands=args_results,
                result=result,
                computation_pattern="element-wise-unary",
                dtype_constraint="float",
                notes="transcendental function - may need approximation"
            ))
        return result

    def _decompose_reduction(self, node: ReductionNode, target: str) -> str:
        """拆分归约操作"""
        # 先拆分归约体内的表达式
        inner_result = self.decompose_node(node.operand)
        result = target or self.next_tmp("")

        op_map = {"sum": "reduce_sum", "max": "reduce_max", "min": "reduce_min"}
        self.terms.append(Term(
            id=len(self.terms) + 1,
            operation=op_map.get(node.op, f"reduce_{node.op}"),
            operands=[inner_result],
            result=f"{result}(scalar)",
            computation_pattern="reduction",
            dtype_constraint="same as input",
            notes=f"reduction over index '{node.index}'"
        ))
        return f"{result}(scalar)"

    def _decompose_binop(self, node: BinOpNode, target: str) -> str:
        """拆分二元操作"""
        left_result = self.decompose_node(node.left)
        right_result = self.decompose_node(node.right)
        result = target or self.next_tmp(self._get_indices_str(node))

        # 判断计算模式
        left_is_scalar = "(scalar)" in left_result
        right_is_scalar = "(scalar)" in right_result

        op_map = {"+": "add", "-": "sub", "*": "mul", "/": "div"}
        operation = op_map.get(node.op, node.op)

        if left_is_scalar or right_is_scalar:
            pattern = "scalar-broadcast"
        else:
            pattern = "element-wise"

        self.terms.append(Term(
            id=len(self.terms) + 1,
            operation=operation,
            operands=[left_result, right_result],
            result=result,
            computation_pattern=pattern,
            dtype_constraint="same as inputs"
        ))
        return result


# ============================================================
# 融合检测
# ============================================================

def detect_fusion_candidates(terms: List[Term], assign_op: str) -> List[FusionCandidate]:
    """检测可融合的项"""
    candidates = []

    for i in range(len(terms) - 1):
        t1 = terms[i]
        t2 = terms[i + 1]

        # F01/F03: mul + add → FMA
        if t1.operation == "mul" and t2.operation == "add":
            # 检查 t1 的结果是否被 t2 使用
            if t1.result in t2.operands:
                has_scalar = any("(scalar)" in op for op in t1.operands)
                hint = "vfmacc_vf / vmacc_vx" if has_scalar else "vfmacc_vv / vmacc_vv"
                candidates.append(FusionCandidate(
                    terms=[t1.id, t2.id],
                    fused_operation="fma",
                    fused_pattern="accumulation",
                    suggested_intrinsic_hint=hint
                ))

        # F02: mul + sub → Negated FMA
        if t1.operation == "mul" and t2.operation == "sub":
            if t1.result in t2.operands:
                has_scalar = any("(scalar)" in op for op in t1.operands)
                hint = "vfnmsac_vf / vnmsac_vx" if has_scalar else "vfnmsac_vv / vnmsac_vv"
                candidates.append(FusionCandidate(
                    terms=[t1.id, t2.id],
                    fused_operation="negated_fma",
                    fused_pattern="accumulation",
                    suggested_intrinsic_hint=hint
                ))

        # F06: mul + reduce_sum → Dot Product
        if t1.operation == "mul" and t2.operation == "reduce_sum":
            if t1.result in t2.operands:
                candidates.append(FusionCandidate(
                    terms=[t1.id, t2.id],
                    fused_operation="dot_product",
                    fused_pattern="dot-product",
                    suggested_intrinsic_hint="vmul + vredsum loop / zvqwdota (int8)"
                ))

    # += 赋值暗示 FMA
    if assign_op in ("+=", "-="):
        # 如果最后一项是 add/sub 且使用了目标变量，暗示 FMA
        if terms and terms[-1].operation in ("add", "sub"):
            # 检查是否有前序 mul
            for i in range(len(terms) - 1):
                if terms[i].operation == "mul" and terms[i].result in terms[-1].operands:
                    # 已在上面检测过，跳过重复
                    break

    return candidates


# ============================================================
# 主函数
# ============================================================

def decompose(expression: str) -> dict:
    """主入口: 表达式字符串 → 拆分结果 JSON"""
    # 1. 词法分析
    tokens = tokenize(expression)

    # 2. 语法分析
    parser = Parser(tokens)
    ast = parser.parse()

    # 3. 索引分析
    all_indices = collect_indices(ast.expr)
    reduction_indices = get_reduction_indices(ast.expr)
    target_indices = set(ast.target.indices) if ast.target.indices else set()
    free_indices = (all_indices | target_indices) - reduction_indices

    # 4. 拆分
    decomposer = Decomposer(free_indices, reduction_indices)
    target_str = f"{ast.target.name}_{ast.target.indices}" if ast.target.indices else ast.target.name
    decomposer.decompose_node(ast.expr, target=target_str)

    # 5. 融合检测
    fusion_candidates = detect_fusion_candidates(decomposer.terms, ast.op)

    # 6. 构建输出
    result = {
        "expression": expression,
        "assignment": ast.op,
        "target": target_str,
        "free_indices": sorted(free_indices),
        "reduction_indices": sorted(reduction_indices),
        "terms": [asdict(t) for t in decomposer.terms],
        "fusion_candidates": [asdict(f) for f in fusion_candidates],
        "needs_loop": len(reduction_indices) > 0,
        "loop_variables": sorted(reduction_indices) if reduction_indices else []
    }

    return result


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 decompose-einstein.py [--pretty] \"<expression>\"")
        print()
        print("Examples:")
        print('  python3 decompose-einstein.py "Y_i = alpha * X_i + Y_i"')
        print('  python3 decompose-einstein.py "s = sum_i(X_i * Y_i)"')
        print('  python3 decompose-einstein.py "C_ij = sum_k(A_ik * B_kj)"')
        print('  python3 decompose-einstein.py --pretty "Y_i += alpha * X_i"')
        sys.exit(1)

    pretty = "--pretty" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--pretty"]

    if not args:
        print("Error: no expression provided", file=sys.stderr)
        sys.exit(1)

    expression = args[0]

    try:
        result = decompose(expression)
        indent = 2 if pretty else None
        print(json.dumps(result, indent=indent, ensure_ascii=False))
    except Exception as e:
        error_result = {
            "expression": expression,
            "error": str(e),
            "terms": [],
            "fusion_candidates": []
        }
        print(json.dumps(error_result, indent=2, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
