# 网页创建编辑器

一个简单易用的网页编辑器，适合专业人士和初学者使用。

## 项目信息

- **制作者**: 狐月秋
- **来源**: 狐族科技
- **许可证**: MIT License

## 功能特点

- **三合一编辑器**：同时编辑HTML、CSS和JavaScript
- **实时预览**：在编辑器中或浏览器中实时预览网页效果
- **内置Web服务器**：启动本地服务器实时预览网页
- **模板系统**：提供多种网页模板快速开始
- **语法高亮**：支持HTML、CSS、JavaScript语法高亮显示
- **主题切换**：支持浅色和深色主题
- **文件管理**：新建、打开、保存HTML文件
- **保存所有功能**：一键保存所有编辑内容
- **查找替换**：支持在代码中查找和替换文本
- **最近文件**：快速访问最近编辑的文件
- **配置管理**：可自定义编辑器设置
- **网页编写助手**：快速插入常用HTML元素
- **CSS样式助手**：快速插入常用CSS样式
- **JavaScript助手**：快速插入常用JavaScript代码
- **服务器管理**：可配置端口和自动启动选项
- **多文件编辑**：支持同时编辑多个网页文件
- **左右布局**：左侧编辑区，右侧预览区

## 系统要求

- Windows操作系统

## 使用方法

详细使用说明请参见 [USAGE.md](USAGE.md) 文件。

1. **启动编辑器**：
   - 双击 `dist/web_editor.exe` 启动程序（推荐）
   - 或运行 `python start_editor.py` 启动脚本

2. **编辑网页**：
   - 在HTML标签页中编写HTML结构
   - 在CSS标签页中编写样式
   - 在JavaScript标签页中编写交互逻辑

3. **预览效果**：
   - 右侧实时预览区域会自动显示效果
   - 点击"预览"按钮在浏览器中查看完整效果
   - 点击"启动服务器"按钮启动内置Web服务器，然后在浏览器中访问 http://localhost:8000 查看实时效果

4. **保存文件**：
   - 使用"文件"菜单中的"保存"或"另存为"选项

## 架构说明

- `web_editor.py`: 网页编辑器主程序源代码
- `dist/web_editor.exe`: 编译后的可执行文件
- `start_editor.py`: 启动脚本
- `SimpleWebEditor.java`: Java版本的网页编辑器源代码（备用）
- `config.json`: 编辑器配置文件（自动生成）
- `README.md`: 项目说明

## 文档

- [USAGE.md](USAGE.md) - 使用说明
- [CONTRIBUTING.md](CONTRIBUTING.md) - 贡献指南
- [CHANGELOG.md](CHANGELOG.md) - 更新日志

## 开发

如需修改源代码，请编辑 `web_editor.py` 文件，然后使用以下命令重新编译exe文件：

```
python -m PyInstaller --onefile --windowed web_editor.py
```

## 贡献

欢迎提交Issue和Pull Request来改进此项目。

## 许可证

此项目基于MIT许可证开源，详见 [LICENSE](LICENSE) 文件。

---

**狐族科技** © 2025