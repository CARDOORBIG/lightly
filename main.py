# main.py

from tkinter import Tk
from gui_app import YOLOv8_GUI
import ctypes

if __name__ == '__main__':
    # --- DPI Awareness for sharper GUI on Windows ---
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    root = Tk()
    app = YOLOv8_GUI(root)
    root.mainloop()