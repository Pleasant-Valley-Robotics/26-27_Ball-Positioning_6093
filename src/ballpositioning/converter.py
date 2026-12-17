import cv2
import numpy as np
from pathlib import Path
from colorsys import hls_to_rgb
from enum import Enum, auto
from ballpositioning.grapher import graphPoints
from ballpositioning.fileIO import loadData

blur = 33

lowerYellow = np.array([0, 0, 200])
upperYellow = np.array([40, 255, 255])

lowerGreenHSL = np.array([150, 20, 30]) # in hsl
upperGreenHSL = np.array([180, 100, 100]) # in hsl

lowerGreenHSV = np.array([150 - 20, 0, 92])
upperGreenHSV = np.array([179, 85 + 10, 100])

lowerGreen = np.array([70, 0, 150]) # idk why this works
upperGreen = np.array([90, 255, 255]) # idk man

"""
def hsl_to_hsv_pixel(h, s, l):
  r, g, b = hls_to_rgb(h / 360.0, l / 100.0, s / 100.0)
  # Convert RGB [0, 1] to BGR [0, 255] for OpenCV
  bgr_pixel = np.uint8([[[b * 255, g * 255, r * 255]]])
  # Convert BGR to OpenCV HSV (H: 0-179, S: 0-255, V: 0-255)
  hsv_pixel = cv2.cvtColor(bgr_pixel, cv2.COLOR_BGR2HSV)
  return hsv_pixel[0][0]
"""

# lower = lowerGreen
# upper = upperGreen

lower = lowerYellow
upper = upperYellow

def getVideoPath(fileName: str):
    return Path("videos") / (fileName + ".mp4")

class detecMeth(Enum):
    hough = auto()
    color = auto()
    contour = auto()

def houghCirclesMethod(img) -> tuple[float, float, float] | None:
    # image = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # greyBlurred = cv2.medianBlur(image, blur)

    if img.ndim == 3:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # circles = cv2.HoughCircles(
    #     img, 
    #     cv2.HOUGH_GRADIENT,
    #     dp=1,
    #     minDist=30,
    #     param1=70,
    #     param2=10,
    #     minRadius=15,
    #     maxRadius=70
    # )

    circles = cv2.HoughCircles(
        img, 
        cv2.HOUGH_GRADIENT,
        dp=1,
        minDist=30,
        param1=100,
        param2=10,
        minRadius=10,
        maxRadius=70
    )
    if circles is None:
        return None
    # print(len(circles))
    for x, y, r in circles[0, :]:
        print(r)
        return x, y, r

def contourMethod(img) -> tuple[int, int] | None:
    contours, _ = cv2.findContours(img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    # print(len(contours))
    for cnt in contours:
        area = cv2.contourArea(cnt)

        if area < 50:
            continue

        perimeter = cv2.arcLength(cnt, True)
        if perimeter == 0:
            continue

        circularity = 4 * np.pi * (area / (perimeter ** 2))

        if circularity > 0.75:
            (x, y), radius = cv2.minEnclosingCircle(cnt)
            return int(x), int(y)

def getRegionOfInterest(image, circle: tuple[float, float, float]) -> tuple[np.ndarray, tuple[int, int]]:
    padding = 5
    x, y, r = circle
    x1 = int(max(0, x - r - padding))
    y1 = int(max(0, y - r - padding))
    x2 = int(min(image.shape[1], x + r + padding))
    y2 = int(min(image.shape[0], y + r + padding))

    roi = image[y1:y2, x1:x2]

    return roi, (x1, y1)

def getColorMask(img):
    blurred = cv2.GaussianBlur(img, (blur, blur), 0)

    hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)

    mask = cv2.inRange(hsv, lower, upper)

    mask = cv2.erode(mask, None, iterations=2) # type: ignore
    mask = cv2.dilate(mask, None, iterations=2) # type: ignore
    return mask

def getMomentPosition(img) -> tuple[int, int] | None:
    moments = cv2.moments(img)

    if moments["m00"] == 0:
        return None
    
    centerX = int(moments["m10"] / moments["m00"])
    centerY = int(moments["m01"] / moments["m00"])
    
    # cv2.circle(img, (centerX, centerY), 10, (0, 0, 255), -1)
    # cv2.imwrite("detected_center.png", img)

    return centerX, centerY

def colorMaskMethod(img) -> tuple[int, int] | None:
    mask = getColorMask(img)
    return getMomentPosition(mask)
    
def get2PTransformMatrix(p1, p2, dimensions: tuple[int, int]):
    pixelDist = np.linalg.norm(p2 - p1)
    realDist = 1
    
    scale = realDist / pixelDist

    #averageY = (p1[1] + p2[1]) / 2
    averageY = dimensions[1] / scale

    M = np.array([
        [-scale, 0, dimensions[0]*scale],
        [0, -scale, dimensions[1]*scale - (averageY * scale - dimensions[1])],
        [0, 0, 1]
    ], dtype=np.float32)
    
    return M

def getTransformMatrix(pCorner, pXEnd, pYEnd):
    p4 = [
        pXEnd[0] + pYEnd[0] - pCorner[0],
        pXEnd[1] + pYEnd[1] - pCorner[1]
    ]

    srcPoints = np.float32([pCorner, pXEnd, pYEnd, p4]) # type: ignore

    scale = 500

    distCorner = [100, 600]
    distXEnd = [distCorner[0] + scale, distCorner[1]]
    distYEnd = [distCorner[0], distCorner[1] - scale]
    dist4 = [distCorner[0] + scale, distCorner[1] - scale]

    distPoints = np.float32([distCorner, distXEnd, distYEnd, dist4]) # type: ignore

    M = cv2.getPerspectiveTransform(srcPoints, distPoints) # type: ignore
    return M

def rectifyImage(image: np.ndarray, matrix):
    outputSize = (600, 800)
    rectified = cv2.warpPerspective(image, matrix, outputSize)
    return rectified

def computeVideo(videoPath: Path, startFrame: int = 0, endFrame: float = float('inf')) -> tuple[np.ndarray, np.ndarray] | None:
    capture = cv2.VideoCapture(str(videoPath.resolve()))
    if not capture.isOpened():
        print("Error: could not open video")
        return

    xPoints: np.ndarray = np.array([])
    yPoints: np.ndarray = np.array([])
    timeStamps: np.ndarray = np.array([])

    capture.set(cv2.CAP_PROP_POS_FRAMES, startFrame)

    currentFrame = startFrame

    backGroundSubtractor = cv2.createBackgroundSubtractorMOG2(
        history=500,
        varThreshold=1,
        detectShadows=False
    )

    while capture.isOpened():
        ret, frame = capture.read()

        if ret == False or currentFrame > endFrame:
            # print("Reached the end of the video or failed to load frame.")
            break

        mask = getColorMask(frame)

        mask = backGroundSubtractor.apply(mask)

        # circle = houghCirclesMethod(mask)

        # cv2.imshow("Foreground", mask)
        # cv2.waitKey(0)

        # if circle is None:
        #     print("fuck you hough")
        #     continue

        # roi, roiOffset = getRegionOfInterest(mask, circle)

        # position = getMomentPosition(roi)
        position = contourMethod(mask)

        if position is None:
            # print("Can't find position of ball!")
            continue

        xPoints = np.append(xPoints, position[0])
        yPoints = np.append(yPoints, position[1])
        # xPoints = np.append(xPoints, position[0] + roiOffset[0])
        # yPoints = np.append(yPoints, position[1] + roiOffset[1])
        timeStamps = np.append(timeStamps, capture.get(cv2.CAP_PROP_POS_MSEC))

        currentFrame += 1
        
    capture.release()

    coords = np.vstack((xPoints, yPoints))

    return coords, timeStamps


def getVideoDimensions(videoPath: Path) -> tuple[int, int] | None:
    cap = cv2.VideoCapture(str(videoPath.resolve()))

    if not cap.isOpened():
        print("Error: Could not open video.")
        cap.release()
        return None
    
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    cap.release()

    return width, height

def transformPoints(matrix, coords: np.ndarray, timeStamps: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    ones = np.ones((1, coords.shape[1]))
    new = np.vstack([coords, ones])
    transformed = matrix @ new
    transformed_2d = transformed[:2, :] / transformed[2, :]

    correctedTime = timeStamps - timeStamps[0]
    correctedTime = correctedTime / (8 * 1000)
    return transformed_2d, correctedTime

def filterPoints(coords:np.ndarray, timeStamps:np.ndarray, timeBounds:tuple[int,int]) -> tuple[np.ndarray, np.ndarray]:
    mask = (timeStamps >= timeBounds[0]) & (timeStamps <= timeBounds[1])
    filteredXs = coords[0][mask]
    filteredYs = coords[1][mask]
    filteredTimeStamps = timeStamps[mask]
    filteredCoords = np.vstack((filteredXs, filteredYs))
    return filteredCoords, filteredTimeStamps


def getVideoFrame(videoPath: Path, desiredFrameNum: int) -> np.ndarray:
    capture = cv2.VideoCapture(str(videoPath.resolve()))
    if not capture.isOpened():
        print("Error: could not open video")
        return np.ndarray(0)

    frameNum = 0

    capture.set(cv2.CAP_PROP_POS_FRAMES, desiredFrameNum)

    ret, frame = capture.read()
    if not ret:
        print("Reached the end of the video or failed to load frame before desired frame")
        return getVideoFrame(videoPath, desiredFrameNum - 1)

    return frame

def loadImage(imagePath: str):
    return cv2.imread(imagePath)

if __name__ == "__main__":
    videoPath = Path("videos/MultiCompute_4/1000/20261202_140537.mp4")
    # videoPath = Path("videos/MultiCompute_2/1300_MotorSpeed/20261027_191051.mp4")

    #fileOutPath = "data.txt"
    
    #centerX, centerY = findBallCenter("images/testImage.png")
    #print(f"Center coordinates found at: X={centerX}, Y={centerY}")

    #xPoints, yPoints = grapher.loadData(fileOutPath)

    output = computeVideo(videoPath)

    if output is None:
        print("Video ran into an error")
        exit()

    coords, timeStamps = output

    # grapher.writeData(fileOutPath, coords, timeStamps)

    graphPoints(timeStamps, coords[0])
    graphPoints(timeStamps, coords[1])
    #grapher.graphPoints(np.array([centerX]), np.array([centerY]))

    coords1, timeStamps1 = loadData("data/raw/MultiCompute_2/1300_MotorSpeed/20261027_191051.txt")
    graphPoints(timeStamps1, coords1[0])
    graphPoints(timeStamps1, coords1[1])
    
    # testImage = loadImage("images/yellowTestImage.png")
    # coords = findBallCenter(testImage)
    # print(coords)


    cv2.destroyAllWindows()