import os, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

doc = Document()

for section in doc.sections:
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

style = doc.styles['Normal']
style.font.name = 'Arial'
style.font.size = Pt(10.5)
style.paragraph_format.space_after = Pt(6)
style.paragraph_format.line_spacing = 1.35

def add_heading_styled(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)
    return h

def add_bar(doc, label, pct, note):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    bar_w = 25
    filled = int(bar_w * pct / 100)
    bar_txt = chr(9608) * filled + chr(9617) * (bar_w - filled)
    p.add_run(f'{label:<20s}  {bar_txt}  {pct}%  ').font.size = Pt(9)
    r = p.add_run(note)
    r.font.size = Pt(8)
    r.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

def make_table(doc, headers, rows):
    data = [headers] + rows
    t = doc.add_table(rows=len(data), cols=len(headers))
    t.style = 'Light Grid Accent 1'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(data):
        for j, val in enumerate(row):
            c = t.rows[i].cells[j]
            c.text = ''
            r = c.paragraphs[0].add_run(str(val))
            r.font.size = Pt(9)
            r.font.bold = (i == 0)
    return t

# ═══════════ TITLE ═══════════
doc.add_paragraph()
doc.add_paragraph()
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run('CaiZhiTong')
r.font.size = Pt(28); r.font.bold = True; r.font.color.rgb = RGBColor(0x1E,0x3A,0x5F)

t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run('Full Upgrade Roadmap')
r.font.size = Pt(18); r.font.color.rgb = RGBColor(0x2D,0x5A,0x8E)

t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run('Goal: Match all THS features + AI Fund Manager Autonomous Mode\nBuild a top-tier fund manager grade autonomous asset management system')
r.font.size = Pt(10); r.font.color.rgb = RGBColor(0x64,0x74,0x8B)

doc.add_paragraph()
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run('Created: 2026-05-09 | Status: Planning | Version: v3.0')
r.font.size = Pt(9); r.font.color.rgb = RGBColor(0x94,0xA3,0xB8)

doc.add_page_break()

# ═══════════ 1. OVERVIEW ═══════════
add_heading_styled(doc, '1. Overall Progress', 1)
t = doc.add_paragraph()
t.add_run('Current completion: 40% | Phase 1 done | Phases 2-6 pending | Next: 2026-05-10').font.size = Pt(10)

phases = [
    ('Phase 1 Foundation (DONE)', 100, 'Market data + Analysis + AI + Portfolio + Alerts + UI'),
    ('Phase 2 Data Completion', 0, 'Fund flow / Dragon-Tiger / Margin / US-HK fix'),
    ('Phase 3 Strategy Engine', 0, 'Screener / Backtest / Alerts v2 / Indicators'),
    ('Phase 4 Live Trading', 0, 'Broker API / Trading panel / Paper trade / Risk mgmt'),
    ('Phase 5 AI Fund Manager', 0, 'Daily workflow / Decision engine / Performance attribution'),
    ('Phase 6 Production', 0, 'Mobile / Multi-user / SaaS deployment'),
]
for label, pct, note in phases:
    add_bar(doc, label, pct, note)

doc.add_paragraph()

# ═══════════ 2. PHASE 1 DONE ═══════════
add_heading_styled(doc, '2. Phase 1 -- Foundation (COMPLETED)', 2)
make_table(doc,
    ['Module', 'Status', 'Implementation'],
    [
        ['A-share Market Data', 'DONE', '5,512 stocks, 6 boards, 8 indices'],
        ['Real-time Quotes', 'DONE', 'Sina Finance API, <1s response'],
        ['K-line Charts', 'DONE', 'ECharts Daily/Weekly + MA/MACD/RSI'],
        ['Financial Data', 'DONE', 'akshare + turnover-ratio derived balance sheet'],
        ['Company Info', 'DONE', 'Xueqiu API (industry/list date/shares)'],
        ['Analysis Engine', 'DONE', 'PE/PB/PS/ROE/DCF/DuPont/Z-Score/Tech signals'],
        ['AI Chat & Analysis', 'DONE', 'DeepSeek-v3 streaming + structured stock analysis'],
        ['Web Intelligence', 'DONE', 'Sina News + Bing Search + Caixin news aggregation'],
        ['Portfolio Management', 'DONE', 'CRUD + real-time P&L + summary'],
        ['Alert System', 'DONE', '8 alert rules (PE/Debt/CurrentRatio/RSI etc.)'],
        ['Scheduler', 'DONE', 'APScheduler (data collection/alert check/report gen)'],
        ['UI/UX', 'DONE', 'Deep blue theme + frosted glass + financial terminal style'],
    ]
)

doc.add_paragraph()

# ═══════════ 3. PHASE 2 ═══════════
add_heading_styled(doc, '3. Phase 2 -- Data Completion (START TOMORROW)', 2)

add_heading_styled(doc, '3.1 Fund Flow', 3)
make_table(doc,
    ['Task', 'Priority', 'Data Source'],
    [
        ['Major capital inflow/outflow', 'HIGH', 'Sina Finance fund flow API'],
        ['North-bound capital (Stock Connect)', 'HIGH', 'akshare / Sina'],
        ['Large/medium/small order distribution', 'MED', 'Sina tick data'],
        ['Fund flow visualization', 'MED', 'ECharts real-time charts'],
    ]
)

doc.add_paragraph()
add_heading_styled(doc, '3.2 Dragon-Tiger Board', 3)
make_table(doc,
    ['Task', 'Priority', 'Data Source'],
    [
        ['Daily dragon-tiger stocks', 'HIGH', 'akshare stock_lhb_detail'],
        ['Institution/retail buy-sell stats', 'MED', 'Dragon-tiger detail breakdown'],
        ['Reason for listing + net buy ranking', 'MED', 'Frontend table + charts'],
    ]
)

doc.add_paragraph()
add_heading_styled(doc, '3.3 Other Data Dimensions', 3)
make_table(doc,
    ['Data', 'Priority', 'Source'],
    [
        ['Margin trading (balance)', 'MED', 'akshare'],
        ['Shareholder count changes', 'LOW', 'akshare'],
        ['Lockup expiration calendar', 'LOW', 'akshare'],
        ['Block trades', 'LOW', 'Sina Finance'],
        ['Sector/theme rankings', 'MED', 'akshare'],
        ['US/HK market data fix', 'HIGH', 'Sina US/HK API'],
    ]
)

doc.add_page_break()

# ═══════════ 4. PHASE 3 ═══════════
add_heading_styled(doc, '4. Phase 3 -- Strategy Engine', 2)

add_heading_styled(doc, '4.1 Multi-Factor Stock Screener', 3)
make_table(doc,
    ['Factor Category', 'Available Metrics'],
    [
        ['Valuation', 'PE / PB / PS / EV-EBITDA'],
        ['Profitability', 'ROE / ROA / Gross Margin / Net Margin / EPS Growth'],
        ['Growth', 'Revenue Growth / Net Income Growth / CAGR'],
        ['Quality', 'Debt Ratio / Current Ratio / Operating Cash Flow'],
        ['Momentum', '1M Return / 3M Return / Relative Strength'],
        ['Size', 'Total Market Cap / Free Float Market Cap'],
        ['Technical', 'MACD Golden Cross / RSI Oversold / MA Bullish Alignment'],
    ]
)

doc.add_paragraph()
add_heading_styled(doc, '4.2 Backtesting Engine', 3)
make_table(doc,
    ['Feature', 'Description'],
    [
        ['Framework', 'Initial capital / Trading cost (0.025%) / Slippage / Benchmark (CSI300)'],
        ['Strategy Definition', 'Buy condition / Sell condition / Position sizing / Rebalance freq'],
        ['Metrics', 'CAGR / Sharpe Ratio / Max Drawdown / Win Rate / P&L Ratio / Calmar'],
        ['Visualization', 'Equity curve / Drawdown curve / Monthly heatmap / Weight changes'],
        ['Optimization', 'Grid search / Genetic algorithm for parameter tuning'],
        ['Presets', 'Dual MA / MACD Crossover / Bollinger Breakout / Multi-Factor Rotation'],
    ]
)

doc.add_paragraph()
add_heading_styled(doc, '4.3 Alert Upgrade', 3)
items = [
    'Price breakout alerts (MA / previous high/low)',
    'Intraday abnormal move alerts',
    'Volume alerts (surge / dry-up)',
    'Financial metric alerts (earnings forecast)',
    'News sentiment alerts (keyword triggers)',
    'Multi-condition composite alerts (AND/OR)',
    'Multi-channel push (Browser + Email + WeChat)',
]
for item in items:
    doc.add_paragraph(f'  - {item}')

add_heading_styled(doc, '4.4 Technical Indicators Expansion', 3)
doc.add_paragraph('BOLL / KDJ / OBV / BIAS / WR / CCI / DMI / SAR Parabolic')

doc.add_page_break()

# ═══════════ 5. PHASE 4 ═══════════
add_heading_styled(doc, '5. Phase 4 -- Live Trading', 2)

add_heading_styled(doc, 'Route A: Paper Trading (Priority)', 3)
make_table(doc,
    ['Feature', 'Description'],
    [
        ['Virtual Account', 'Create virtual account / Initial capital / Real-time tracking'],
        ['Paper Orders', 'Buy / Sell / Market order / Limit order / Position % calc'],
        ['Trade Records', 'Order history / Execution records / Fee auto-calc'],
        ['Performance', 'Equity curve / Sharpe / Max Drawdown / Win Rate / Monthly report'],
    ]
)

doc.add_paragraph()
add_heading_styled(doc, 'Route B: Live Broker Connection', 3)
make_table(doc,
    ['Approach', 'Description'],
    [
        ['QMT Lite (xtquant)', 'Official quant API with Python, HTSC/Guojin etc. support'],
        ['easytrader', 'Open source, connects to THS/HTSC client, requires client running'],
        ['Direct REST API', 'Some brokers offer REST API, requires separate application'],
    ]
)

doc.add_paragraph()
add_heading_styled(doc, 'Risk Management System', 3)
items = [
    'Single stock position cap (default 20%)',
    'Sector concentration cap (default 30%)',
    'Total position cap (default 80%)',
    'Daily max loss circuit breaker (default 5%)',
    'Consecutive loss circuit breaker (pause after 3 red days)',
    'Blacklist management',
]
for item in items:
    doc.add_paragraph(f'  - {item}')

doc.add_page_break()

# ═══════════ 6. PHASE 5 ═══════════
add_heading_styled(doc, '6. Phase 5 -- AI Fund Manager Autonomous Mode [CORE]', 2)
t = doc.add_paragraph()
r = t.add_run('This is CaiZhiTong\'s core differentiator. The AI is not a helper tool -- it is the actual decision maker.')
r.font.bold = True; r.font.color.rgb = RGBColor(0x1E,0x3A,0x5F)

add_heading_styled(doc, '6.1 Daily Automated Workflow', 3)
make_table(doc,
    ['Time', 'Task', 'Output'],
    [
        ['08:00', 'Pre-market Briefing', 'Overnight US/HK/Futures/FX/Major news summary => Push'],
        ['09:15', 'Call Auction Analysis', 'Abnormal stocks / Open forecast / Key watchlist'],
        ['09:30', 'Open Monitoring', 'Limit up/down / Big gap opens / Fund anomalies'],
        ['10:00', 'Morning Summary', 'Fund flow / Sector rotation / Action suggestions'],
        ['11:30', 'Mid-day Analysis', 'AM summary + PM outlook'],
        ['15:00', 'Close Analysis', 'Daily performance / Position P&L / Tomorrow watchlist'],
        ['16:00', 'Dragon-Tiger + Flow', 'Dragon-tiger interpretation / Fund flow summary'],
        ['18:00', 'Announcement Review', 'Holding announcements / Major filings / Impact assessment'],
        ['20:00', 'Evening Strategy Report', 'Trading journal + Tomorrow strategy + Rebalance suggestions'],
        ['Weekend', 'Weekly Deep Report', 'Portfolio review / Strategy evaluation / Macro outlook'],
        ['Month-end', 'Monthly Performance', 'Attribution / Strategy optimization / Asset rebalance'],
    ]
)

doc.add_paragraph()
add_heading_styled(doc, '6.2 Investment Decision Engine', 3)
make_table(doc,
    ['Dimension', 'Weight', 'Data Source'],
    [
        ['Fundamentals (PE/PB/ROE/Growth/Quality)', '40%', 'Financial data + Analysis engine'],
        ['Technicals (Trend/Momentum/Pattern/Volume)', '30%', 'Technical indicators + K-line'],
        ['News & Sentiment (News/Announcements/Policy)', '20%', 'Web intelligence + Sentiment analysis'],
        ['Macro (Economy/Liquidity/Policy cycle)', '10%', 'Macro data + Bing search'],
    ]
)

doc.add_paragraph()
add_heading_styled(doc, '6.3 Three-Level Autonomous Permission', 3)
make_table(doc,
    ['Level', 'Mode', 'Description'],
    [
        ['L1 Advisory', 'AI only provides analysis + suggestions', 'All trades require manual confirmation. For beginners and conservative investors.'],
        ['L2 Semi-Auto', 'AI auto-trades within risk limits', 'Confirm needed when exceeding single 20% / total 80% / daily 5% loss limits. For experienced investors.'],
        ['L3 Full Auto', 'AI fully autonomous execution', 'Risk acknowledgment required. Max drawdown/position caps set. AI watches 24/7.'],
    ]
)

doc.add_paragraph()
add_heading_styled(doc, '6.4 Performance Attribution System', 3)
make_table(doc,
    ['Category', 'Metrics'],
    [
        ['Returns', 'Cumulative return / CAGR / Alpha / Multi-period returns'],
        ['Risk', 'Annualized vol / Max drawdown / Recovery days / Downside deviation / VaR'],
        ['Risk-Adjusted', 'Sharpe / Sortino / Information Ratio / Treynor / Calmar'],
        ['Trading Stats', 'Win rate / P&L ratio / Expectancy / Avg hold days / Turnover'],
        ['Attribution', 'Brinson (allocation+selection+interaction) / Sector contribution / Stock contribution'],
    ]
)

doc.add_page_break()

# ═══════════ 7. PHASE 6 ═══════════
add_heading_styled(doc, '7. Phase 6 -- Production (Long-term)', 2)
make_table(doc,
    ['Module', 'Deliverable', 'Priority'],
    [
        ['Mobile App', 'React Native / Flutter (iOS+Android)\nCore: Quotes/Portfolio/Alerts/AI/Trade confirm', 'MED'],
        ['Multi-User', 'JWT auth / User isolation / API key encryption', 'MED'],
        ['DB Upgrade', 'SQLite => PostgreSQL + Redis + Time-series DB', 'LOW'],
        ['Docker Deploy', 'Docker + Nginx + HTTPS + Cloud server', 'LOW'],
        ['CI/CD', 'GitHub Actions auto test/build/deploy', 'LOW'],
    ]
)

doc.add_paragraph()

# ═══════════ 8. PRIORITY MATRIX ═══════════
add_heading_styled(doc, '8. Priority Matrix', 2)
make_table(doc,
    ['', 'High Urgency', 'Low Urgency'],
    [
        ['High Impact',
         'AI Fund Manager Auto\nStrategy Backtest\nAlert Upgrade\nRisk Management',
         'Fund Flow\nDragon-Tiger\nStock Screener\nUS/HK Fix'],
        ['Low Impact',
         'Margin Trading\nIndicator Expansion\nPaper Trade Panel',
         'Sector Rankings\nDividend Data\nIPO Calendar\nMobile App'],
    ]
)

doc.add_paragraph()

# ═══════════ 9. ARCHITECTURE ═══════════
add_heading_styled(doc, '9. Target Architecture v3.0', 2)
arch_text = """Frontend SPA (Vue3 + TypeScript)
  Market Terminal | Trade Panel | Screener | Backtest | AI Chat | Reports
                              |
                      API Gateway (FastAPI)
                              |
  +-----------+-----------+-----------+-----------+-----------------+
  | Quotes    | Analysis  | Screener  | Backtest  | AI Fund Manager |
  | (Sina)    | (DuPont/  | (Multi-   | (Vector)  | (Autonomous     |
  |           |  ZScore)  |  Factor)  |           |  Decision)      |
  +-----------+-----------+-----------+-----------+-----------------+
  | Trading   | Alerts    | Info      | Data      | Scheduler       |
  |(BrokerAPI)|(Condition)|(News/Bing)|(ETL)     |(APScheduler)    |
  +-----------+-----------+-----------+-----------+-----------------+
                              |
              Data Layer (PostgreSQL + Redis + ClickHouse)
    Market TS | Users | Trades | Logs | Financial DB"""

t = doc.add_paragraph()
r = t.add_run(arch_text)
r.font.name = 'Consolas'; r.font.size = Pt(8)

doc.add_paragraph()

# ═══════════ 10. TOMORROW ═══════════
add_heading_styled(doc, '10. Tomorrow Action Plan (2026-05-10)', 2)
make_table(doc,
    ['#', 'Task', 'Est. Time', 'Depends On'],
    [
        ['1', 'Fund flow data integration (Sina API)', '2h', 'None'],
        ['2', 'Fund flow frontend visualization', '1.5h', 'Task 1'],
        ['3', 'Dragon-Tiger data integration (akshare)', '1.5h', 'None'],
        ['4', 'Dragon-Tiger frontend display', '1h', 'Task 3'],
        ['5', 'US/HK market migrate to Sina API', '1.5h', 'None'],
        ['6', 'US/HK financial data fix', '1.5h', 'Task 5'],
        ['7', 'Multi-factor screener backend', '2h', 'None'],
        ['8', 'Multi-factor screener frontend', '2h', 'Task 7'],
    ]
)

# ═══════════ SAVE ═══════════
desktop = os.path.join(os.environ['USERPROFILE'], 'Desktop')
filepath = os.path.join(desktop, 'CaiZhiTong_Roadmap.docx')
doc.save(filepath)
print(f'Saved: {filepath}')
