"""
财智通 Electron 后端打包脚本
构建 backend-dist/财智通后端.exe（包含前端静态文件）
用法: python build-backend.py
"""
import os
import sys
import shutil
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(ROOT, "frontend")
BACKEND_DIR = os.path.join(ROOT, "backend")
DIST_DIR = os.path.join(ROOT, "backend-dist")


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

    # 3. PyInstaller 打包（包含前端静态文件）
    dist_frontend = os.path.join(FRONTEND_DIR, "dist")
    static_arg = f"--add-data={dist_frontend};frontend/dist" if sys.platform == "win32" else f"--add-data={dist_frontend}:frontend/dist"

    pyinstaller_args = [
        sys.executable, "-m", "PyInstaller",
        "--name=财智通后端",
        "--onefile",
        "--console",
        f"--distpath={DIST_DIR}",
        f"--workpath={os.path.join(ROOT, 'build-tmp')}",
        f"--paths={BACKEND_DIR}",
        # akshare 全家桶
        "--collect-all=akshare",
        # 数据库和ORM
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
        # app 核心
        "--hidden-import=app",
        "--hidden-import=app.main",
        "--hidden-import=app.config",
        "--hidden-import=app.database",
        # app.models
        "--hidden-import=app.models",
        "--hidden-import=app.models.company",
        "--hidden-import=app.models.financial",
        "--hidden-import=app.models.alert",
        "--hidden-import=app.models.holding",
        # app.api
        "--hidden-import=app.api",
        "--hidden-import=app.api.companies",
        "--hidden-import=app.api.analysis",
        "--hidden-import=app.api.alerts",
        "--hidden-import=app.api.scheduler",
        "--hidden-import=app.api.ai",
        "--hidden-import=app.api.market",
        "--hidden-import=app.api.holdings",
        "--hidden-import=app.api.fundflow",
        "--hidden-import=app.api.dragontiger",
        "--hidden-import=app.api.screener",
        "--hidden-import=app.api.backtest",
        "--hidden-import=app.api.papertrade",
        "--hidden-import=app.api.fundmanager",
        "--hidden-import=app.api.marketdata",
        "--hidden-import=app.api.riskcontrol",
        "--hidden-import=app.api.advanced",
        # app.services
        "--hidden-import=app.services",
        "--hidden-import=app.services.scheduler",
        "--hidden-import=app.services.advanced_analyzer",
        "--hidden-import=app.services.ai",
        "--hidden-import=app.services.alerts",
        "--hidden-import=app.services.alerts.monitor",
        "--hidden-import=app.services.alerts.rules",
        "--hidden-import=app.services.analysis",
        "--hidden-import=app.services.analysis.valuation",
        "--hidden-import=app.services.analysis.solvency",
        "--hidden-import=app.services.analysis.growth",
        "--hidden-import=app.services.analysis.profitability",
        "--hidden-import=app.services.analysis.technical",
        "--hidden-import=app.services.backtest",
        "--hidden-import=app.services.backtest.engine",
        "--hidden-import=app.services.fund_manager",
        "--hidden-import=app.services.fund_manager.decision",
        "--hidden-import=app.services.fund_manager.performance",
        "--hidden-import=app.services.fund_manager.workflow",
        "--hidden-import=app.services.fund_manager.intelligence",
        "--hidden-import=app.services.information",
        "--hidden-import=app.services.scrapers",
        "--hidden-import=app.services.scrapers.base",
        "--hidden-import=app.services.scrapers.a_share",
        "--hidden-import=app.services.scrapers.us_stock",
        "--hidden-import=app.services.scrapers.hk_stock",
        # app.utils
        "--hidden-import=app.utils",
        "--hidden-import=app.utils.validators",
        "--hidden-import=app.utils.financial_math",
        static_arg,
        os.path.join(BACKEND_DIR, "run.py"),
    ]
    run(" ".join(pyinstaller_args), desc="PyInstaller 打包后端")

    # 4. 清理临时文件
    spec_file = os.path.join(ROOT, "财智通后端.spec")
    build_tmp = os.path.join(ROOT, "build-tmp")
    for p in [spec_file, build_tmp]:
        if os.path.isfile(p):
            os.remove(p)
        elif os.path.isdir(p):
            shutil.rmtree(p)

    print(f"\n打包完成！输出: {os.path.join(DIST_DIR, '财智通后端.exe')}")
    print("接下来: cd electron && npm run build")


if __name__ == "__main__":
    main()
