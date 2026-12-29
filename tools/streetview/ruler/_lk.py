"""Shared by the ruler tools: load ../likeness.py for a test-set folder (it reads the folder from sys.argv when imported)."""
import os, sys
def likeness(d):
    keep = sys.argv; sys.argv = [keep[0], d, 'x']; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    import likeness as L
    sys.argv = keep; os.makedirs(d + '/ruler', exist_ok=True); return L
