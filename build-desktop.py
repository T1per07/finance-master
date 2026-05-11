"""
财智通桌面应用打包脚本
用法: python build-desktop.py
输出: dist/财智通.exe
"""
import os
import sys
import shutil
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(ROOT, "frontend")
BACKEND_DIR = os.path.join(ROOT, "backend")
DIST_DIR = os.path.join(ROOT, "dist-desktop")


def run(cmd, cwd=None, desc=""):
    print(f"\n>>> {desc or cmd}")
    result = subprocess.run(cmd, shell=True, cwd=cwd)
    if result.returncode != 0:
        print(f"错误: {desc} 失败 (exit {result.returncode})")
        sys.exit(1)


def main():
    # 1. 构建前端
    if os.path.isdir(FRONTEND_DIR):
        run("npm install", cwd=FRONTEND_DIR, desc="安装前端依赖")
        run("npm run build", cwd=FRONTEND_DIR, desc="构建前端 (Vite)")
        print("前端构建完成")

    # 2. 准备打包目录
    if os.path.isdir(DIST_DIR):
        shutil.rmtree(DIST_DIR)
    os.makedirs(DIST_DIR, exist_ok=True)

    # 3. PyInstaller 打包
    dist_frontend = os.path.join(FRONTEND_DIR, "dist")
    static_arg = f"--add-data={dist_frontend};frontend/dist" if sys.platform == "win32" else f"--add-data={dist_frontend}:frontend/dist"

    pyinstaller_args = [
        sys.executable, "-m", "PyInstaller",
        "--name=财智通",
        "--onefile",
        "--console",
        f"--distpath={DIST_DIR}",
        f"--workpath={os.path.join(ROOT, 'build-tmp')}",
        # akshare 复杂依赖全面收集
        "--collect-all=akshare",
        # 数据库
        "--hidden-import=sqlalchemy",
        "--hidden-import=aiosqlite",
        # 定时任务
        "--hidden-import=apscheduler",
        # uvicorn 全家
        "--hidden-import=uvicorn.logging",
        "--hidden-import=uvicorn.loops",
        "--hidden-import=uvicorn.loops.auto",
        "--hidden-import=uvicorn.protocols",
        "--hidden-import=uvicorn.protocols.http",
        "--hidden-import=uvicorn.protocols.http.auto",
        "--hidden-import=uvicorn.protocols.websockets",
        "--hidden-import=uvicorn.protocols.websockets.auto",
        "--hidden-import=uvicorn.lifespan",
        "--hidden-import=uvicorn.lifespan.on",
        # FastAPI + OpenAI
        "--collect-all=fastapi",
        "--collect-all=openai",
        static_arg,
        os.path.join(BACKEND_DIR, "run.py"),
    ]
    run(" ".join(pyinstaller_args), desc="PyInstaller 打包")

    # 4. 清理临时文件
    spec_file = os.path.join(ROOT, "财智通.spec")
    build_tmp = os.path.join(ROOT, "build-tmp")
    for p in [spec_file, build_tmp]:
        if os.path.isfile(p):
            os.remove(p)
        elif os.path.isdir(p):
            shutil.rmtree(p)

    print(f"\n打包完成！输出: {os.path.join(DIST_DIR, '财智通.exe')}")


if __name__ == "__main__":
    main()
