# main.py
import sys
from PyQt6.QtWidgets import QApplication

# 组装模块
from core.digital_life import DigitalLife
from ui.main_window import MainWindow

if __name__ == "__main__":
    # 1. 初始化 Qt 引擎
    app = QApplication(sys.argv)
    
    # 2. 实例化核心肉体
    my_sprite = DigitalLife("小电")
    
    # 3. 将肉体穿上 UI 皮囊
    window = MainWindow(my_sprite)
    window.show()
    
    # 4. 移交控制权，宇宙大爆炸启动！
    sys.exit(app.exec())