#!/bin/bash
# 设置 Marcus Agent 定时任务

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=========================================="
echo "设置 Marcus Agent 定时任务"
echo "=========================================="

# 检查脚本权限
chmod +x run_marcus.sh

# 创建 cron 任务
CRON_JOB="0 9 * * 1-5 cd $SCRIPT_DIR && ./run_marcus.sh >> logs/cron.log 2>&1"

echo "计划任务配置:"
echo "时间: 每周一至周五 09:00 (北京时间)"
echo "命令: $CRON_JOB"
echo ""

# 询问用户是否要设置 cron
read -p "是否设置定时任务? (y/n): " -n 1 -r
echo

if [[ $REPLY =~ ^[Yy]$ ]]; then
    # 检查是否已有该任务
    if crontab -l 2>/dev/null | grep -q "run_marcus.sh"; then
        echo "发现已存在的 Marcus 任务，先移除..."
        crontab -l 2>/dev/null | grep -v "run_marcus.sh" | crontab -
    fi
    
    # 添加新任务
    (crontab -l 2>/dev/null; echo "# Marcus 每日动量报告 - 每个交易日 09:00"; echo "$CRON_JOB") | crontab -
    
    echo "定时任务设置成功!"
    echo ""
    echo "当前 crontab 列表:"
    crontab -l
else
    echo "跳过定时任务设置"
    echo ""
    echo "您可以手动运行: ./run_marcus.sh"
    echo "或手动添加 cron 任务:"
    echo "$CRON_JOB"
fi

echo ""
echo "=========================================="
echo "下一步操作:"
echo "1. 获取 Alpha Vantage API key (免费):"
echo "   https://www.alphavantage.co/support/#api-key"
echo "2. 更新 config.json 中的 api_key"
echo "3. 配置飞书推送 (可选):"
echo "   cp feishu_config.example.json feishu_config.json"
echo "   然后编辑 feishu_config.json"
echo "4. 测试运行: ./run_marcus.sh"
echo "=========================================="