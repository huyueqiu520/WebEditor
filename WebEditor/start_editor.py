#!/usr/bin/env python3
"""
网页创建编辑器启动脚本
此脚本可以直接启动网页编辑器exe文件
"""

import os
import sys
import subprocess
import platform

def main():
    print("========================================")
    print("    欢迎使用网页创建编辑器")
    print("========================================")
    print()
    print("正在启动网页编辑器...")
    
    # 获取当前脚本所在目录
    current_dir = os.path.dirname(os.path.abspath(__file__))
    
    # exe文件路径
    exe_path = os.path.join(current_dir, "dist", "web_editor.exe")
    
    # 检查exe文件是否存在
    if not os.path.exists(exe_path):
        print(f"错误：找不到文件 {exe_path}")
        print("请确保已使用 pyinstaller 生成了exe文件")
        print("运行命令：python -m PyInstaller --onefile --windowed web_editor.py")
        input("按回车键退出...")
        return
    
    try:
        # 启动exe文件
        subprocess.Popen([exe_path], cwd=current_dir)
        print("网页编辑器已启动！")
        print("如果窗口没有出现，请检查任务栏。")
    except Exception as e:
        print(f"启动失败：{e}")
        input("按回车键退出...")

if __name__ == "__main__":
    main()