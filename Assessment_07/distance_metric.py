"""Obstacle-free distances for the existing 8-connected grid."""
import numpy as np

METRICS=('euclidean','octile')

def octile(dx,dy):
    x,y=np.abs(dx),np.abs(dy)
    return np.maximum(x,y)+(np.sqrt(2.0)-1.0)*np.minimum(x,y)

def bridge_distance(dx,dy,metric):
    return np.hypot(dx,dy) if metric=='euclidean' else octile(dx,dy)
