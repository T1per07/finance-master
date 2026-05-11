"""生成财智通功能现状与改进清单"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import datetime

doc = Document()

for section in doc.sections:
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

style = doc.styles['Normal']
style.font.name = '微软雅黑'
style.font.size = Pt(11)
style.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')


def set_cell_shading(cell, color):
    shading = OxmlElement('w:shd')
    shading.set(qn('w:fill'), color)
    shading.set(qn('w:val'), 'clear')
    cell._tc.get_or_add_tcPr().append(shading)


def add_table(doc, rows, col_colors=None):
    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = 'Table Grid'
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
            elif col_colors and j < len(col_colors) and col_colors[j]:
                set_cell_shading(cell, col_colors[j])
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return table


def h(doc, text, level=1):
    hd = doc.add_heading(text, level=level)
    for r in hd.runs:
        r.font.name = '微软雅黑'
        r._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    return hd


def p(doc, text, bold=False, size=Pt(11)):
    pg = doc.add_paragraph()
    r = pg.add_run(text)
    r.font.name = '微软雅黑'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    r.font.size = size
    if bold: r.bold = True
    return pg

# ===================== 封面 =====================
doc.add_paragraph()
doc.add_paragraph()
pg = doc.add_paragraph()
pg.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = pg.add_run('财智通 v1.2.0')
r.font.size = Pt(32)
r.bold = True
r.font.color.rgb = RGBColor(0x4f, 0x46, 0xe5)
r.font.name = '微软雅黑'
r._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

pg = doc.add_paragraph()
pg.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = pg.add_run('功能现状审计 & 改进方案')
r.font.size = Pt(18)
r.font.color.rgb = RGBColor(0x64, 0x74, 0x8b)
r.font.name = '微软雅黑'
r._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

doc.add_paragraph()
pg = doc.add_paragraph()
pg.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = pg.add_run(datetime.date.today().strftime('%Y年%m月%d日'))
r.font.size = Pt(12)
r.font.color.rgb = RGBColor(0x94, 0xa3, 0xb8)
r.font.name = '微软雅黑'
r._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

doc.add_page_break()

# ===================== 一、各页面功能审计 =====================
h(doc, '一、各页面功能真实状态审计', 1)

p(doc, '以下逐页列出每个UI元素的"数据来源"，标注【真实数据】或【模拟数据/硬编码】。', size=Pt(11))
doc.add_paragraph()

# --- Dashboard ---
h(doc, '1.1 总览仪表盘 /', 2)
add_table(doc, [
    ['UI元素', '数据来源', '状态', '问题'],
    ['4个统计卡片', '全部硬编码(3市场/50+指标/N规则/Z-Score)', '硬编码', '无实际意义，应改为实时数据'],
    ['快速股票查询', '调用api→scraper→akshare/yfinance', '真实数据', '正常'],
    ['股票价格展示', '同上，实时行情', '真实数据', '正常'],
    ['股票指标(开/高/低/量)', '同上', '真实数据', '正常'],
    ['迷你趋势图', '历史K线数据→ECharts', '真实数据', '正常'],
    ['预警概览列表', 'API→内存预警记录', '真实数据', '正常'],
    ['预警分布饼图', '硬编码 {估值:3,财务:2,技术:1,正常:4}', '假数据', '应基于真实预警统计'],
    ['市场行情概览图', 'Math.random() 随机数', '假数据', '严重！应使用真实指数数据'],
    ['6个功能卡片', '纯装饰，不可点击', '硬编码', '应可点击跳转'],
])

doc.add_paragraph()

# --- Analysis ---
h(doc, '1.2 金融分析中心 /analysis', 2)
add_table(doc, [
    ['UI元素', '数据来源', '状态', '问题'],
    ['股票搜索', '调用api→scraper', '真实数据', '正常'],
    ['估值雷达图', '基于真实财务数据计算', '真实数据', '正常'],
    ['Z-Score仪表盘', '基于真实财务数据，但EBIT≈net_income，留存收益=0', '半真实', 'EBIT和留存收益为近似值'],
    ['风险预警列表', '基于PE/负债/流动比率实时计算', '真实数据', '正常'],
    ['PE/PB/ROE仪表', '基于真实财务数据', '真实数据', '正常'],
    ['估值明细表', '基于真实财务数据', '真实数据', '正常'],
    ['盈利/偿债/成长卡片', '基于真实财务数据+评级', '真实数据', '正常'],
    ['技术信号条', '基于价格历史计算MA/MACD/RSI', '真实数据', '正常'],
    ['K线图+MA均线', '历史K线数据', '真实数据', '正常'],
    ['成交量图', '历史K线数据', '真实数据', '正常'],
    ['MACD图', '价格计算', '真实数据', '正常'],
    ['RSI图', '价格计算', '真实数据', '正常'],
    ['AI解读按钮', '发送分析摘要给DeepSeek，流式返回', '真实+AI', '新增，需配置API Key'],
])

doc.add_paragraph()

# --- AI Analysis ---
h(doc, '1.3 AI智能分析 /ai', 2)
add_table(doc, [
    ['UI元素', '数据来源', '状态', '问题'],
    ['AI对话(流式)', 'DeepSeek API SSE流式', '真实AI', '需配置Key，速度取决于DeepSeek'],
    ['快捷提问按钮', '预设问题列表', '硬编码', '正常'],
    ['API Key配置', 'POST /api/ai/config', '真实', '正常'],
    ['快捷股票分析', '仅发送股票代码+名称给AI，无真实财务数据', '半真实', '严重！AI不知道真实PE/ROE等数据'],
    ['投资组合报告', '发送空portfolio数组', '无法使用', '严重！未接入持仓数据'],
])

doc.add_paragraph()

# --- Alerts ---
h(doc, '1.4 风险预警中心 /alerts', 2)
add_table(doc, [
    ['UI元素', '数据来源', '状态', '问题'],
    ['统计卡片', 'API→内存统计', '真实数据', '正常'],
    ['预警检查表单', '手动输入PE/负债率/流动比率→API', '真实', '但应自动从股票数据填充'],
    ['检查结果表', '实时规则匹配', '真实数据', '正常'],
    ['预警分布饼图', '基于真实历史数据(无数据时用假数据)', '半真实', '无真实历史时降级为假数据'],
    ['预警规则库', 'API→8条内置规则', '真实数据', '正常'],
    ['预警历史列表', 'API→内存存储', '真实数据', '正常(但重启丢失)'],
    ['预警趋势图', 'Math.random()随机数', '假数据', '应基于真实历史计算'],
])

doc.add_paragraph()

# --- Settings ---
h(doc, '1.5 定时任务管理 /settings', 2)
add_table(doc, [
    ['UI元素', '数据来源', '状态', '问题'],
    ['调度器状态', 'APScheduler实时状态', '真实数据', '正常'],
    ['启/停按钮', '控制调度器', '真实功能', '正常'],
    ['定时Job列表', 'APScheduler job列表', '真实数据', '正常'],
    ['监控股票管理', '内存列表,增删操作', '真实功能', '正常(但重启丢失)'],
    ['任务执行日志', '内存日志', '真实数据', '正常'],
])

doc.add_page_break()

# ===================== 二、核心问题汇总 =====================
h(doc, '二、核心问题汇总', 1)

add_table(doc, [
    ['#', '问题', '严重度', '影响'],
    ['1', 'Dashboard市场行情图使用随机数', '严重', '首页看起来像玩具'],
    ['2', 'AI分析不接入真实财务数据', '严重', 'AI不知道PE/ROE,给不出有用建议'],
    ['3', 'AI不知道用户持仓/关注股票', '严重', '无法给持股建议'],
    ['4', 'AI组合报告发送空数据', '严重', '完全不可用'],
    ['5', '预警趋势图使用随机数', '中等', '趋势分析无意义'],
    ['6', 'Z-Score EBIT用净利润近似', '中等', '破产预测精度下降'],
    ['7', '监控列表/预警存内存，重启丢失', '中等', '需持久化到SQLite'],
    ['8', 'Dashboard统计卡片是硬编码', '低', '信息量低'],
    ['9', '港股财务数据缺失', '低', '港股基本面分析受限'],
    ['10', '无用户认证', '低', '仅单机使用不影响'],
])

doc.add_paragraph()

# ===================== 三、改进方案 =====================
h(doc, '三、改进方案（按优先级）', 1)

h(doc, '改进1：AI接入真实股票数据', 2)
p(doc, '现状：AI快捷分析只发送"股票名称+代码"，AI完全不知道PE/ROE/财务数据。')
p(doc, '方案：')
p(doc, '① 前端在用户点击"AI分析"时，先自动调用scraper获取该股票的实时行情+财务数据')
p(doc, '② 将真实数据（价格/PE/ROE/营收/负债/现金流/Z-Score/技术信号）一起发送给AI')
p(doc, '③ AI基于真实数据生成分析，而非凭空编造')
p(doc, '④ 增加"持仓分析"模式：发送用户监控列表的所有股票数据，让AI做横向对比')

doc.add_paragraph()

h(doc, '改进2：AI接入持仓/监控列表', 2)
p(doc, '现状：AI组合报告发送空数组，完全无意义。')
p(doc, '方案：')
p(doc, '① 组合报告自动读取自选股监控列表（/api/scheduler/watched）')
p(doc, '② 对每只监控股票自动获取实时数据')
p(doc, '③ 将完整持仓数据发送给AI，生成真实的持股建议')
p(doc, '④ 报告内容：每只股票的持有/增持/减持建议 + 整体仓位建议 + 风险评估')

doc.add_paragraph()

h(doc, '改进3：Dashboard实时数据', 2)
p(doc, '现状：市场行情图用Math.random()生成，预警饼图用硬编码。')
p(doc, '方案：')
p(doc, '① 统计卡片改用真实数据（如：监控股票数、今日预警数、最近分析数）')
p(doc, '② 市场行情图尝试接入真实指数数据（上证综指000001/道琼斯^DJI/恒生^HSI）')
p(doc, '③ 预警饼图基于真实预警历史统计')

doc.add_paragraph()

h(doc, '改进4：预警趋势图真实化', 2)
p(doc, '现状：趋势图用随机数。')
p(doc, '方案：基于真实预警历史的时间分布生成趋势（需要先把预警持久化到SQLite）')

doc.add_paragraph()

h(doc, '改进5：Z-Score精度提升', 2)
p(doc, '现状：EBIT=net_income，留存收益=0。')
p(doc, '方案：优化金融计算，使EBIT=营业收入-营业成本-营业费用，留存收益从财报提取')

doc.add_paragraph()

# ===================== 四、AI能力现状 vs 理想 =====================
h(doc, '四、AI能力现状 vs 理想状态', 1)

add_table(doc, [
    ['能力', '现状', '理想状态'],
    ['股票分析', '只拿到代码+名称', '拿到实时价格+50项财务指标+技术信号+Z-Score'],
    ['持股建议', '完全不知道用户持仓', '读取监控列表，获取每只股票实时数据，横向对比给建议'],
    ['市场行情', 'AI不知道当前行情', '注入当前大盘指数+行业数据作为对话上下文'],
    ['预警解读', '无法解释预警', '当触发预警时，AI自动解释原因+建议应对措施'],
    ['组合报告', '发送空数组', '自动聚合所有监控股票数据，生成周/月度专业报告'],
    ['对话上下文', '仅靠用户手动输入', '系统自动注入"当前时间、大盘状态、用户关注列表"作为系统提示'],
    ['数据实时性', '静态，取决于用户何时提问', '每次对话自动拉取最新数据作为上下文'],
])

doc.add_paragraph()

# 保存
output_path = r'C:\Users\吴天鹏\Desktop\财智通功能现状与改进方案.docx'
doc.save(output_path)
print(f'OK: {output_path}')
