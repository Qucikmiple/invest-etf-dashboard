#!/usr/bin/env python3
"""
发送微信通知的脚本
通过OpenClaw的message工具发送开仓通知
"""
import subprocess
import sys
import json

def send_wechat_message(message: str):
    """调用OpenClaw message工具发送微信通知"""
    try:
        # 使用subprocess调用qclaw命令发送消息
        cmd = [
            "qclaw", "message", "send",
            "--channel", "openclaw-weixin",
            "--target", "o9cq80xvKQkQ4XqCewoO5aq8WRcA",
            "--message", message
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            print("微信通知发送成功")
            return True
        else:
            print(f"发送失败: {result.stderr}")
            return False
    except FileNotFoundError:
        print("错误: 未找到qclaw命令，请确保OpenClaw已安装")
        return False
    except Exception as e:
        print(f"发送异常: {e}")
        return False

if __name__ == "__main__":
    # 从命令行参数获取消息内容
    if len(sys.argv) > 1:
        message = sys.argv[1]
        send_wechat_message(message)
    else:
        print("用法: python send_wechat_notify.py <消息内容>")
