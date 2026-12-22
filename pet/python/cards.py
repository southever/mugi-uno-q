"""The paper and phone controls share a small allowlist of ArUco 5x5 identifiers."""

CARDS = {
    7: ("pet", "摸摸头", "pet"),
    14: ("yarn", "毛线球", "yarn"),
    21: ("game", "摘星 30 秒", "star"),
    28: ("minute", "专注 1 分钟", "clock"),
    35: ("study", "专注 25 分钟", "focus"),
    42: ("back", "提前结束", "sprout"),
}
MULTIPLE = -1


def dictionary():
    from cv2 import aruco

    return aruco.getPredefinedDictionary(aruco.DICT_5X5_50)


class CardReader:
    def __init__(self):
        from cv2 import aruco

        params = aruco.DetectorParameters()
        params.minMarkerPerimeterRate = 0.22
        params.errorCorrectionRate = 0.5
        self.detector = aruco.ArucoDetector(dictionary(), params)

    def read(self, image):
        corners, codes, _ = self.detector.detectMarkers(image)
        if codes is None or not len(codes):
            return None
        if len(codes) != 1:
            return MULTIPLE
        code = int(codes.reshape(-1)[0])  # OpenCV 4 returns Nx1, OpenCV 5 returns N.
        if code not in CARDS:
            return None
        # Small background labels should not act as commands.
        import cv2

        area = cv2.contourArea(corners[0])
        if area < (min(image.shape[:2]) * 0.13) ** 2:
            return None
        return code


class CardGate:
    def __init__(self):
        self.held = self.pending = None
        self.since = self.last = -100.0

    def update(self, code, t):
        if t - self.last > 0.95:
            self.held = self.pending = None
        if code is None:
            self.pending = None
            return None
        self.last = t
        if code not in CARDS:
            self.pending = None
            return None
        if code == self.held:
            self.pending = None
            return None
        if self.pending != code:
            self.pending = code
            self.since = t
        elif t - self.since >= 0.32:
            self.pending = None
            self.held = code
            return CARDS[code][0]
        return None
