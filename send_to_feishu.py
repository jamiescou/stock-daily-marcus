#!/usr/bin/env python3
"""
发送 Marcus 报告到飞书
"""

import os
import json
import requests
from datetime import datetime
from typing import Dict, Optional
import sys

class FeishuSender:
    def __init__(self, config_file: str = "feishu_config.json"):
        """初始化飞书发送器"""
        self.config = self.load_config(config_file)
        self.webhook_url = self.config.get("webhook_url")
        self.user_id = self.config.get("user_id")
        
    def load_config(self, config_file: str) -> Dict:
        """加载飞书配置"""
        default_config = {
            "webhook_url": "https://open.feishu.cn/open-apis/bot/v2/hook/xxxxxxxx",  # 需要替换
            "user_id": "ou_xxxxxxxx",  # 需要替换
            "enabled": False,
            "message_type": "interactive",
            "retry_times": 3
        }
        
        if os.path.exists(config_file):
            with open(config_file, 'r') as f:
                user_config = json.load(f)
                default_config.update(user_config)
        
        return default_config
    
    def create_markdown_card(self, report_content: str) -> Dict:
        """创建飞书 markdown 卡片"""
        # 提取报告标题和内容
        lines = report_content.split('\n')
        title = "Marcus 每日动量报告"
        
        # 查找日期
        date_line = next((line for line in lines if line.startswith("日期:")), "")
        date_str = date_line.replace("日期:", "").strip()
        
        # 创建卡片
        card = {
            "msg_type": "interactive",
            "card": {
                "config": {
                    "wide_screen_mode": True
                },
                "header": {
                    "title": {
                        "tag": "plain_text",
                        "content": f"📈 {title}"
                    },
                    "template": "wathet"  # 蓝色主题
                },
                "elements": [
                    {
                        "tag": "div",
                        "text": {
                            "tag": "lark_md",
                            "content": f"**报告时间**: {date_str}\n**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                        }
                    },
                    {
                        "tag": "hr"
                    }
                ]
            }
        }
        
        # 添加报告内容（分段处理，避免过长）
        current_section = []
        section_title = ""
        
        for line in lines:
            line = line.strip()
            
            # 检测章节标题
            if line.startswith("📊") or line.startswith("📈") or line.startswith("🎯") or line.startswith("⚠️") or line.startswith("💼"):
                # 保存前一个章节
                if current_section:
                    self._add_section_to_card(card, section_title, current_section)
                    current_section = []
                
                section_title = line
                continue
            
            # 检测签名行
            if line.startswith("---") or line.startswith('"Trade with conviction'):
                continue
            
            if line:
                current_section.append(line)
        
        # 添加最后一个章节
        if current_section:
            self._add_section_to_card(card, section_title, current_section)
        
        # 添加按钮
        card["card"]["elements"].append({
            "tag": "action",
            "actions": [
                {
                    "tag": "button",
                    "text": {
                        "tag": "plain_text",
                        "content": "📊 查看详细分析"
                    },
                    "type": "primary",
                    "url": "https://example.com/marcus-dashboard"  # 可以替换为实际链接
                },
                {
                    "tag": "button",
                    "text": {
                        "tag": "plain_text",
                        "content": "⚙️ 调整配置"
                    },
                    "type": "default",
                    "url": "https://example.com/settings"
                }
            ]
        })
        
        return card
    
    def _add_section_to_card(self, card: Dict, title: str, content_lines: list):
        """添加章节到卡片"""
        if not title or not content_lines:
            return
        
        # 添加章节标题
        card["card"]["elements"].append({
            "tag": "div",
            "text": {
                "tag": "lark_md",
                "content": f"**{title}**"
            }
        })
        
        # 添加章节内容
        content = "\n".join(content_lines)
        card["card"]["elements"].append({
            "tag": "div",
            "text": {
                "tag": "lark_md",
                "content": content[:1000]  # 限制长度
            }
        })
        
        # 添加分隔线
        card["card"]["elements"].append({
            "tag": "hr"
        })
    
    def create_simple_message(self, report_content: str) -> Dict:
        """创建简单文本消息"""
        # 截取前500字符作为预览
        preview = report_content[:500] + "..." if len(report_content) > 500 else report_content
        
        return {
            "msg_type": "text",
            "content": {
                "text": f"📈 Marcus 每日动量报告\n\n{preview}\n\n---\n完整报告请查看附件或日志文件。"
            }
        }
    
    def send_message(self, message_data: Dict) -> bool:
        """发送消息到飞书"""
        if not self.webhook_url or not self.config.get("enabled", False):
            print("飞书发送未启用，请检查配置")
            return False
        
        try:
            headers = {
                "Content-Type": "application/json"
            }
            
            response = requests.post(
                self.webhook_url,
                json=message_data,
                headers=headers,
                timeout=10
            )
            
            response.raise_for_status()
            result = response.json()
            
            if result.get("code") == 0:
                print("消息发送成功!")
                return True
            else:
                print(f"消息发送失败: {result}")
                return False
                
        except Exception as e:
            print(f"发送消息时出错: {e}")
            return False
    
    def send_report(self, report_content: str, use_card: bool = True) -> bool:
        """发送报告"""
        print("准备发送 Marcus 报告到飞书...")
        
        if use_card:
            message_data = self.create_markdown_card(report_content)
        else:
            message_data = self.create_simple_message(report_content)
        
        # 发送消息
        success = self.send_message(message_data)
        
        if success:
            print(f"报告发送成功! 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            print("报告发送失败")
        
        return success

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='发送 Marcus 报告到飞书')
    parser.add_argument('--report', '-r', help='报告文件路径')
    parser.add_argument('--content', '-c', help='报告内容文本')
    parser.add_argument('--simple', '-s', action='store_true', help='使用简单文本格式')
    parser.add_argument('--test', '-t', action='store_true', help='测试模式')
    
    args = parser.parse_args()
    
    # 获取报告内容
    report_content = ""
    
    if args.content:
        report_content = args.content
    elif args.report:
        try:
            with open(args.report, 'r', encoding='utf-8') as f:
                report_content = f.read()
        except Exception as e:
            print(f"读取报告文件失败: {e}")
            return 1
    else:
        # 如果没有提供内容，使用示例
        from report_generator import ReportGenerator
        generator = ReportGenerator()
        report_content = generator.generate_report()
    
    # 发送报告
    sender = FeishuSender()
    
    if args.test:
        print("测试模式 - 显示消息内容:")
        print("="*60)
        
        if args.simple:
            message = sender.create_simple_message(report_content)
        else:
            message = sender.create_markdown_card(report_content)
        
        print(json.dumps(message, indent=2, ensure_ascii=False))
        print("="*60)
        print("注意: 实际发送需要启用配置并设置正确的 webhook_url")
        return 0
    
    # 实际发送
    success = sender.send_report(report_content, use_card=not args.simple)
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())