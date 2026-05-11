"""生成财智通项目进度报告 DOCX 文件"""
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import datetime

doc = Document()

# 页面设置
for section in doc.sections:
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

style = doc.styles['Normal']
font = style.font
font.name = '微软雅黑'
font.size = Pt(11)
style.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')


def set_cell_shading(cell, color):
    shading = OxmlElement('w:shd')
    shading.set(qn('w:fill'), color)
    shading.set(qn('w:val'), 'clear')
    cell._tc.get_or_add_tcPr().append(shading)


def add_table(doc, rows):
    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            cell = table.cell(i, j)
            cell.text = ''
            p = cell.paragraphs[0]
            run = p.add_run(str(text))
            run.font.name = '微软雅黑'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
            run.font.size = Pt(10)
            if i == 0:
                run.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)
                set_cell_shading(cell, '4f46e5')
            elif i % 2 == 0:
                set_cell_shading(cell, 'f1f5f9')
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return table


def add_text(doc, text, bold=False, color=None, size=Pt(11)):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = '微软雅黑'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    run.font.size = size
    if bold:
        run.bold = True
    if color:
        run.font.color.rgb = color
    return p


def add_heading_cn(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.name = '微软雅黑'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    return h


# ===================== 封面 =====================
doc.add_paragraph()
doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('财  智  通')
run.font.size = Pt(36)
run.bold = True
run.font.color.rgb = RGBColor(0x4f, 0x46, 0xe5)
run.font.name = '微软雅黑'
run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('智能金融数据分析软件')
run.font.size = Pt(18)
run.font.color.rgb = RGBColor(0x64, 0x74, 0x8b)
run.font.name = '微软雅黑'
run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('版本 v1.2.0 | 项目进度报告')
run.font.size = Pt(14)
run.font.color.rgb = RGBColor(0x47, 0x56, 0x69)
run.font.name = '微软雅黑'
run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('更新日期：' + datetime.date.today().strftime('%Y年%m月%d日'))
run.font.size = Pt(12)
run.font.color.rgb = RGBColor(0x94, 0xa3, 0xb8)
run.font.name = '微软雅黑'
run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

doc.add_page_break()

# ===================== 一、项目概况 =====================
add_heading_cn(doc, '一、项目概况', level=1)

add_text(doc, '财智通是一款面向个人投资者的智能金融数据分析桌面软件，覆盖A股、美股、港股三大市场，提供50+金融指标分析、技术面分析（MA/EMA/MACD/RSI/KDJ）、杜邦分析、Altman Z-Score破产预测模型、8种风险预警规则，并集成DeepSeek AI大模型提供智能投资分析和对话式问答。', size=Pt(11))

add_table(doc, [
    ['层级', '技术栈', '说明'],
    ['前端', 'Vue 3 + TypeScript + Element Plus', 'SPA单页应用，ECharts可视化'],
    ['后端', 'Python + FastAPI + SQLAlchemy', '异步API，APScheduler定时任务'],
    ['AI', 'DeepSeek (OpenAI兼容)', '对话、分析、报告生成'],
    ['数据库', 'SQLite (异步)', '公司信息、财务数据、预警记录'],
    ['桌面', 'Electron 28', '跨平台桌面端，系统托盘'],
    ['数据源', 'akshare + yfinance', 'A股/港股/美股实时+历史数据'],
])

doc.add_paragraph()

# ===================== 二、整体进度 =====================
add_heading_cn(doc, '二、整体进度概览', level=1)

add_table(doc, [
    ['模块', '完成度', '状态', '说明'],
    ['后端API服务', '100%', '完成', '6组API路由，30+端点'],
    ['金融计算引擎', '100%', '完成', '50+指标，19项单元测试全部通过'],
    ['数据采集系统', '100%', '完成', 'A股/美股/港股三市场采集器'],
    ['前端页面（6页）', '100%', '完成', '仪表盘/Analysis/Alerts/AI/Settings/Test'],
    ['AI分析模块', '100%', '新增', 'DeepSeek集成，对话+分析+报告'],
    ['Electron桌面端', '100%', '完成', '菜单栏、系统托盘、窗口管理'],
    ['定时调度系统', '100%', '完成', '3个定时任务，可调度的数据采集'],
    ['AI前端页面', '100%', '新增', '对话区+一键分析+组合报告'],
    ['港股财务数据', '70%', '部分', '行情OK，财务报表需额外数据源'],
    ['真实数据验证', '60%', '待验证', '部分图表使用模拟数据'],
])

doc.add_paragraph()

# ===================== 三、已完成功能详细清单 =====================
add_heading_cn(doc, '三、已完成功能详细清单', level=1)

add_heading_cn(doc, '3.1 后端API服务', level=2)
add_table(doc, [
    ['API模块', '端点', '功能说明'],
    ['公司信息', 'GET /api/companies/*', '市场列表、公司信息、实时行情、财务数据、历史K线、股票列表'],
    ['金融分析', 'POST /api/analysis/*', '估值/盈利/偿债/成长/技术/综合分析/Z-Score/杜邦分析（8项）'],
    ['风险预警', 'GET+POST /api/alerts/*', '8条预警规则、手动检查、历史记录、统计、清空'],
    ['定时任务', 'GET+POST /api/scheduler/*', '状态、启停、监控列表增删、执行日志'],
    ['AI分析', 'GET+POST /api/ai/*', '状态、密钥配置、对话、流式对话、股票分析、投资报告'],
])

doc.add_paragraph()

add_heading_cn(doc, '3.2 金融计算引擎（financial_math.py - 19项测试全部通过）', level=2)
items = [
    ('估值指标：', 'PE(市盈率)、PB(市净率)、PS(市销率)、EV/EBITDA、DCF现金流折现模型'),
    ('盈利指标：', 'ROE(净资产收益率)、ROA(总资产收益率)、毛利率、净利率、杜邦分析分解'),
    ('偿债指标：', '资产负债率、流动比率、速动比率、利息保障倍数'),
    ('成长指标：', '营收增长率、净利润增长率、CAGR复合年增长率'),
    ('技术指标：', 'MA(5/10/20)、EMA(12/26)、MACD、RSI(14)、KDJ(9)'),
    ('风控模型：', 'Altman Z-Score五因子破产预测、综合风险评分(0-100)'),
]
for label, desc in items:
    p = doc.add_paragraph()
    r = p.add_run(label)
    r.bold = True
    r.font.name = '微软雅黑'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    r2 = p.add_run(desc)
    r2.font.name = '微软雅黑'
    r2._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

doc.add_paragraph()

add_heading_cn(doc, '3.3 前端6个页面', level=2)
add_table(doc, [
    ['页面', '路由', '核心功能'],
    ['总览仪表盘', '/', '4个统计卡片、快速股票查询、价格走势图、预警分布饼图、市场总览图、功能快捷入口'],
    ['金融分析中心', '/analysis', '雷达图、Z-Score仪表盘、PE/PB/ROE迷你仪表、K线图+MA均线、MACD/RSI图、量价图、综合评级'],
    ['风险预警中心', '/alerts', '4个统计卡片、手动检测、预警分布饼图、8条规则库、预警历史时间线、趋势图'],
    ['AI智能分析', '/ai (新增)', 'AI对话聊天区、快速提问、DeepSeek密钥配置、一键AI综合分析、投资组合周/月报告'],
    ['定时任务管理', '/settings', '调度器状态/启停、3个定时Job列表、自选股监控管理、任务执行日志'],
    ['测试页', '/test', 'Vue功能验证计数器'],
])

doc.add_paragraph()

add_heading_cn(doc, '3.4 AI分析模块（v1.2.0 新增）', level=2)
add_table(doc, [
    ['功能', 'API端点', '说明'],
    ['服务状态', 'GET /api/ai/status', '检查AI服务是否可用'],
    ['密钥配置', 'POST /api/ai/config', '动态配置DeepSeek API密钥'],
    ['AI对话', 'POST /api/ai/chat', '金融问答，支持多轮对话历史'],
    ['流式对话', 'POST /api/ai/chat/stream', 'SSE流式输出，实时显示AI回复'],
    ['股票分析', 'POST /api/ai/analyze', '结合财务数据+技术指标，输出结构化JSON分析'],
    ['报告生成', 'POST /api/ai/report', '根据投资组合生成周度/月度分析报告'],
])

doc.add_paragraph()

add_heading_cn(doc, '3.5 数据采集系统', level=2)
add_table(doc, [
    ['市场', '采集器', '数据源', '能力'],
    ['A股', 'AShareScraper', 'akshare', '公司信息、财务指标、实时行情、历史K线、股票列表'],
    ['美股', 'USStockScraper', 'yfinance', '公司信息、财报三表、实时行情、历史K线、市场数据'],
    ['港股', 'HKStockScraper', 'akshare', '公司信息、实时行情、历史K线（财务数据待补充）'],
])

doc.add_paragraph()

# ===================== 四、AI功能说明 =====================
add_heading_cn(doc, '四、DeepSeek AI 集成说明', level=1)

add_text(doc, '财智通 v1.2.0 集成了DeepSeek大语言模型（deepseek-chat），使用OpenAI兼容API接口。用户只需在AI分析页面输入DeepSeek API密钥即可激活AI功能。', size=Pt(11))

p = doc.add_paragraph()
r = p.add_run('获取密钥：')
r.bold = True
r.font.name = '微软雅黑'
r._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
r2 = p.add_run('访问 platform.deepseek.com 注册并创建API Key（格式：sk-xxxx）')
r2.font.name = '微软雅黑'
r2._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

p = doc.add_paragraph()
r = p.add_run('AI对话：')
r.bold = True
r.font.name = '微软雅黑'
r._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
r2 = p.add_run('支持金融知识问答，覆盖估值、技术分析、财务解读、市场策略等领域')
r2.font.name = '微软雅黑'
r2._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

p = doc.add_paragraph()
r = p.add_run('一键分析：')
r.bold = True
r.font.name = '微软雅黑'
r._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
r2 = p.add_run('输入股票代码+名称，AI自动输出估值分析、盈利分析、风险分析、技术面分析、1-10分综合评分、投资建议、风险提示')
r2.font.name = '微软雅黑'
r2._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

p = doc.add_paragraph()
r = p.add_run('组合报告：')
r.bold = True
r.font.name = '微软雅黑'
r._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
r2 = p.add_run('根据持仓组合生成周度或月度投资报告，包含每个标的的持有/增持/减持建议、市场展望、风险评估')
r2.font.name = '微软雅黑'
r2._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

doc.add_paragraph()

# ===================== 五、项目结构 =====================
add_heading_cn(doc, '五、项目文件结构', level=1)

tree_text = """finance-master/
|-- backend/
|   |-- app/
|   |   |-- main.py              FastAPI 入口
|   |   |-- config.py            配置管理
|   |   |-- database.py          数据库连接
|   |   |-- api/
|   |   |   |-- companies.py     公司信息API
|   |   |   |-- analysis.py      金融分析API
|   |   |   |-- alerts.py        风险预警API
|   |   |   |-- scheduler.py     定时任务API
|   |   |   +-- ai.py            AI分析API (新增)
|   |   |-- models/              ORM数据模型
|   |   |-- services/
|   |   |   |-- ai/__init__.py   DeepSeek AI服务 (新增)
|   |   |   |-- alerts/          预警规则+监控
|   |   |   |-- analysis/        5大分析服务
|   |   |   |-- scrapers/        3市场数据采集
|   |   |   +-- scheduler.py     定时调度器
|   |   +-- utils/
|   |       |-- financial_math.py 金融计算库(50+函数)
|   |       +-- validators.py     数据校验
|   +-- tests/                   19项单元测试
|-- frontend/src/
|   |-- App.vue                  全局布局+侧边栏
|   |-- api/index.ts             API接口封装 (更新)
|   |-- router/index.ts          路由配置 (更新)
|   |-- types/index.ts           类型定义 (更新)
|   +-- views/
|       |-- Dashboard.vue        总览仪表盘
|       |-- Analysis.vue         金融分析中心
|       |-- Alerts.vue           风险预警中心
|       |-- AIAnalysis.vue       AI分析页 (新增)
|       +-- Settings.vue         定时任务管理
|-- electron/
|   |-- main.js                  Electron主进程 (增强)
|   +-- package.json
|-- data/                        SQLite数据库
|-- docs/API.md                  API文档 (更新)
+-- scripts/                     脚本工具"""

p = doc.add_paragraph()
r = p.add_run(tree_text)
r.font.name = 'Consolas'
r.font.size = Pt(9)

doc.add_paragraph()

# ===================== 六、待改进事项 =====================
add_heading_cn(doc, '六、待改进事项', level=1)

add_table(doc, [
    ['优先级', '事项', '当前状态', '影响范围'],
    ['高', '港股财务数据完善', 'get_financial_data()返回占位消息', '港股基本面分析不可用'],
    ['高', '模拟数据替换', 'Dashboard市场总览、Alerts趋势图使用随机数', '图表数据不真实'],
    ['中', 'Z-Score计算优化', 'EBIT用net_income近似，retained_earnings=0', '破产预测精度'],
    ['中', '用户认证系统', 'JWT配置存在但未实际启用', '多用户场景安全性'],
    ['中', '报表导出功能', '无PDF/Excel导出', '分析结果不可离线使用'],
    ['低', '单元测试覆盖', '仅覆盖financial_math.py（19项）', 'API和服务层无测试'],
    ['低', '前端响应式优化', '移动端适配未做', '仅桌面端可用'],
    ['低', '国际化(i18n)', '仅支持中文', '非中文用户无法使用'],
])

doc.add_paragraph()

# ===================== 七、启动方式 =====================
add_heading_cn(doc, '七、启动方式', level=1)

p = doc.add_paragraph()
r = p.add_run('后端服务：')
r.bold = True
r.font.name = '微软雅黑'
r._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
p = doc.add_paragraph()
r = p.add_run('cd /e/finance-master/backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000')
r.font.name = 'Consolas'
r.font.size = Pt(9)

p = doc.add_paragraph()
r = p.add_run('前端服务：')
r.bold = True
r.font.name = '微软雅黑'
r._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
p = doc.add_paragraph()
r = p.add_run('cd /e/finance-master/frontend && npx vite --port 5173')
r.font.name = 'Consolas'
r.font.size = Pt(9)

p = doc.add_paragraph()
r = p.add_run('Electron桌面端：')
r.bold = True
r.font.name = '微软雅黑'
r._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
p = doc.add_paragraph()
r = p.add_run('cd /e/finance-master/electron && npm run dev')
r.font.name = 'Consolas'
r.font.size = Pt(9)

p = doc.add_paragraph()
r = p.add_run('访问地址：')
r.bold = True
r.font.name = '微软雅黑'
r._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
r2 = p.add_run('  http://localhost:5173 （前端）| http://localhost:8000/docs （API文档）')
r2.font.name = '微软雅黑'
r2._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

doc.add_paragraph()

# ===================== 八、测试验证 =====================
add_heading_cn(doc, '八、测试验证', level=1)

add_table(doc, [
    ['测试项', '结果', '说明'],
    ['后端单元测试', '19/19 通过', 'financial_math.py 全部函数测试通过'],
    ['前端构建', '成功', '2221模块转换，无编译错误'],
    ['AI模块导入', '通过', '所有Python模块正确导入'],
    ['API路由注册', '通过', '30+端点全部正确注册（含6个AI端点）'],
    ['调度器启动', '通过', '3个定时Job正常调度'],
    ['前端路由', '通过', '6条路由全部正常（含/ai新路由）'],
])

doc.add_paragraph()

# 页脚
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run('本文档由系统自动生成 | 生成日期：' + datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S') + ' | 项目版本：v1.2.0')
r.font.size = Pt(9)
r.font.color.rgb = RGBColor(0x94, 0xa3, 0xb8)
r.font.name = '微软雅黑'
r._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

# 保存
output_path = r'C:\Users\吴天鹏\Desktop\财智通项目进度报告_v1.2.0.docx'
doc.save(output_path)
print('OK: ' + output_path)
