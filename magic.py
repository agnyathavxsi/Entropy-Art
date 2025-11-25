import cv2;
import numpy as np;
import random;


sourcefile=cv2.imread('initial.jpg');
destfile=cv2.imread('desired.jpg');
dimension=(300,300);
destfile=cv2.resize(destfile,dimension);
cv2.imshow('Destination Image',destfile);
cv2.waitKey(0);