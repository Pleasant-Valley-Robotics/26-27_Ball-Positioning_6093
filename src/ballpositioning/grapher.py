import matplotlib.pyplot as plt
import numpy as np

import cv2

from ballpositioning.fileIO import *
from ballpositioning.equations import *

def graphPoints(xPoints: np.ndarray, yPoints: np.ndarray, xLabel: str = "", yLabel: str = ""):
    plt.scatter(xPoints, yPoints)
    plt.xlabel(xLabel)
    plt.ylabel(yLabel)
    #yMin = yPoints.min()
    #yMax = yPoints.max()
    #plt.ylim(yMin, yMax)
    # plt.show()

def fitGraph(xPoints: np.ndarray, yPoints: np.ndarray, xLabel: str="", yLabel: str="", degree: int=3, simple: bool=False):
    if simple:
        line = Line.simpleFit(xPoints, yPoints, degree)
    else:
        line = Line.fit(xPoints, yPoints, degree)
    x_line, y_line = line.eval(min(xPoints), max(xPoints))

    plt.scatter(xPoints, yPoints)

    plt.plot(
        x_line,
        y_line,
        color="red",
        linestyle="--",
        linewidth=3,
    )

    plt.xlabel(xLabel)
    plt.ylabel(yLabel)
    plt.show()


def addLine(xPoints, yPoints, color=None, linestyle="-"):
    if color is None:
        plt.plot(
            xPoints,
            yPoints,
            linestyle=linestyle,
            linewidth=3,
        )
    else:
        plt.plot(
            xPoints,
            yPoints,
            linestyle=linestyle,
            linewidth=3,
            color = color
        )

"""Deprication warning: this is only usable for legacy trials"""
def getWrongEquations(coords, timeStamps) -> tuple[Line, Line]:
    startingHeight = .42803907627239823
    correctedTime = timeStamps - timeStamps[0]
    yPoly = Line.fit(correctedTime, coords[1], 3)
    roots = (yPoly.poly - startingHeight).roots()
    startX = roots[0]
    yPoly.shiftX(startX)
    xPoly = Line.fit(correctedTime, coords[0], 1)
    xPoly.shiftX(startX)
    return xPoly, yPoly

def getEquations(coords, timeStamps, xDegree:int=1, yDegree:int=2) -> tuple[Line, Line]:
    xPoly = Line.fit(timeStamps, coords[0], xDegree)
    yPoly = Line.fit(timeStamps, coords[1], yDegree)
    xPoly.poly -= xPoly.poly(0)
    yPoly.poly -= yPoly.poly(0)
    return xPoly, yPoly

def graphPoly(poly: Line, xAxis, color=None, linestyle='-'):
    xLine, yLine = poly.eval(min(xAxis), max(xAxis))
    addLine(xLine, yLine, color, linestyle)

def graphFile(filePath: str):
    coords, timeStamps = loadData(filePath)
    fitGraph(timeStamps, coords[1], "Time (s)", "Y Position (m)")
    fitGraph(timeStamps, coords[0], "Time (s)", "X Position (m)")
    return
    plt.title("Y Position over Time")
    graphPoints(timeStamps, coords[1], "Time (s)", "Y Position (m)")
    plt.title("X Position over Time")
    graphPoints(timeStamps, coords[0], "Time (s)", "X Position (m)")

def getY2ndDeriv(xLine: Line, yLine: Line):
    yVelocity = yLine.deriv()
    yAccel = yVelocity.deriv()
    return yAccel.poly.coef[0]

def getInitialVelocity(xLine: Line, yLine: Line):
    return getVelocityAtPoint(xLine, yLine, 0)

def applyFolder(folderPath: Path, function):
    data = []
    for file in folderPath.rglob("*"):
        coords, timeStamps = loadData(str(file))
        xLine, yLine = getEquations(coords, timeStamps, yDegree=2, xDegree=1)
        data.append(function(xLine, yLine))
    return data

def graphHistFolder(folderPath: Path, function, buckets=30):
    data = applyFolder(folderPath, function)
    plt.hist(data, buckets, density=False)
    plt.show()


def graphFolder(folderPath: Path):
    for file in folderPath.rglob("*"):
        if not file.is_file():
            continue
        coords, timeStamps = loadData(str(file))
        if timeStamps[-1] > 2:
            continue
        # fitGraph(timeStamps, coords[1], "Time (s)", "Y Position (m)")
        xLine, yLine = getEquations(coords, timeStamps, yDegree=2)
        graphPoly(yLine, timeStamps)
    plt.xlabel("Time (s)")
    plt.ylabel("Y Position (m)")
    plt.title("Y Position over time")
    plt.show()

def getMedianInitialVelocity(folderPath: Path):
    data = applyFolder(folderPath, getInitialVelocity)
    return np.mean(data)

def graphComp4MotorRelation():
    xAxis = np.array([1000, 1100, 1200, 1300, 1400, 1500])
    yAxis = []
    for i in range(0, 6):
        yAxis.append(getMedianInitialVelocity(Path(f"data/transformed/MultiCompute_4/1{i}00")))
    yAxis = np.array(yAxis)
    graphPoints(xAxis, yAxis)
    equation = Line.simpleFit(xAxis, yAxis, deg=1)
    print(equation.poly)
    graphPoly(equation, xAxis, "red", "--")
    plt.xlabel("Motor Speed (TPS)")
    plt.ylabel("Ball Exit Velocity (m/s)")
    plt.title("Motor Speed to Exit Velocity")
    plt.show()


if __name__ == "__main__":
    # testMultiple()
    # testSingle()
    # graphFile("data/transformed/MultiCompute_4/1000/20261202_140619.txt")
    # graphFolder(Path("data/transformed/MultiCompute_4/"))
    # graphHistFolder(Path("data/transformed/MultiCompute_4/1500"), getY2ndDeriv)
    graphComp4MotorRelation()
    # testDifferences()