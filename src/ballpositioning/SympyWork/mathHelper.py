from sympy import Eq

def eqApply(eq, op, val):
    return Eq(op(eq.lhs, val), op(eq.rhs, val))