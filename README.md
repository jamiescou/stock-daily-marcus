# Marcus - 高级日内交易策略师 Agent

## 概述
Marcus 是一个模拟拥有 15 年华尔街经验的高级日内交易策略师的 AI Agent。它会在每个交易日自动分析市场状况，生成《每日动量报告》，并提供可执行的交易建议。

## 功能特点
- 📊 **市场立场分析**：根据 VIX、股指期货等数据给出激进买入/保守买入/持币观望建议
- 🎯 **5% 观察名单**：筛选 5 只有潜力上涨超过 5% 的股票
- ⚠️ **风险提示**：识别当前市场主要风险因素
- 💼 **交易建议**：具体的仓位管理、止损策略建议
- 📱 **多渠道推送**：支持飞书、企业微信等平台
- ⏰ **自动调度**：每个交易日自动运行

## 快速开始

### 1. 安装依赖
```bash
# 确保有 Python 3.8+
python3 --version

# 安装依赖
pip3 install requests pandas
```

### 2. 配置 API Key
1. 注册 Alpha Vantage 获取免费 API key：
   https://www.alphavantage.co/support/#api-key
2. 更新 `config.json`：
   ```json
   "alpha_vantage": {
     "api_key": "你的API_KEY",
     ...
   }
   ```

### 3. 配置推送（可选）
```bash
# 复制配置文件
cp feishu_config.example.json feishu_config.json

# 编辑配置文件，填入飞书 webhook 和用户 ID
```

### 4. 测试运行
```bash
# 给予执行权限
chmod +x run_marcus.sh setup_cron.sh

# 测试运行
./run_marcus.sh
```

### 5. 设置定时任务
```bash
# 设置每天 09:00 自动运行（周一至周五）
./setup_cron.sh
```

## 文件结构
```
stock-daily-marcus/
├── agent.md                  # Agent 角色定义和任务说明
├── config.json              # 主配置文件
├── data_fetcher.py          # 数据获取脚本
├── report_generator.py      # 报告生成脚本
├── send_to_feishu.py        # 飞书推送脚本
├── run_marcus.sh           # 主运行脚本
├── setup_cron.sh           # 定时任务设置脚本
├── feishu_config.example.json # 飞书配置示例
├── README.md               # 本文档
├── logs/                   # 日志目录
├── reports/                # 报告输出目录
└── data/                   # 数据缓存目录
```

## 报告示例
```
=== 每日动量报告 ===
日期: 2026-03-10
时间: 09:00

📊 Marcus 的市场立场: 保守买入（Conservative Buy）
理由: 市场震荡整理，VIX 适中，适合选择性参与

📈 市场概览:
• 标普500: 4850.25 (+12.50, +0.26%)
• 道琼斯: 38500.75 (+85.25, +0.22%)
• 纳斯达克: 17500.50 (+45.75, +0.26%)
• 恐慌指数: 18.25 (-0.75, -3.95%)

🎯 5% 观察名单:
1) 🔥 股票代码: NVDA
   • 当前价格: $850.25
   • 昨日涨跌: +3.50%
   • 胜率概率: 82%
   • 选择理由: AI 芯片龙头，受益于人工智能浪潮；RSI 显示强势

2) 📈 股票代码: MSFT
   • 当前价格: $420.50
   • 昨日涨跌: +1.80%
   • 胜率概率: 75%
   • 选择理由: 云计算业务增长强劲；技术面突破关键阻力

...（更多股票）

⚠️ 风险提示:
• 美联储政策不确定性
• 地缘政治风险
• 科技股估值偏高

💼 交易建议:
• 仓位: 建议 30-50% 资金
• 策略: 分散配置，价值与成长平衡
• 止损: 3-5%
• 目标: 日内 1-3% 收益
• 注意: 避免追高，等待回调机会

--- Marcus 签名 ---
"Trade with conviction, manage with discipline."
```

## 配置说明

### 数据源配置
- **Alpha Vantage**: 免费 tier 限制 5 calls/min，25 calls/day
- **备用数据源**: Twelve Data、Financial Modeling Prep 等
- **市场选择**: 支持美股、港股、A股

### 股票列表配置
在 `config.json` 中修改 `symbols` 数组，添加你关注的股票代码。

### 推送配置
支持飞书、企业微信推送。需要配置 webhook URL 和用户 ID。

## 自定义扩展

### 添加新的数据源
1. 在 `data_fetcher.py` 中添加新的数据获取类
2. 在 `config.json` 中配置新的数据源
3. 更新 `StockDataFetcher` 类以支持新数据源

### 修改分析逻辑
1. 编辑 `calculate_win_probability` 方法调整胜率计算
2. 修改 `determine_market_stance` 方法调整市场立场判断
3. 更新 `generate_analysis` 方法修改股票分析逻辑

### 添加新的推送渠道
1. 创建新的推送脚本（如 `send_to_wecom.py`）
2. 在主运行脚本中集成
3. 更新配置文件

## 故障排除

### 常见问题
1. **API 限制错误**: Alpha Vantage 免费版有调用限制，考虑升级或使用多个 API key
2. **数据获取失败**: 检查网络连接，尝试备用数据源
3. **推送失败**: 检查 webhook URL 和权限配置

### 日志查看
```bash
# 查看最新日志
tail -f logs/latest.log

# 查看所有日志
ls -la logs/
```

## 免责声明
本工具仅供学习和研究使用，不构成投资建议。股市有风险，投资需谨慎。作者不对因使用本工具而产生的任何投资损失负责。

## 更新日志
- v1.0.0 (2026-03-10): 初始版本发布
  - 基础数据获取和分析功能
  - 报告生成和推送
  - 定时任务调度

## 许可证
MIT License