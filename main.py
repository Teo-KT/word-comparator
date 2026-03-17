"""
워드 문서 비교기 - 진입점
"""

import sys
from pathlib import Path

# PyInstaller 번들 시 루트 경로 추가
if getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(sys.executable).parent))

from gui.main_window import MainWindow


def main():
    app = MainWindow()
    app.run()


if __name__ == "__main__":
    main()
