# config.py

# --- Configuration Constants ---
WINDOW_TITLE = "YOLOv8 Vision Inspector"
VB_WINDOW_TITLES = ["InspectEnter", "VB", "YourVBAppTitle"]
VB_EXE_PATH = r""
WINDOW_W, WINDOW_H = 1366, 800
LIVE_LEFT_RATIO = 0.85

# 🟢 FIXED: Use Chinese colon (：) for path consistency
MODEL_MONITOR_PATH = r"\\thserver11\制造部\暂存：每周五下班前清空（TEMP：CLEAR EVERY FRIDAY）\!! aze\RX\DA\Work\File Model"
MONITOR_INTERVAL_MS = 2000
# 🟢 FIXED: Use Chinese colon (：) for path consistency
EXCEL_LOG_ROOT = r"\\thserver11\制造部\暂存：每周五下班前清空（TEMP：CLEAR EVERY FRIDAY）\!! aze\RX\DA\PP Tool\400G QSFP DR4\COC\Excel"

# --- Theme Configuration ---
THEMES = {
    "Dark Gray": {
        "BG": "#1e1e1e", "FRAME": "#2d2d2d", "WIDGET_BG": "#3c3c3c",
        "FG": "#d4d4d4", "BTN": "#007acc", "BTN_HOVER": "#009cff",
        "ACCENT": "#cccccc", "TOOLBAR_HEADER_FG": "#569cd6"
    },
    "Olive Green": {
        "BG": "#2C3E25", "FRAME": "#3A4D39", "WIDGET_BG": "#4F6F52",
        "FG": "#E8DFCA", "BTN": "#739072", "BTN_HOVER": "#86A789",
        "ACCENT": "#D2E3C8", "TOOLBAR_HEADER_FG": "#A0D8B3"
    },
    "Cosmic Purple": {
        "BG": "#211951", "FRAME": "#150051", "WIDGET_BG": "#35155D",
        "FG": "#F3F8FF", "BTN": "#836FFF", "BTN_HOVER": "#A28BFF",
        "ACCENT": "#C6B5FF", "TOOLBAR_HEADER_FG": "#A3D8FF"
    }
}

# --- Global Color & Font Variables ---
THEME_COLOR_BG = ""
THEME_COLOR_FRAME = ""
THEME_COLOR_WIDGET_BG = ""
THEME_COLOR_FG = ""
THEME_COLOR_BTN = ""
THEME_COLOR_BTN_HOVER = ""
THEME_COLOR_ACCENT = ""
COLOR_TOOLBAR_HEADER_FG = ""
COLOR_BOX_NG = "#ff4d4d"
COLOR_BOX_CREATE = "#ff8c00"
COLOR_STATUS_PASS = "green"
COLOR_STATUS_NG = "red"
COLOR_SAVE_DONE = "lime green"
FONT_BODY = ('Segoe UI', 10)
FONT_BOLD = ('Segoe UI', 10, 'bold')
FONT_HEADER = ('Segoe UI', 12, 'bold')
FONT_TOOLBAR_HEADER = ('Segoe UI', 9, 'bold')
FONT_STATUS_BAR = ('Segoe UI', 9)


# --- Translation Dictionary ---
TRANSLATIONS = {
    "en": {
        "File": "File", "Load Model": "Load Model", "Open Dir": "Open Dir",
        "Exit": "Exit", "Setting": "Setting", "User": "User", "Login Engineer": "Login Engineer",
        "Login Operator": "Login Operator", "Logout": "Logout", "Language": "Language", "Change Password": "Change Password",
        "Reset Defaults": "Reset Defaults", "VIEW": "VIEW", "Prev": "Prev", "Next": "Next", "Center & Fit": "Center & Fit",
        "CAMERA": "CAMERA", "Toggle Cam": "Toggle Cam", "Select Cam": "Select Cam", "Capture": "Capture",
        "File List": "File List", "Detections": "Detections", "Settings": "Settings",
        "Confidence Threshold": "Confidence Threshold", "Box Thickness": "Box Thickness", "Class Filters": "Class Filters",
        "Detection Resolution": "Detection Resolution", "Frame Skipping": "Frame Skipping",
        "Status: Idle": "Status: Idle", "Model: None": "Model: None",
        "OK": "OK", "Cancel": "Cancel",
        "Login": "Login", "User ID:": "User ID:", "Password:": "Password:",
        "Login Successful": "Login Successful", "Welcome": "Welcome",
        "Login Failed": "Login Failed", "Invalid ID or password.": "Invalid ID or password.",
        "Logged Out": "Logged Out", "You have been logged out.": "You have been logged out.",
        "User: {}": "User: {}", "User: None": "User: None", "Theme": "Theme",
        "Change Color": "Change Color", "Apply & Close": "Apply & Close",
        "Class Name:": "Class Name:", "Class Color:": "Class Color:", "Classes:": "Classes:",
        "Capture Error": "Capture Error", "Camera or video mode must be active to capture an image.": "Camera or video mode must be active to capture an image.",
        "Browse Order File Location": "Browse Order File Location", "Back": "Back"
    },
    "th": {
        "File": "ไฟล์", "Load Model": "โหลดโมเดล", "Open Dir": "เปิดโฟลเดอร์",
        "Exit": "ออก", "Setting": "ตั้งค่า", "User": "ผู้ใช้งาน", "Login Engineer": "เข้าสู่ระบบ (วิศวกร)",
        "Login Operator": "เข้าสู่ระบบ (ผู้ปฏิบัติงาน)", "Logout": "ออกจากระบบ", "Language": "ภาษา", "Change Password": "เปลี่ยนรหัสผ่าน",
        "Reset Defaults": "รีเซ็ตค่าเริ่มต้น", "VIEW": "มุมมอง", "Prev": "ก่อนหน้า", "Next": "ถัดไป", "Center & Fit": "จัดกลาง & พอดี",
        "CAMERA": "กล้อง", "Toggle Cam": "เปิด/ปิดกล้อง", "Select Cam": "เลือกกล้อง", "Capture": "จับภาพ",
        "File List": "รายการไฟล์", "Detections": "สิ่งที่ตรวจพบ", "Settings": "การตั้งค่า",
        "Confidence Threshold": "ค่าความมั่นใจ", "Box Thickness": "ความหนาเส้นกรอบ", "Class Filters": "ตัวกรองคลาส",
        "Detection Resolution": "ความละเอียดประมวลผล", "Frame Skipping": "ข้ามเฟรม",
        "Status: Idle": "สถานะ: ว่าง", "Model: None": "โมเดล: ไม่มี",
        "OK": "ตกลง", "Cancel": "ยกเลิก",
        "Login": "เข้าสู่ระบบ", "User ID:": "รหัสผู้ใช้:", "Password:": "รหัสผ่าน:",
        "Login Successful": "เข้าสู่ระบบสำเร็จ", "Welcome": "ยินดีต้อนรับ",
        "Login Failed": "เข้าสู่ระบบล้มเหลว", "รหัสผู้ใช้หรือรหัสผ่านไม่ถูกต้อง": "รหัสผู้ใช้หรือรหัสผ่านไม่ถูกต้อง",
        "Logged Out": "ออกจากระบบแล้ว", "You have been logged out.": "คุณได้ออกจากระบบแล้ว",
        "User: {}": "ผู้ใช้: {}", "User: None": "ผู้ใช้: ไม่มี", "Theme": "ธีม",
        "Change Color": "เปลี่ยนสี", "Apply & Close": "ใช้และปิด",
        "Class Name:": "ชื่อคลาส:", "Class Color:": "สีคลาส:", "Classes:": "คลาส:",
        "Capture Error": "ข้อผิดพลาดในการจับภาพ", "Camera or video mode must be active to capture an image.": "ต้องอยู่ในโหมดกล้องหรือวิดีโอเพื่อจับภาพ",
        "Browse Order File Location": "เลือกที่อยู่ไฟล์ Order", "Back": "กลับ"
    },
    "zh": {
        "File": "文件", "Load Model": "加载模型", "Open Dir": "打开目录",
        "Exit": "退出", "Setting": "设置", "User": "用户", "Login Engineer": "工程师登录",
        "Login Operator": "操作员登录", "Logout": "登出", "Language": "语言", "Change Password": "更改密码",
        "Reset Defaults": "恢复默认设置", "VIEW": "视图", "Prev": "上一个", "Next": "下一个", "Center & Fit": "居中并适应",
        "CAMERA": "相机", "Toggle Cam": "切换相机", "Select Cam": "选择相机", "Capture": "捕获",
        "File List": "文件列表", "Detections": "检测结果", "Settings": "设置",
        "Confidence Threshold": "置信度阈值", "Box Thickness": "框线厚度", "Class Filters": "类别过滤器",
        "Detection Resolution": "检测分辨率", "Frame Skipping": "跳帧",
        "Status: Idle": "状态: 空闲", "Model: None": "模型: 无",
        "OK": "确定", "Cancel": "取消",
        "Login": "登录", "User ID:": "用户ID:", "Password:": "密码:",
        "Login Successful": "登录成功", "Welcome": "欢迎",
        "Login Failed": "登录失败", "无效的ID或密码.": "无效的ID或密码。",
        "Logged Out": "已登出", "You have been logged out.": "您已登出。",
        "User: {}": "用户: {}", "User: None": "用户: 无", "Theme": "主题",
        "Change Color": "更改颜色", "Apply & Close": "应用并关闭",
        "Class Name:": "类别名称:", "Class Color:": "类别颜色:", "Classes:": "类别:",
        "Capture Error": "捕获错误", "Camera or video mode must be active to capture an image.": "必须激活相机或视频模式才能捕获图像。",
        "Browse Order File Location": "浏览订单文件位置", "Back": "返回"
    }
}