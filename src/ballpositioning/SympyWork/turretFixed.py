import sympy as sp
from sympy import pprint as print

from ballpositioning.SympyWork.mathHelper import *
import operator as op

startx, starty, startz, goalx, goaly, goalz  = sp.symbols('startx starty startz goalx goaly goalz', real=True)
# startx = 0
# startz = 0
# starty = 0
# goalx = 2.5
# goaly = 2.5
# goalz = 0

thetav, thetah, v0 = sp.symbols('thetav thetah v0', real=True)
# thetay = sp.rad(50)

robotvx, robotvy = sp.symbols('robotvx robotvy', real=True)
# robotvx = 0
# robotvz = 0

g = sp.symbols("g", real=True)
# g = -9.8

v0x, v0y, v0z = sp.symbols("v0x v0y v0z", real=True)

x = sp.symbols("x")

xA = v0x + robotvx
xB = startx

t = sp.symbols("t")
fx = xA*t + xB

y = sp.symbols("y")

yA = v0y + robotvy
yB = starty

fy = yA*t + yB

zA = g/2
zB = v0z
zC = startz

fz = zA*t**2 + zB*t + zC

v0zPolar = v0 * sp.sin(thetav)
v0Horisontal = v0 * sp.cos(thetav)
v0xPolar = v0Horisontal * sp.cos(thetah)
v0yPolar = v0Horisontal * sp.sin(thetah)

expandedFz = fz.subs({v0z: v0zPolar})
expandedFy = fy.subs({v0y: v0yPolar})
expandedFx = fx.subs({v0x: v0xPolar})

# Queue the stupid manuel term manipulation to get to a polynomial
xEq = sp.Eq(expandedFx - startx, goalx - startx)
yEq = sp.Eq(expandedFy - starty, goaly - starty)

xEqChanged = eqApply(eqApply(eqApply(xEq, op.truediv, t), op.sub, robotvx), op.pow, 2)
yEqChanged = eqApply(eqApply(eqApply(yEq, op.truediv, t), op.sub, robotvy), op.pow, 2)

horizontalLeft = xEqChanged.lhs.simplify() + yEqChanged.lhs.simplify()
horizontalRight = xEqChanged.rhs.simplify() + yEqChanged.rhs.simplify()

# print(sp.Eq(horizontalLeft, horizontalRight).simplify())

zLeft = (expandedFz - startz) / t - .5 * g * t
zRight = (goalz - startz) / t - .5 * g * t

zLeft = zLeft / sp.tan(thetav)
zRight = zRight / sp.tan(thetav)

zLeft = zLeft ** 2
zRight = zRight ** 2

# print(sp.Eq(zLeft, zRight).simplify())

fullEq = sp.Eq(horizontalRight * t ** 2, zRight * t ** 2)

polynomial = sp.Poly(fullEq, t)
print(polynomial.as_expr().simplify())

v0Value = sp.solve(expandedFz - goalz, v0)[0]
print(v0Value)



polynomial = polynomial.subs({g: -9.8, goalx: 2.5, goalz: 2.5, goaly: 2.5, startx: 0, starty: 0, startz: 0, robotvx: 0, robotvy: 0, thetav: sp.rad(50)})
roots = sp.nroots(polynomial)

# print(roots)