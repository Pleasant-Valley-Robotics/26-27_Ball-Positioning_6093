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
    plt.show()

def fitGraph(xPoints: np.ndarray, yPoints: np.ndarray, xLabel: str="", yLabel: str="", degree: int =3):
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


def addLine(xPoints, yPoints):
    plt.plot(
        xPoints,
        yPoints,
        #linestyle="--",
        linewidth=3,
    )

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

def graphPoly(poly: Line, xAxis):
    xLine, yLine = poly.eval(0, max(xAxis))
    addLine(xLine, yLine)

def graphFile(filePath: str):
    coords, timeStamps = loadData(filePath)
    fitGraph(timeStamps, coords[1], "Time (s)", "Y Position (m)")
    fitGraph(timeStamps, coords[0], "Time (s)", "X Position (m)")
    return
    plt.title("Y Position over Time")
    graphPoints(timeStamps, coords[1], "Time (s)", "Y Position (m)")
    plt.title("X Position over Time")
    graphPoints(timeStamps, coords[0], "Time (s)", "X Position (m)")

def testSingle():
    coords, timeStamps = loadData("data/transformed/MultiCompute_2/1300_MotorSpeed/20261027_191051.txt")
    plt.title("X Position vs Time at 1300 Motor Speed.")
    fitGraph(timeStamps, coords[1], "Time (s)", "X (m)", 2)

def quantifyDifference(coords, timeStamps, isY: bool=True):
    outlierBounds = 1000
    if isY:
        actualDegree = 3
        theoreticalDegree = 2
    else:
        actualDegree = 2
        theoreticalDegree = 1
    actual = Line.fit(timeStamps - timeStamps[0], coords[int(isY)], actualDegree)
    theoretical = Line.fit(timeStamps - timeStamps[0], coords[int(isY)], theoreticalDegree)
    diff = Line.fit2(actual.poly - theoretical.poly, coords[int(isY)], timeStamps)
    if abs(diff.poly(timeStamps[0])) > outlierBounds or abs(diff.poly(timeStamps[-1])) > outlierBounds:
        return
        pass
    graphPoly(diff, timeStamps - timeStamps[0])

def compareTheoretical(coords, timeStamps):
    actual = Line.fit(timeStamps, coords[1], 3)
    theoretical = TheoreticalLine(timeStamps, coords[1])
    theoretical.poly = theoretical.poly.convert(domain=actual.poly.domain)
    diff = Line.fit2(actual.poly - theoretical.poly, timeStamps, coords[1])
    graphPoly(diff, timeStamps)
    # graphPoly(actual, timeStamps)
    # graphPoly(theoretical, timeStamps)

def testDifferences():
    coords, timeStamps = loadData("data/transformed/MultiCompute_2/1300_MotorSpeed/20261027_191051.txt")
    quantifyDifference(coords, timeStamps, False)
    plt.show()

def getY2ndDeriv(xLine: Line, yLine: Line):
    yVelocity = yLine.deriv()
    yAccel = yVelocity.deriv()
    return yAccel.poly.coef[0]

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
        coords, timeStamps = loadData(str(file))
        if timeStamps[-1] > 2:
            continue
        xLine, yLine = getEquations(coords, timeStamps, yDegree=2)
        graphPoly(yLine, timeStamps)
    plt.xlabel("Time (s)")
    plt.ylabel("Y Position (m)")
    plt.title("Y Position over time")
    plt.show()

if __name__ == "__main__":
    # testMultiple()
    # testSingle()
    # graphFile("data/transformed/MultiCompute_3/1300_Rhino/20261125_102229.txt")
    # graphFolder(Path("data/transformed/MultiCompute_3/1300_Rhino"))
    graphHistFolder(Path("data/transformed/MultiCompute_3/1300_Rhino"), getY2ndDeriv)

    # testDifferences()