# utils.py

import os
import re
import time
import unicodedata
from pathlib import Path
from tkinter import Tk, messagebox
import cv2
import pandas as pd

try:
    import openpyxl
except ImportError:
    openpyxl = None

from config import EXCEL_LOG_ROOT

# --- Helper Functions & Constants ---

RESERVED_NAMES = {"CON", "PRN", "AUX", "NUL", "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9", "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"}

CATEGORY_TO_TOOL = {
    "ASM Pick": "F25-DA-A6-COC",
    "ASM Bond": "F25-DA-A6-COC",
    "Datacon": "DATACON-COC",
    "TX SM": "TX SM"
}
DEFAULT_TOOL_PART = "-"

def _fourcc_to_str(v):
    v = int(v)
    return "".join([chr((v >> (8 * i)) & 0xFF) for i in range(4)])

def open_capture_best(cam_idx=0, w=1920, h=1080, fps=60):
    cap = cv2.VideoCapture(cam_idx, cv2.CAP_DSHOW)
    preferred = ['YUY2', 'YUYV', 'NV12', 'MJPG']
    ok = False
    got = {'w': None, 'h': None, 'fps': None, 'fourcc': None}
    for fcc in preferred:
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*fcc))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
        cap.set(cv2.CAP_PROP_FPS, fps)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        got['w'] = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        got['h'] = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        got['fps'] = cap.get(cv2.CAP_PROP_FPS) or 0.0
        if got['fps'] <= 1:
            got['fps'] = float(fps)
        got['fourcc'] = _fourcc_to_str(cap.get(cv2.CAP_PROP_FOURCC))
        if got['w'] == w and got['h'] == h:
            print(f"[OK] FOURCC={got['fourcc']} {got['w']}x{got['h']} @{got['fps']:.1f}fps")
            ok = True
            break
        else:
            print(f"[TRY] {fcc} → negotiated as {got['fourcc']} {got['w']}x{got['h']} @{got['fps']:.1f}fps")
    if not ok:
        print("[WARN] Camera did not accept preferred settings—using negotiated values instead.")
    return cap, got

def _clean_component(name: str) -> str:
    """Sanitizes a single component of a path."""
    name = ''.join(ch for ch in name if unicodedata.category(ch) not in ('Cc', 'Cf'))
    name = re.sub(r'[<>:"/\\|?*]', '_', name)
    name = name.rstrip(' .')
    if name.upper() in RESERVED_NAMES:
        name = f'_{name}'
    return name or '_'

def sanitize_windows_path(path: str) -> str:
    """Sanitizes a full Windows path, including UNC paths."""
    if path.startswith('\\\\'):
        parts = path.split('\\')
        if len(parts) < 4: return path
        prefix = '\\\\' + parts[2] + '\\' + parts[3]
        rest = [_clean_component(p) for p in parts[4:] if p != '']
        return prefix + ('\\' + '\\'.join(rest) if rest else '')
    drive, tail = os.path.splitdrive(path)
    comps = [_clean_component(p) for p in tail.split('\\') if p != '']
    return (drive + ('\\' if drive else '')) + '\\'.join(comps)

def safe_makedirs(path: str):
    """Creates a directory structure safely after sanitizing the path."""
    spath = sanitize_windows_path(path)
    Path(spath).mkdir(parents=True, exist_ok=True)
    return spath

def is_file_open(file_path):
    """Checks if a file is currently open and locked by another process."""
    if not os.path.exists(file_path): return False
    try:
        os.rename(file_path, file_path)
        return False
    except OSError:
        return True

def merge_temp_to_main(excel_file, temp_file):
    """Merges a temporary Excel log into the main daily log file."""
    if not os.path.exists(temp_file):
        return

    while is_file_open(excel_file):
        root = Tk()
        root.withdraw()
        messagebox.showwarning("File Locked", f"File {excel_file} is open.\nPlease close it before the program can merge the logs.")
        root.destroy()
        time.sleep(2)

    try:
        temp_df = pd.read_excel(temp_file)
        if os.path.exists(excel_file):
            main_df = pd.read_excel(excel_file)
            main_df = pd.concat([main_df, temp_df], ignore_index=True)
        else:
            main_df = temp_df

        main_df.to_excel(excel_file, index=False)
        os.remove(temp_file)
        print(f"Successfully merged temp log to {excel_file}")
    except Exception as e:
        print(f"Error merging excel files: {e}")
        messagebox.showerror("Merge Log Error",
                             f"Error merging log files.\nSource: {temp_file}\nDestination: {excel_file}\nError: {e}")

def save_to_temp_excel(timestamp, emp_code, machine_code, tool_part_number,
                       image_path, department, shift, pp_tool_category, base_dir):
    """Saves a new log entry to a temporary Excel file and triggers a merge."""
    log_folder = os.path.join(EXCEL_LOG_ROOT)
    safe_makedirs(log_folder)

    today_str = pd.Timestamp.now().strftime("%Y%m%d")
    excel_file = os.path.join(log_folder, f"log_{today_str}.xlsx")
    temp_file  = os.path.join(log_folder, "temp_log.xlsx")

    cols = ['Datetime', 'Employee Code', 'Machine Code', 'Tool Part Number',
            'Image Path', 'Department', 'Shift', 'Material', 'Function', 'Model',
            'PP Tool Category']

    df = pd.DataFrame(columns=cols)
    if os.path.exists(temp_file):
        try:
            df = pd.read_excel(temp_file)
            for c in cols:
                if c not in df.columns:
                    df[c] = None
        except Exception as e:
            print(f"Error reading temp file {temp_file}: {e}. Creating a new one.")
            try:
                os.remove(temp_file)
            except OSError:
                pass

    new_row = {
        'Datetime': timestamp,
        'Employee Code': emp_code,
        'Machine Code': machine_code,
        'Tool Part Number': tool_part_number,
        'Image Path': sanitize_windows_path(str(image_path)).replace('/', '\\').strip(),
        'Department': department,
        'Shift': shift,
        'Material': 'COC',
        'Function': 'Tool Inspect',
        'Model': '400G QSFP DR4',
        'PP Tool Category': pp_tool_category
    }

    df_new_row = pd.DataFrame([new_row])
    df = pd.concat([df, df_new_row], ignore_index=True)

    try:
        df.to_excel(temp_file, index=False)
        merge_temp_to_main(excel_file, temp_file)
    except Exception as e:
        print(f"Error saving to temp excel or merging: {e}")
        messagebox.showerror("Save Log Error",
                             f"Failed to save log to {temp_file} or merge to {excel_file}.\nError: {e}")