"""
财智通桌面应用入口
PyInstaller 打包后双击启动
"""
import os
import sys
import logging
import threading
import webbrowser
import uvicorn


def setup_logging():
    """配置日志：同时输出到控制台和文件"""
    log_dir = None
    if getattr(sys, 'frozen', False):
        log_dir = os.path.join(os.environ.get('APPDATA', os.path.expanduser('~')), '财智通', 'logs')
    else:
        log_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'logs')
    os.makedirs(log_dir, exist_ok=True)

    log_file = os.path.join(log_dir, 'backend.log')
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_file, encoding='utf-8')
        ]
    )
    return log_file


def open_browser():
    import time
    time.sleep(1.5)
    webbrowser.open("http://127.0.0.1:8000")


def main():
    # PyInstaller 打包后：数据目录用 %APPDATA%/财智通，静态文件用 sys._MEIPASS
    if getattr(sys, 'frozen', False):
        app_data = os.path.join(os.environ.get('APPDATA', os.path.expanduser('~')), '财智通')
        os.makedirs(app_data, exist_ok=True)
        os.chdir(app_data)

    log_file = setup_logging()

    print("=" * 50)
    print("  财智通 v1.3.0 — 智能金融数据分析软件")
    print("  后端启动中... http://127.0.0.1:8000")
    print(f"  日志文件: {log_file}")
    print("=" * 50)

    logging.getLogger(__name__).info(f"后端启动，日志文件: {log_file}")

    threading.Thread(target=open_browser, daemon=True).start()

    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        log_level="info",
    )


if __name__ == "__main__":
    main()
