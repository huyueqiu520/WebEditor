# 网页编辑器使用说明

## 启动方式

### 方法一：直接运行exe文件（推荐）
1. 双击 `dist/web_editor.exe` 文件
2. 程序将直接启动

### 方法二：使用Python启动脚本
1. 运行 `python start_editor.py`
2. 脚本将自动启动exe文件

## 编译exe文件（如需重新编译）

如果需要重新编译exe文件，请运行以下命令：
```
python -m PyInstaller --onefile --windowed web_editor.py
```

编译后的exe文件将位于 `dist/web_editor.exe`

## 功能特点

- 左侧为文件编辑区域（支持多标签页）
- 右侧为实时预览区域
- 支持HTML、CSS、JavaScript三合一编辑
- 支持多文件同时编辑
- 内置Web服务器实时预览
- 丰富的模板和代码助手功能