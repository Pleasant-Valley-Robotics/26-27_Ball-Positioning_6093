from ballpositioning.visualWidget import PointGrabber
from ballpositioning.visualWidget import FrameGrabber
from ballpositioning.visualWidget import PlotBoundGrabber
import ballpositioning.converter as converter
import ballpositioning.grapher as grapher
import ballpositioning.fileIO as fileIO

from ballpositioning.converter import filterPoints

from pathlib import Path

from tqdm import tqdm

def quickRunVideo(filePath: Path):

    computeOutput = converter.computeVideo(filePath)

    if computeOutput is None:
        print(f"there was an error in computing video {filePath}")
        return

    coords, timeStamps = computeOutput

    outputFolder: Path = (filePath.relative_to(Path("videos"))).with_suffix("")

    fileIO.writeData("raw" / outputFolder, coords, timeStamps)

def setHeader(filePath: Path):
    pointGrabber = PointGrabber()
    pointGrabber.setFileName(filePath)
    pointGrabber.openWindow()
    pointGrabber.loadVideo(10)
    points = pointGrabber.getPoints(3)
    pointGrabber.closeWindow()

    if points is None:
        print("Could not grab points")
        return
    
    outputFolder: Path = (filePath.relative_to(Path("videos"))).with_suffix(".txt")

    fileIO.writeHeader("data/raw" / outputFolder, [points[0], points[1], points[2]])

def transformFile(filePath: Path):
    outputFolder: Path = (filePath.relative_to(Path("videos"))).with_suffix(".txt")

    fileName = "data/raw" / outputFolder

    coords, timeStamps = fileIO.loadData(str(fileName))

    header = fileIO.getHeader(fileName)

    if header is None:
        return

    dimensions = converter.getVideoDimensions(filePath)

    if dimensions is None:
        return

    matrix = converter.get2PTransformMatrix(header[0][0], header[1][0], dimensions)

    realPoints, correctedTime = converter.transformPoints(matrix, coords, timeStamps)

    boundGrabber = PlotBoundGrabber()
    timeBounds = boundGrabber.getUpperLower(correctedTime, realPoints[1])
    if timeBounds is None:
        return

    filteredPoints, filteredTime = filterPoints(realPoints, correctedTime, timeBounds)
    
    fileIO.writeData("transformed" / outputFolder, filteredPoints, filteredTime)


def runVideo(filePath: Path):
    pointGrabber = PointGrabber()
    pointGrabber.setFileName(filePath)
    pointGrabber.openWindow()
    pointGrabber.loadVideo(10)
    points = pointGrabber.getPoints(3)
    pointGrabber.closeWindow()

    frameGrabber = FrameGrabber()
    frameGrabber.setFileName(filePath)
    startFrame = frameGrabber.getFrame(0)
    endFrame = frameGrabber.getFrame(startFrame)

    # print(startFrame, endFrame)

    if points is None:
        print("Could not grab points")
        return

    dimensions = converter.getVideoDimensions(filePath)
    if dimensions is None:
        print("Could not open video")
        return

    computeOutput = converter.computeVideo(filePath, startFrame, endFrame)
    if computeOutput is None:
        print("There was an error in computing video")
        return
    coords, timeStamps = computeOutput

    outputFolder: Path = (filePath.relative_to(Path("videos"))).with_suffix("")

    fileIO.writeData("raw" / outputFolder, coords, timeStamps, [points[0], points[1], points[2]])

    matrix = converter.get2PTransformMatrix(points[0], points[1], dimensions)

    realPoints, correctedTime = converter.transformPoints(matrix, coords, timeStamps)

    fileIO.writeData("transformed" / outputFolder, realPoints, correctedTime)

    # grapher.graphPoints(timeStamps, realPoints[0], "Time (s)", "X (m)")
    # grapher.graphPoints(timeStamps, realPoints[1], "Time (s)", "Y (m)")


def runFolder(directory: Path):
    fileCount = sum(1 for item in directory.rglob("*") if item.is_file())
    with tqdm(total=fileCount) as pbar:
        for path in directory.rglob("*"):
            if path.is_file():
                # print("Current File: " + path.stem)
                # quickRunVideo(path)
                # setHeader(path)
                transformFile(path)
                # exit()
                pbar.update()

runFolder(Path("videos/MultiCompute_4"))

# runVideo(Path("videos/MultiCompute_3/1300_MotorSpeed/20261027_185022.mp4"))

# grapher.testMultiple()
# grapher.testSingle()
# grapher.graphFile("data/transformed/MultiCompute_2/1500_MotorSpeed_1/20261027_190232.txt")
