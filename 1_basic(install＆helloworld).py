import cv2 as cv

filename = 'E:\Desktop\computer_vision_experient\images/bus.jpg'
img = cv.imread(filename)
cv.imshow('Wow,Cool BUS!', img)
cv.waitKey()
cv.destroyAllWindows()