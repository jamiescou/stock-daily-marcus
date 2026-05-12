#!/bin/bash
# Marcus 每日动量报告运行脚本

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=========================================="
echo "Marcus 每日动量报告系统"
echo "日期: $(date '+%Y-%m-%d %H:%M:%S')"
echo "=========================================="

# 检查 Python 环境
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到 python3"
    exit 1
fi

# 检查依赖
echo "检查 Python 依赖..."
REQUIRED_PACKAGES=("requests" "pandas")
for pkg in "${REQUIRED_PACKAGES[@]}"; do
    if ! python3 -c "import $pkg" 2>/dev/null; then
        echo "安装依赖: $pkg"
        pip3 install "$pkg" --quiet
    fi
done

# 创建必要的目录
mkdir -p logs reports data

# 设置日志文件
LOG_FILE="logs/marcus_$(date '+%Y%m%d_%H%M%S').log"
exec > >(tee -a "$LOG_FILE") 2>&1

echo "开始运行 Marcus 分析流程..."

# 步骤1: 获取A股市场数据
echo "步骤1: 获取A股市场数据..."
python3 data_fetcher_a_stock.py

# 查找最新的分析文件
LATEST_ANALYSIS=$(ls -t data/analysis_a_*.json 2>/dev/null | head -1)

if [ -n "$LATEST_ANALYSIS" ]; then
    echo "使用分析文件: $LATEST_ANALYSIS"

    # 步骤2: 生成报告
    echo "步骤2: 生成报告..."
    python3 report_generator.py --input "$LATEST_ANALYSIS" --print

    # 步骤3: 发送报告（如果配置了）
    echo "步骤3: 发送报告（若已配置飞书webhook）..."
    # 默认不强制发送，避免误发；如需启用，把 enabled 设为 true 并填 webhook_url
    if [ -f "feishu_config.json" ] && python3 -c 'import json;import sys;print(json.load(open("feishu_config.json","r",encoding="utf-8")).get("enabled",False))' | grep -q True; then
        # 取最新报告文件
        LATEST_REPORT=$(ls -t reports/marcus_report_*.md 2>/dev/null | head -1)
        if [ -n "$LATEST_REPORT" ]; then
            python3 send_to_feishu.py --report "$LATEST_REPORT" || true
        else
            echo "未找到 reports/marcus_report_*.md，跳过发送"
        fi
    else
        echo "feishu_config.json 未启用（enabled=false 或文件不存在），跳过发送"
    fi
else
    echo "错误: 未找到 data/analysis_a_*.json，改用示例数据生成报告"
    python3 report_generator.py --print
fi

echo "=========================================="
echo "Marcus 分析完成!"
echo "日志文件: $LOG_FILE"
echo "报告目录: reports/"
echo "数据目录: data/"
echo "=========================================="

# 清理旧文件（保留最近7天）
find logs/ -name "*.log" -mtime +7 -delete 2>/dev/null || true
find data/ -name "*.json" -mtime +7 -delete 2>/dev/null || true

exit 0