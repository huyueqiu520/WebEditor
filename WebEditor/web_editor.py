import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import webbrowser
import os
import tempfile
import json
import re
import threading
import http.server
import socketserver
import urllib.parse
from io import BytesIO

class SyntaxHighlightingText(tk.Text):
    """支持语法高亮的文本编辑器"""
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.parent = parent
        self.setup_tags()
        
    def setup_tags(self):
        """设置语法高亮标签"""
        # HTML标签
        self.tag_configure("html_tag", foreground="#0066cc")
        # HTML属性
        self.tag_configure("html_attr", foreground="#cc6600")
        # HTML字符串
        self.tag_configure("html_string", foreground="#008000")
        # CSS选择器
        self.tag_configure("css_selector", foreground="#800080")
        # CSS属性
        self.tag_configure("css_property", foreground="#0066cc")
        # CSS值
        self.tag_configure("css_value", foreground="#cc6600")
        # JavaScript关键字
        self.tag_configure("js_keyword", foreground="#800000", font=("Consolas", 10, "bold"))
        # JavaScript字符串
        self.tag_configure("js_string", foreground="#008000")
        # JavaScript注释
        self.tag_configure("js_comment", foreground="#808080", font=("Consolas", 10, "bold"))
        
    def highlight_html(self, content):
        """高亮HTML语法"""
        # 清除之前的标签
        self.tag_remove("html_tag", "1.0", tk.END)
        self.tag_remove("html_attr", "1.0", tk.END)
        self.tag_remove("html_string", "1.0", tk.END)
        
        # 高亮HTML标签
        for match in re.finditer(r'<\s*/?\s*([a-zA-Z0-9]+)', content):
            start = f"1.0+{match.start()}c"
            end = f"1.0+{match.end()}c"
            self.tag_add("html_tag", start, end)
            
        # 高亮HTML属性
        for match in re.finditer(r'\b([a-zA-Z\-]+)=', content):
            start = f"1.0+{match.start()}c"
            end = f"1.0+{match.end()-1}c"
            self.tag_add("html_attr", start, end)
            
        # 高亮HTML字符串
        for match in re.finditer(r'["\']([^"\']*)["\']', content):
            start = f"1.0+{match.start()}c"
            end = f"1.0+{match.end()}c"
            self.tag_add("html_string", start, end)
            
    def highlight_css(self, content):
        """高亮CSS语法"""
        # 清除之前的标签
        self.tag_remove("css_selector", "1.0", tk.END)
        self.tag_remove("css_property", "1.0", tk.END)
        self.tag_remove("css_value", "1.0", tk.END)
        
        # 高亮CSS选择器
        for match in re.finditer(r'([^\{]+)\s*\{', content):
            start = f"1.0+{match.start()}c"
            end = f"1.0+{match.end()-1}c"
            self.tag_add("css_selector", start, end)
            
        # 高亮CSS属性和值
        for match in re.finditer(r'([a-zA-Z\-]+)\s*:\s*([^;}]+)', content):
            prop_start = f"1.0+{match.start(1)}c"
            prop_end = f"1.0+{match.end(1)}c"
            self.tag_add("css_property", prop_start, prop_end)
            
            value_start = f"1.0+{match.start(2)}c"
            value_end = f"1.0+{match.end(2)}c"
            self.tag_add("css_value", value_start, value_end)
            
    def highlight_js(self, content):
        """高亮JavaScript语法"""
        # 清除之前的标签
        self.tag_remove("js_keyword", "1.0", tk.END)
        self.tag_remove("js_string", "1.0", tk.END)
        self.tag_remove("js_comment", "1.0", tk.END)
        
        # JavaScript关键字
        keywords = [
            'function', 'var', 'let', 'const', 'if', 'else', 'for', 'while', 
            'do', 'try', 'catch', 'finally', 'return', 'break', 'continue',
            'switch', 'case', 'default', 'new', 'this', 'typeof', 'instanceof'
        ]
        
        for keyword in keywords:
            for match in re.finditer(r'\b' + keyword + r'\b', content):
                start = f"1.0+{match.start()}c"
                end = f"1.0+{match.end()}c"
                self.tag_add("js_keyword", start, end)
                
        # JavaScript字符串
        for match in re.finditer(r'(["\'])(.*?)(\1)', content):
            start = f"1.0+{match.start()}c"
            end = f"1.0+{match.end()}c"
            self.tag_add("js_string", start, end)
            
        # JavaScript单行注释
        for match in re.finditer(r'//.*?$', content, re.MULTILINE):
            start = f"1.0+{match.start()}c"
            end = f"1.0+{match.end()}c"
            self.tag_add("js_comment", start, end)
            
        # JavaScript多行注释
        for match in re.finditer(r'/\*.*?\*/', content, re.DOTALL):
            start = f"1.0+{match.start()}c"
            end = f"1.0+{match.end()}c"
            self.tag_add("js_comment", start, end)

class SimpleHTTPRequestHandler(http.server.BaseHTTPRequestHandler):
    """自定义HTTP请求处理器"""
    def __init__(self, editor_instance, *args, **kwargs):
        self.editor = editor_instance
        super().__init__(*args, **kwargs)
    
    def log_message(self, format, *args):
        # 禁用日志输出
        pass
    
    def do_GET(self):
        """处理GET请求"""
        if self.path == '/':
            # 获取当前编辑器中的HTML内容
            html_content = self.editor.get_combined_html()
            
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html_content.encode('utf-8'))
        elif self.path.startswith('/static/'):
            # 处理静态文件请求
            file_path = self.path[8:]  # 移除 '/static/' 前缀
            if os.path.exists(file_path) and os.path.isfile(file_path):
                try:
                    with open(file_path, 'rb') as f:
                        content = f.read()
                    
                    self.send_response(200)
                    if file_path.endswith('.css'):
                        self.send_header('Content-type', 'text/css')
                    elif file_path.endswith('.js'):
                        self.send_header('Content-type', 'application/javascript')
                    else:
                        self.send_header('Content-type', 'application/octet-stream')
                    self.end_headers()
                    self.wfile.write(content)
                except Exception as e:
                    self.send_error(404, f"File not found: {str(e)}")
            else:
                self.send_error(404, "File not found")
        else:
            self.send_error(404, "Page not found")

class WebPageEditor:
    def __init__(self, root):
        # 加载配置
        self.config = self.load_config()
        
        self.root = root
        self.root.title("网页创建编辑器 - 专业与小白版")
        
        # 根据配置设置窗口大小
        width = self.config.get("window", {}).get("width", 1200)
        height = self.config.get("window", {}).get("height", 800)
        self.root.geometry(f"{width}x{height}")
        
        # Web服务器相关
        self.server = None
        self.server_thread = None
        self.server_port = 8000
        
        # 多文件管理
        self.open_files = {}  # 存储打开的文件 {file_path: notebook_tab}
        self.current_file_path = None  # 当前活动文件路径
        
        # 创建主框架
        self.main_frame = ttk.Frame(root)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 创建菜单栏
        self.create_menu()
        
        # 创建工具栏
        self.create_toolbar()
        
        # 创建编辑器区域
        self.create_editor_area()
        
        # 应用主题
        self.apply_theme()
        
        # 默认HTML模板
        self.default_html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>我的网页</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 {
            color: #333;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>欢迎使用网页编辑器</h1>
        <p>这是一个简单的网页编辑器，您可以在这里编辑HTML、CSS和JavaScript。</p>
    </div>
    <script>
        // 在这里添加JavaScript代码
        console.log("页面加载完成");
    </script>
</body>
</html>"""
        
        # 使用after方法确保GUI组件完全初始化后再创建默认文件
        self.root.after(100, self.create_new_file)

        # 绑定窗口关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def load_config(self):
        """加载配置文件"""
        config_path = "config.json"
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"加载配置文件失败: {e}")
        
        # 默认配置
        return {
            "editor": {
                "font_size": 14,
                "font_family": "Consolas",
                "theme": "light",
                "auto_preview": True
            },
            "window": {
                "width": 1200,
                "height": 800,
                "split_position": 600
            },
            "recent_files": [],
            "templates": {
                "default": "basic"
            },
            "themes": {
                "light": {
                    "bg": "#ffffff",
                    "fg": "#000000",
                    "insert_bg": "#000000",
                    "select_bg": "#c0c0c0"
                },
                "dark": {
                    "bg": "#2b2b2b",
                    "fg": "#ffffff",
                    "insert_bg": "#ffffff",
                    "select_bg": "#4b4b4b"
                }
            },
            "max_recent_files": 10,
            "server": {
                "port": 8000,
                "auto_start": False
            }
        }
    
    def save_config(self):
        """保存配置文件"""
        try:
            with open("config.json", 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存配置文件失败: {e}")

    def apply_theme(self):
        """应用主题"""
        theme_name = self.config.get("editor", {}).get("theme", "light")
        themes = self.config.get("themes", {})
        theme = themes.get(theme_name, themes.get("light", {}))
        
        # 应用到预览区域
        self.preview_text.configure(
            bg=theme.get("bg", "#ffffff"),
            fg=theme.get("fg", "#000000"),
            insertbackground=theme.get("insert_bg", "#000000"),
            selectbackground=theme.get("select_bg", "#c0c0c0")
        )
        
        # 应用到当前标签页的编辑器
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            for editor in [tab_data["html_editor"], tab_data["css_editor"], tab_data["js_editor"]]:
                if editor:
                    editor.configure(
                        bg=theme.get("bg", "#ffffff"),
                        fg=theme.get("fg", "#000000"),
                        insertbackground=theme.get("insert_bg", "#000000"),
                        selectbackground=theme.get("select_bg", "#c0c0c0")
                    )

    def switch_theme(self, theme_name):
        """切换主题"""
        self.config["editor"]["theme"] = theme_name
        self.apply_theme()
        self.save_config()

    def create_menu(self):
        self.menu_bar = tk.Menu(self.root)
        
        # 文件菜单
        file_menu = tk.Menu(self.menu_bar, tearoff=0)
        file_menu.add_command(label="新建", command=self.create_new_file, accelerator="Ctrl+N")
        file_menu.add_command(label="打开", command=self.open_file, accelerator="Ctrl+O")
        file_menu.add_command(label="保存", command=self.save_file, accelerator="Ctrl+S")
        file_menu.add_command(label="另存为", command=self.save_as_file)
        file_menu.add_command(label="保存所有", command=self.save_all_files)
        file_menu.add_separator()
        file_menu.add_command(label="关闭当前文件", command=self.close_current_file)
        file_menu.add_command(label="关闭所有文件", command=self.close_all_files)
        
        # 最近文件菜单
        self.recent_menu = tk.Menu(file_menu, tearoff=0)
        file_menu.add_cascade(label="最近文件", menu=self.recent_menu)
        
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        self.menu_bar.add_cascade(label="文件", menu=file_menu)
        
        # 编辑菜单
        edit_menu = tk.Menu(self.menu_bar, tearoff=0)
        edit_menu.add_command(label="撤销", command=self.undo, accelerator="Ctrl+Z")
        edit_menu.add_command(label="重做", command=self.redo, accelerator="Ctrl+Y")
        edit_menu.add_separator()
        edit_menu.add_command(label="剪切", command=self.cut, accelerator="Ctrl+X")
        edit_menu.add_command(label="复制", command=self.copy, accelerator="Ctrl+C")
        edit_menu.add_command(label="粘贴", command=self.paste, accelerator="Ctrl+V")
        edit_menu.add_separator()
        edit_menu.add_command(label="查找", command=self.show_find_dialog, accelerator="Ctrl+F")
        edit_menu.add_command(label="替换", command=self.show_replace_dialog, accelerator="Ctrl+H")
        self.menu_bar.add_cascade(label="编辑", menu=edit_menu)
        
        # 预览菜单
        preview_menu = tk.Menu(self.menu_bar, tearoff=0)
        preview_menu.add_command(label="在浏览器中预览", command=self.preview_in_browser)
        preview_menu.add_command(label="在编辑器中预览", command=self.preview_in_editor)
        preview_menu.add_command(label="启动实时预览服务器", command=self.start_server)
        preview_menu.add_command(label="停止实时预览服务器", command=self.stop_server)
        preview_menu.add_command(label="全屏预览", command=self.fullscreen_preview)
        self.menu_bar.add_cascade(label="预览", menu=preview_menu)
        
        # 服务器菜单
        server_menu = tk.Menu(self.menu_bar, tearoff=0)
        server_menu.add_command(label="启动服务器", command=self.start_server)
        server_menu.add_command(label="停止服务器", command=self.stop_server)
        server_menu.add_command(label="重启服务器", command=self.restart_server)
        server_menu.add_command(label="服务器设置", command=self.show_server_settings)
        self.menu_bar.add_cascade(label="服务器", menu=server_menu)
        
        # 模板菜单
        template_menu = tk.Menu(self.menu_bar, tearoff=0)
        template_menu.add_command(label="基本网页", command=lambda: self.load_template("basic"))
        template_menu.add_command(label="公司主页", command=lambda: self.load_template("company"))
        template_menu.add_command(label="个人博客", command=lambda: self.load_template("blog"))
        template_menu.add_command(label="产品展示", command=lambda: self.load_template("product"))
        self.menu_bar.add_cascade(label="模板", menu=template_menu)
        
        # 主题菜单
        theme_menu = tk.Menu(self.menu_bar, tearoff=0)
        theme_menu.add_command(label="浅色主题", command=lambda: self.switch_theme("light"))
        theme_menu.add_command(label="深色主题", command=lambda: self.switch_theme("dark"))
        self.menu_bar.add_cascade(label="主题", menu=theme_menu)
        
        self.root.config(menu=self.menu_bar)
        
        # 更新最近文件菜单
        self.update_recent_menu()

    def create_toolbar(self):
        self.toolbar = ttk.Frame(self.main_frame)
        self.toolbar.pack(fill=tk.X, pady=(0, 10))
        
        # 工具按钮
        ttk.Button(self.toolbar, text="新建", command=self.create_new_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="打开", command=self.open_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="保存", command=self.save_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="预览", command=self.preview_in_browser).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="模板", command=self.show_templates).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="启动服务器", command=self.start_server).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="停止服务器", command=self.stop_server).pack(side=tk.LEFT, padx=2)
        
        # 网页编写功能按钮
        ttk.Separator(self.toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        ttk.Label(self.toolbar, text="网页编写:").pack(side=tk.LEFT, padx=(5, 2))
        ttk.Button(self.toolbar, text="添加标题", command=self.add_heading).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="添加段落", command=self.add_paragraph).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="添加图片", command=self.add_image).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="添加链接", command=self.add_link).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="添加列表", command=self.add_list).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="添加表格", command=self.add_table).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="添加按钮", command=self.add_button).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="添加输入框", command=self.add_input).pack(side=tk.LEFT, padx=2)
        
        # CSS样式功能按钮
        ttk.Separator(self.toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        ttk.Label(self.toolbar, text="CSS样式:").pack(side=tk.LEFT, padx=(5, 2))
        ttk.Button(self.toolbar, text="文本样式", command=self.add_text_style).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="布局样式", command=self.add_layout_style).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="边框样式", command=self.add_border_style).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="背景样式", command=self.add_background_style).pack(side=tk.LEFT, padx=2)
        
        # JavaScript功能按钮
        ttk.Separator(self.toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        ttk.Label(self.toolbar, text="JS功能:").pack(side=tk.LEFT, padx=(5, 2))
        ttk.Button(self.toolbar, text="事件处理", command=self.add_event_handler).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="函数定义", command=self.add_function).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="DOM操作", command=self.add_dom_manipulation).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="AJAX请求", command=self.add_ajax_request).pack(side=tk.LEFT, padx=2)
        
        # 预览功能按钮
        ttk.Separator(self.toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        ttk.Label(self.toolbar, text="预览:").pack(side=tk.LEFT, padx=(5, 2))
        ttk.Button(self.toolbar, text="刷新预览", command=self.update_preview).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="全屏预览", command=self.fullscreen_preview).pack(side=tk.LEFT, padx=2)
        
        # 服务器功能按钮
        ttk.Separator(self.toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        ttk.Label(self.toolbar, text="服务器:").pack(side=tk.LEFT, padx=(5, 2))
        ttk.Button(self.toolbar, text="重启", command=self.restart_server).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="设置", command=self.show_server_settings).pack(side=tk.LEFT, padx=2)

    def create_editor_area(self):
        # 创建主分隔框架 - 使用左右分隔
        self.main_paned_window = ttk.PanedWindow(self.main_frame, orient=tk.HORIZONTAL)
        self.main_paned_window.pack(fill=tk.BOTH, expand=True)
        
        # 左侧：文件标签页和编辑器区域
        left_frame = ttk.Frame(self.main_paned_window)
        self.main_paned_window.add(left_frame, weight=1)
        
        # 创建文件标签页
        self.notebook = ttk.Notebook(left_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # 右侧：预览和服务器状态区域
        right_frame = ttk.Frame(self.main_paned_window)
        self.main_paned_window.add(right_frame, weight=1)
        
        # 创建垂直分隔框架 - 预览和服务器状态上下布局
        self.right_paned_window = ttk.PanedWindow(right_frame, orient=tk.VERTICAL)
        self.right_paned_window.pack(fill=tk.BOTH, expand=True)
        
        # 上半部分：预览区域
        preview_frame = ttk.LabelFrame(self.right_paned_window, text="实时预览", padding=5)
        self.right_paned_window.add(preview_frame, weight=3)
        
        preview_scrollbar = ttk.Scrollbar(preview_frame)
        preview_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 获取字体设置
        font_family = self.config.get("editor", {}).get("font_family", "Consolas")
        font_size = self.config.get("editor", {}).get("font_size", 14)
        font = (font_family, font_size)
        
        self.preview_text = tk.Text(preview_frame, wrap=tk.WORD, yscrollcommand=preview_scrollbar.set, 
                                   state=tk.DISABLED, font=font)
        self.preview_text.pack(fill=tk.BOTH, expand=True)
        
        preview_scrollbar.config(command=self.preview_text.yview)
        
        # 下半部分：服务器状态区域
        server_frame = ttk.LabelFrame(self.right_paned_window, text="服务器状态", padding=5)
        self.right_paned_window.add(server_frame, weight=1)
        
        # 服务器状态标签
        self.server_status_label = ttk.Label(server_frame, text="服务器状态: 未运行", foreground="red")
        self.server_status_label.pack(pady=5)
        
        # 服务器地址标签
        self.server_address_label = ttk.Label(server_frame, text="地址: http://localhost:8000", font=("Arial", 9))
        self.server_address_label.pack(pady=5)
        
        # 服务器控制按钮
        server_button_frame = ttk.Frame(server_frame)
        server_button_frame.pack(pady=5)
        
        ttk.Button(server_button_frame, text="启动", command=self.start_server).pack(side=tk.LEFT, padx=2)
        ttk.Button(server_button_frame, text="停止", command=self.stop_server).pack(side=tk.LEFT, padx=2)
        ttk.Button(server_button_frame, text="重启", command=self.restart_server).pack(side=tk.LEFT, padx=2)
        
        # 浏览器打开按钮
        ttk.Button(server_button_frame, text="打开", command=lambda: webbrowser.open(f'http://localhost:{self.server_port}')).pack(side=tk.LEFT, padx=2)
        
        # 设置初始分隔位置
        self.root.after(100, lambda: [
            self.main_paned_window.sashpos(0, 600),
            self.right_paned_window.sashpos(0, 400)
        ])

    def create_file_tab(self, file_path=None):
        """创建新的文件标签页"""
        # 创建标签页框架
        tab_frame = ttk.Frame(self.notebook)
        
        # 如果没有指定文件路径，则创建临时文件名
        if file_path is None:
            file_path = f"未命名_{len(self.open_files) + 1}"
            is_temp = True
        else:
            is_temp = False
            
        # 添加标签页到notebook
        tab_name = os.path.basename(file_path) if not is_temp else file_path
        self.notebook.add(tab_frame, text=tab_name)
        
        # 创建水平分隔框架 - 三栏布局（HTML/CSS/JS）
        editor_paned_window = ttk.PanedWindow(tab_frame, orient=tk.HORIZONTAL)
        editor_paned_window.pack(fill=tk.BOTH, expand=True)
        
        # 左侧HTML编辑器
        html_frame = ttk.LabelFrame(editor_paned_window, text="HTML")
        editor_paned_window.add(html_frame, weight=1)
        
        html_scrollbar = ttk.Scrollbar(html_frame)
        html_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 获取字体设置
        font_family = self.config.get("editor", {}).get("font_family", "Consolas")
        font_size = self.config.get("editor", {}).get("font_size", 14)
        font = (font_family, font_size)
        
        html_editor = SyntaxHighlightingText(html_frame, wrap=tk.WORD, yscrollcommand=html_scrollbar.set, font=font)
        html_editor.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        html_scrollbar.config(command=html_editor.yview)
        
        # 中间CSS编辑器
        css_frame = ttk.LabelFrame(editor_paned_window, text="CSS")
        editor_paned_window.add(css_frame, weight=1)
        
        css_scrollbar = ttk.Scrollbar(css_frame)
        css_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        css_editor = SyntaxHighlightingText(css_frame, wrap=tk.WORD, yscrollcommand=css_scrollbar.set, font=font)
        css_editor.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        css_scrollbar.config(command=css_editor.yview)
        
        # 右侧JavaScript编辑器
        js_frame = ttk.LabelFrame(editor_paned_window, text="JavaScript")
        editor_paned_window.add(js_frame, weight=1)
        
        js_scrollbar = ttk.Scrollbar(js_frame)
        js_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        js_editor = SyntaxHighlightingText(js_frame, wrap=tk.WORD, yscrollcommand=js_scrollbar.set, font=font)
        js_editor.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        js_scrollbar.config(command=js_editor.yview)
        
        # 存储编辑器引用
        tab_data = {
            "frame": tab_frame,
            "paned_window": editor_paned_window,
            "html_editor": html_editor,
            "css_editor": css_editor,
            "js_editor": js_editor,
            "file_path": file_path,
            "is_temp": is_temp
        }
        
        # 绑定标签页切换事件
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)
        
        # 绑定编辑器事件
        self.bind_editor_events(html_editor, css_editor, js_editor)
        
        return tab_data

    def bind_editor_events(self, html_editor, css_editor, js_editor):
        """绑定编辑器事件"""
        # 设置文档监听器以自动更新预览（如果启用）
        if self.config.get("editor", {}).get("auto_preview", True):
            html_editor.bind('<KeyRelease>', lambda e: [self.update_preview(), html_editor.highlight_html(html_editor.get("1.0", tk.END))])
            css_editor.bind('<KeyRelease>', lambda e: [self.update_preview(), css_editor.highlight_css(css_editor.get("1.0", tk.END))])
            js_editor.bind('<KeyRelease>', lambda e: [self.update_preview(), js_editor.highlight_js(js_editor.get("1.0", tk.END))])
            
            # 当文本改变时也更新预览
            html_editor.bind('<Button-1>', lambda e: self.root.after(100, self.update_preview))
            css_editor.bind('<Button-1>', lambda e: self.root.after(100, self.update_preview))
            js_editor.bind('<Button-1>', lambda e: self.root.after(100, self.update_preview))
            
        # 绑定语法高亮事件
        html_editor.bind('<KeyRelease>', lambda e: html_editor.highlight_html(html_editor.get("1.0", tk.END)))
        css_editor.bind('<KeyRelease>', lambda e: css_editor.highlight_css(css_editor.get("1.0", tk.END)))
        js_editor.bind('<KeyRelease>', lambda e: js_editor.highlight_js(js_editor.get("1.0", tk.END)))
        
        # 初始语法高亮
        self.root.after(100, lambda: [
            html_editor.highlight_html(html_editor.get("1.0", tk.END)),
            css_editor.highlight_css(css_editor.get("1.0", tk.END)),
            js_editor.highlight_js(js_editor.get("1.0", tk.END))
        ])

    def on_tab_changed(self, event=None):
        """标签页切换事件"""
        current_tab_index = self.notebook.index("current")
        if current_tab_index >= 0:
            # 获取当前标签页
            current_tab = self.notebook.nametowidget(self.notebook.tabs()[current_tab_index])
            # 查找对应的文件路径
            for file_path, tab_data in self.open_files.items():
                if tab_data["frame"] == current_tab:
                    self.current_file_path = file_path
                    break

    def create_new_file(self):
        """创建新文件"""
        # 创建新的标签页
        tab_data = self.create_file_tab()
        file_path = tab_data["file_path"]
        
        # 添加到打开文件列表
        self.open_files[file_path] = tab_data
        
        # 设置为当前文件
        self.current_file_path = file_path
        
        # 设置默认内容
        html_editor = tab_data["html_editor"]
        html_editor.insert(tk.END, self.default_html)
        
        # 切换到新标签页
        tab_index = self.notebook.index("end") - 1
        self.notebook.select(tab_index)
        
        # 更新预览
        self.update_preview()
        
        # 更新标题
        self.root.title(f"网页创建编辑器 - {file_path}")

    def open_file(self):
        """打开文件"""
        file_path = filedialog.askopenfilename(
            title="打开HTML文件",
            filetypes=[("HTML文件", "*.html *.htm"), ("所有文件", "*.*")]
        )
        
        if file_path:
            # 检查文件是否已经打开
            if file_path in self.open_files:
                # 切换到已打开的标签页
                tab_data = self.open_files[file_path]
                tab_index = self.notebook.index(tab_data["frame"])
                self.notebook.select(tab_index)
                return
            
            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    content = file.read()
                    
                # 创建新的标签页
                tab_data = self.create_file_tab(file_path)
                
                # 添加到打开文件列表
                self.open_files[file_path] = tab_data
                
                # 设置为当前文件
                self.current_file_path = file_path
                
                # 设置内容
                html_editor = tab_data["html_editor"]
                html_editor.delete(1.0, tk.END)
                html_editor.insert(tk.END, content)
                
                # 切换到新标签页
                tab_index = self.notebook.index("end") - 1
                self.notebook.select(tab_index)
                
                # 更新预览
                self.update_preview()
                
                # 更新标题
                self.root.title(f"网页创建编辑器 - {os.path.basename(file_path)}")
                
                # 添加到最近文件列表
                self.add_recent_file(file_path)
                # 更新最近文件菜单
                self.update_recent_menu()
                
            except Exception as e:
                messagebox.showerror("错误", f"无法打开文件: {str(e)}")

    def save_file(self):
        """保存当前文件"""
        if not self.current_file_path:
            self.save_as_file()
            return
            
        tab_data = self.open_files.get(self.current_file_path)
        if not tab_data:
            return
            
        html_editor = tab_data["html_editor"]
        content = html_editor.get(1.0, tk.END)
        
        # 如果是临时文件，需要另存为
        if tab_data["is_temp"]:
            self.save_as_file()
            return
            
        try:
            with open(self.current_file_path, 'w', encoding='utf-8') as file:
                file.write(content)
            messagebox.showinfo("成功", "文件已保存")
            
            # 添加到最近文件列表
            self.add_recent_file(self.current_file_path)
            # 更新最近文件菜单
            self.update_recent_menu()
        except Exception as e:
            messagebox.showerror("错误", f"无法保存文件: {str(e)}")

    def save_as_file(self):
        """另存为"""
        if not self.current_file_path:
            return
            
        tab_data = self.open_files.get(self.current_file_path)
        if not tab_data:
            return
            
        html_editor = tab_data["html_editor"]
        content = html_editor.get(1.0, tk.END)
        
        file_path = filedialog.asksaveasfilename(
            title="保存HTML文件",
            defaultextension=".html",
            filetypes=[("HTML文件", "*.html"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as file:
                    file.write(content)
                    
                # 更新标签页标题
                tab_index = self.notebook.index(tab_data["frame"])
                self.notebook.tab(tab_index, text=os.path.basename(file_path))
                
                # 更新文件路径信息
                del self.open_files[self.current_file_path]
                tab_data["file_path"] = file_path
                tab_data["is_temp"] = False
                self.open_files[file_path] = tab_data
                self.current_file_path = file_path
                
                # 更新标题
                self.root.title(f"网页创建编辑器 - {os.path.basename(file_path)}")
                
                # 添加到最近文件列表
                self.add_recent_file(file_path)
                # 更新最近文件菜单
                self.update_recent_menu()
                
                messagebox.showinfo("成功", "文件已保存")
            except Exception as e:
                messagebox.showerror("错误", f"无法保存文件: {str(e)}")

    def save_all_files(self):
        """保存所有文件"""
        saved_count = 0
        error_count = 0
        
        for file_path, tab_data in self.open_files.items():
            try:
                html_editor = tab_data["html_editor"]
                content = html_editor.get(1.0, tk.END)
                
                # 只保存非临时文件
                if not tab_data["is_temp"]:
                    with open(file_path, 'w', encoding='utf-8') as file:
                        file.write(content)
                    saved_count += 1
                    
                    # 添加到最近文件列表
                    self.add_recent_file(file_path)
                else:
                    # 临时文件需要另存为
                    pass
                    
            except Exception as e:
                error_count += 1
                print(f"保存文件 {file_path} 时出错: {str(e)}")
        
        # 更新最近文件菜单
        self.update_recent_menu()
        
        if error_count == 0:
            messagebox.showinfo("成功", f"所有文件已保存 ({saved_count} 个文件)")
        else:
            messagebox.showwarning("完成", f"保存完成: {saved_count} 个文件成功, {error_count} 个文件失败")

    def close_current_file(self):
        """关闭当前文件"""
        if not self.current_file_path:
            return
            
        tab_data = self.open_files.get(self.current_file_path)
        if not tab_data:
            return
            
        # 移除标签页
        self.notebook.forget(tab_data["frame"])
        
        # 从打开文件列表中移除
        del self.open_files[self.current_file_path]
        
        # 更新当前文件
        if self.open_files:
            # 设置第一个打开的文件为当前文件
            self.current_file_path = next(iter(self.open_files))
        else:
            self.current_file_path = None
            
        # 如果没有打开的文件，创建一个新文件
        if not self.open_files:
            self.create_new_file()

    def close_all_files(self):
        """关闭所有文件"""
        # 关闭所有标签页
        for tab_data in self.open_files.values():
            self.notebook.forget(tab_data["frame"])
            
        # 清空打开文件列表
        self.open_files.clear()
        self.current_file_path = None
        
        # 创建一个新文件
        self.create_new_file()

    def undo(self):
        try:
            # 获取当前标签页的编辑器
            if self.current_file_path and self.current_file_path in self.open_files:
                tab_data = self.open_files[self.current_file_path]
                html_editor = tab_data["html_editor"]
                css_editor = tab_data["css_editor"]
                js_editor = tab_data["js_editor"]
                
                # 在当前激活的文本编辑器上执行撤销操作
                widget = self.root.focus_get()
                if widget in [html_editor, css_editor, js_editor]:
                    widget.edit_undo()
        except tk.TclError:
            pass

    def redo(self):
        try:
            # 获取当前标签页的编辑器
            if self.current_file_path and self.current_file_path in self.open_files:
                tab_data = self.open_files[self.current_file_path]
                html_editor = tab_data["html_editor"]
                css_editor = tab_data["css_editor"]
                js_editor = tab_data["js_editor"]
                
                # 在当前激活的文本编辑器上执行重做操作
                widget = self.root.focus_get()
                if widget in [html_editor, css_editor, js_editor]:
                    widget.edit_redo()
        except tk.TclError:
            pass

    def cut(self):
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            html_editor = tab_data["html_editor"]
            html_editor.event_generate("<<Cut>>")

    def copy(self):
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            html_editor = tab_data["html_editor"]
            html_editor.event_generate("<<Copy>>")

    def paste(self):
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            html_editor = tab_data["html_editor"]
            html_editor.event_generate("<<Paste>>")

    def preview_in_browser(self):
        content = self.get_current_html_content()
        if not content:
            content = self.default_html
        
        # 创建临时文件
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.html', encoding='utf-8') as temp_file:
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        # 在默认浏览器中打开
        webbrowser.open(f'file://{temp_file_path}')

    def preview_in_editor(self):
        # 获取当前HTML内容
        html_content = self.get_current_html_content()
        
        if not html_content:
            html_content = self.default_html
        
        # 更新预览区域
        self.preview_text.config(state=tk.NORMAL)
        self.preview_text.delete(1.0, tk.END)
        self.preview_text.insert(tk.END, html_content)
        self.preview_text.config(state=tk.DISABLED)

    def update_preview(self):
        self.preview_in_editor()

    def get_current_html_content(self):
        """获取当前HTML内容"""
        if not self.current_file_path or self.current_file_path not in self.open_files:
            return ""
            
        tab_data = self.open_files[self.current_file_path]
        html_editor = tab_data["html_editor"]
        css_editor = tab_data["css_editor"]
        js_editor = tab_data["js_editor"]
        
        html_content = html_editor.get("1.0", tk.END).strip()
        css_content = css_editor.get("1.0", tk.END).strip()
        js_content = js_editor.get("1.0", tk.END).strip()
        
        if not html_content:
            return ""
        
        # 如果HTML中没有<style>标签，添加CSS
        if "<style>" not in html_content and css_content:
            html_content = html_content.replace("</head>", f"  <style>\n{css_content}\n  </style>\n</head>")
        
        # 如果HTML中没有<script>标签，添加JS
        if "<script>" not in html_content and js_content:
            html_content = html_content.replace("</body>", f"  <script>\n{js_content}\n  </script>\n</body>")
        
        return html_content

    def get_combined_html(self):
        """获取合并后的HTML内容"""
        return self.get_current_html_content()

    def fullscreen_preview(self):
        """全屏预览"""
        # 获取当前HTML内容
        html_content = self.get_current_html_content()
        
        if not html_content:
            html_content = self.default_html
        
        # 创建全屏预览窗口
        preview_window = tk.Toplevel(self.root)
        preview_window.title("全屏预览")
        preview_window.geometry(f"{self.root.winfo_screenwidth()}x{self.root.winfo_screenheight()}+0+0")
        preview_window.attributes('-fullscreen', True)
        
        # 创建文本区域用于显示HTML内容
        font_family = self.config.get("editor", {}).get("font_family", "Consolas")
        font_size = self.config.get("editor", {}).get("font_size", 14)
        font = (font_family, font_size)
        
        preview_scrollbar = ttk.Scrollbar(preview_window)
        preview_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        preview_text = tk.Text(preview_window, wrap=tk.WORD, yscrollcommand=preview_scrollbar.set, 
                              state=tk.DISABLED, font=font)
        preview_text.pack(fill=tk.BOTH, expand=True)
        
        preview_scrollbar.config(command=preview_text.yview)
        
        # 在预览文本区域显示内容
        preview_text.config(state=tk.NORMAL)
        preview_text.delete(1.0, tk.END)
        preview_text.insert(tk.END, html_content)
        preview_text.config(state=tk.DISABLED)
        
        # 添加关闭按钮
        close_button = ttk.Button(preview_window, text="关闭全屏预览", 
                                 command=preview_window.destroy)
        close_button.pack(pady=10)

    def start_server(self):
        """启动内置Web服务器"""
        if self.server is not None:
            messagebox.showinfo("提示", "服务器已经在运行中")
            return
        
        try:
            # 获取端口配置
            self.server_port = self.config.get("server", {}).get("port", 8000)
            
            # 创建自定义请求处理器类
            def handler(*args, **kwargs):
                return SimpleHTTPRequestHandler(self, *args, **kwargs)
            
            # 创建服务器
            self.server = socketserver.TCPServer(("", self.server_port), handler)
            
            # 在单独的线程中启动服务器
            self.server_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
            self.server_thread.start()
            
            # 更新UI
            self.server_status_label.config(text="服务器状态: 运行中", foreground="green")
            self.server_address_label.config(text=f"地址: http://localhost:{self.server_port}")
            
            messagebox.showinfo("服务器启动", f"Web服务器已启动\n访问地址: http://localhost:{self.server_port}")
            
        except Exception as e:
            messagebox.showerror("错误", f"启动服务器失败: {str(e)}")

    def stop_server(self):
        """停止内置Web服务器"""
        if self.server is None:
            messagebox.showinfo("提示", "服务器未运行")
            return
        
        try:
            self.server.shutdown()
            self.server.server_close()
            self.server = None
            self.server_thread = None
            
            # 更新UI
            self.server_status_label.config(text="服务器状态: 未运行", foreground="red")
            self.server_address_label.config(text=f"地址: http://localhost:{self.server_port}")
            
            messagebox.showinfo("服务器停止", "Web服务器已停止")
        except Exception as e:
            messagebox.showerror("错误", f"停止服务器失败: {str(e)}")

    def restart_server(self):
        """重启服务器"""
        self.stop_server()
        # 等待一段时间确保服务器完全停止
        self.root.after(500, self.start_server)

    def show_server_settings(self):
        """显示服务器设置"""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("服务器设置")
        settings_window.geometry("300x150")
        settings_window.transient(self.root)
        settings_window.grab_set()
        
        # 获取当前端口
        current_port = self.config.get("server", {}).get("port", 8000)
        auto_start = self.config.get("server", {}).get("auto_start", False)
        
        # 端口设置
        ttk.Label(settings_window, text="服务器端口:").grid(row=0, column=0, sticky="w", padx=10, pady=10)
        port_entry = ttk.Entry(settings_window, width=20)
        port_entry.grid(row=0, column=1, padx=10, pady=10)
        port_entry.insert(0, str(current_port))
        
        # 自动启动选项
        auto_start_var = tk.BooleanVar(value=auto_start)
        auto_start_check = ttk.Checkbutton(settings_window, text="启动程序时自动启动服务器", 
                                          variable=auto_start_var)
        auto_start_check.grid(row=1, column=0, columnspan=2, sticky="w", padx=10, pady=5)
        
        # 保存设置按钮
        def save_settings():
            try:
                new_port = int(port_entry.get())
                if 1024 <= new_port <= 65535:  # 合法的用户端口范围
                    self.config["server"]["port"] = new_port
                    self.config["server"]["auto_start"] = auto_start_var.get()
                    self.save_config()
                    messagebox.showinfo("设置", "服务器设置已保存")
                    settings_window.destroy()
                else:
                    messagebox.showerror("错误", "端口号必须在1024-65535之间")
            except ValueError:
                messagebox.showerror("错误", "请输入有效的端口号")
        
        ttk.Button(settings_window, text="保存", command=save_settings).grid(row=2, column=0, columnspan=2, pady=20)

    def load_template(self, template_type):
        templates = {
            "basic": """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>基本网页模板</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 {
            color: #333;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>基本网页模板</h1>
        <p>这是一个基本的网页模板，您可以在此基础上进行修改。</p>
    </div>
    <script>
        // JavaScript代码
        console.log("基本网页模板加载完成");
    </script>
</body>
</html>""",
            "company": """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>公司主页</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 0;
            background-color: #f8f9fa;
        }
        header {
            background-color: #2c3e50;
            color: white;
            padding: 20px;
            text-align: center;
        }
        nav {
            background-color: #34495e;
            padding: 10px;
        }
        nav ul {
            list-style-type: none;
            margin: 0;
            padding: 0;
            display: flex;
            justify-content: center;
        }
        nav li {
            margin: 0 15px;
        }
        nav a {
            color: white;
            text-decoration: none;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }
        .hero {
            background-color: #ecf0f1;
            padding: 40px;
            text-align: center;
            margin: 20px 0;
        }
        footer {
            background-color: #2c3e50;
            color: white;
            text-align: center;
            padding: 20px;
            margin-top: 40px;
        }
    </style>
</head>
<body>
    <header>
        <h1>公司名称</h1>
        <p>公司标语</p>
    </header>
    <nav>
        <ul>
            <li><a href="#">首页</a></li>
            <li><a href="#">产品</a></li>
            <li><a href="#">服务</a></li>
            <li><a href="#">关于我们</a></li>
            <li><a href="#">联系我们</a></li>
        </ul>
    </nav>
    <div class="container">
        <div class="hero">
            <h2>欢迎访问我们的网站</h2>
            <p>我们提供高质量的产品和服务</p>
        </div>
        <div class="content">
            <h3>关于我们</h3>
            <p>这里是关于公司的详细介绍...</p>
        </div>
    </div>
    <footer>
        <p>&copy; 2025 公司名称. 保留所有权利.</p>
    </footer>
    <script>
        // 公司主页JavaScript代码
        console.log("公司主页加载完成");
    </script>
</body>
</html>""",
            "blog": """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>个人博客</title>
    <style>
        body {
            font-family: Georgia, serif;
            margin: 0;
            padding: 0;
            background-color: #f8f9fa;
            line-height: 1.6;
        }
        header {
            background-color: #34495e;
            color: white;
            padding: 40px 20px;
            text-align: center;
        }
        .container {
            max-width: 1000px;
            margin: 20px auto;
            padding: 20px;
            background-color: white;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .post {
            margin-bottom: 40px;
            padding-bottom: 20px;
            border-bottom: 1px solid #eee;
        }
        .post-title {
            color: #2c3e50;
            margin-top: 0;
        }
        .post-meta {
            color: #7f8c8d;
            font-size: 0.9em;
            margin-bottom: 15px;
        }
        .sidebar {
            float: right;
            width: 250px;
            margin-left: 20px;
            background-color: #ecf0f1;
            padding: 20px;
        }
        .main-content {
            margin-right: 290px;
        }
        footer {
            clear: both;
            text-align: center;
            padding: 20px;
            background-color: #ecf0f1;
            margin-top: 20px;
        }
    </style>
</head>
<body>
    <header>
        <h1>我的博客</h1>
        <p>分享知识，记录生活</p>
    </header>
    <div class="container">
        <div class="sidebar">
            <h3>分类</h3>
            <ul>
                <li><a href="#">技术</a></li>
                <li><a href="#">生活</a></li>
                <li><a href="#">旅行</a></li>
                <li><a href="#">读书</a></li>
            </ul>
            <h3>标签</h3>
            <p>Python, Web开发, 旅行, 阅读</p>
        </div>
        <div class="main-content">
            <article class="post">
                <h2 class="post-title">第一篇博客</h2>
                <div class="post-meta">发布于 2025年1月1日</div>
                <p>这是我的第一篇博客文章。在这里我会分享一些想法...</p>
            </article>
            <article class="post">
                <h2 class="post-title">第二篇博客</h2>
                <div class="post-meta">发布于 2025年1月5日</div>
                <p>这是我的第二篇博客文章，继续分享...</p>
            </article>
        </div>
    </div>
    <footer>
        <p>&copy; 2025 我的博客. 保留所有权利.</p>
    </footer>
    <script>
        // 博客页面JavaScript代码
        console.log("博客页面加载完成");
    </script>
</body>
</html>""",
            "product": """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>产品展示</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 0;
            background-color: #f8f9fa;
        }
        header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 60px 20px;
            text-align: center;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }
        .products {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin: 30px 0;
        }
        .product-card {
            background-color: white;
            border-radius: 8px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            overflow: hidden;
            transition: transform 0.3s;
        }
        .product-card:hover {
            transform: translateY(-5px);
        }
        .product-image {
            height: 200px;
            background-color: #ecf0f1;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #7f8c8d;
        }
        .product-info {
            padding: 20px;
        }
        .product-title {
            font-size: 1.2em;
            margin: 0 0 10px 0;
            color: #2c3e50;
        }
        .product-price {
            font-size: 1.3em;
            color: #e74c3c;
            font-weight: bold;
            margin: 10px 0;
        }
        .btn {
            display: inline-block;
            background-color: #3498db;
            color: white;
            padding: 10px 20px;
            text-decoration: none;
            border-radius: 5px;
            margin-top: 10px;
        }
        .btn:hover {
            background-color: #2980b9;
        }
    </style>
</head>
<body>
    <header>
        <h1>产品展示</h1>
        <p>我们的优质产品</p>
    </header>
    <div class="container">
        <h2>热门产品</h2>
        <div class="products">
            <div class="product-card">
                <div class="product-image">产品图片</div>
                <div class="product-info">
                    <h3 class="product-title">产品一</h3>
                    <p>产品描述...</p>
                    <div class="product-price">¥299.00</div>
                    <a href="#" class="btn">查看详情</a>
                </div>
            </div>
            <div class="product-card">
                <div class="product-image">产品图片</div>
                <div class="product-info">
                    <h3 class="product-title">产品二</h3>
                    <p>产品描述...</p>
                    <div class="product-price">¥199.00</div>
                    <a href="#" class="btn">查看详情</a>
                </div>
            </div>
            <div class="product-card">
                <div class="product-image">产品图片</div>
                <div class="product-info">
                    <h3 class="product-title">产品三</h3>
                    <p>产品描述...</p>
                    <div class="product-price">¥399.00</div>
                    <a href="#" class="btn">查看详情</a>
                </div>
            </div>
        </div>
    </div>
    <script>
        // 产品展示页面JavaScript代码
        console.log("产品展示页面加载完成");
    </script>
</body>
</html>"""
        }
        
        if template_type in templates:
            # 将模板内容设置到当前标签页的HTML编辑器中
            if self.current_file_path and self.current_file_path in self.open_files:
                tab_data = self.open_files[self.current_file_path]
                html_editor = tab_data["html_editor"]
                html_editor.delete(1.0, tk.END)
                html_editor.insert(tk.END, templates[template_type])
                self.update_preview()

    def show_templates(self):
        template_window = tk.Toplevel(self.root)
        template_window.title("选择模板")
        template_window.geometry("300x300")
        
        ttk.Label(template_window, text="选择一个模板:", font=("Arial", 12)).pack(pady=10)
        
        ttk.Button(template_window, text="基本网页", 
                  command=lambda: [self.load_template("basic"), template_window.destroy()]).pack(pady=5)
        ttk.Button(template_window, text="公司主页", 
                  command=lambda: [self.load_template("company"), template_window.destroy()]).pack(pady=5)
        ttk.Button(template_window, text="个人博客", 
                  command=lambda: [self.load_template("blog"), template_window.destroy()]).pack(pady=5)
        ttk.Button(template_window, text="产品展示", 
                  command=lambda: [self.load_template("product"), template_window.destroy()]).pack(pady=5)

    def add_recent_file(self, file_path):
        """添加最近打开的文件"""
        if file_path:
            recent_files = self.config.get("recent_files", [])
            max_files = self.config.get("max_recent_files", 10)
            
            # 如果文件已在列表中，先移除它
            if file_path in recent_files:
                recent_files.remove(file_path)
            
            # 添加文件到列表开头
            recent_files.insert(0, file_path)
            
            # 限制列表长度
            recent_files = recent_files[:max_files]
            
            self.config["recent_files"] = recent_files
            self.save_config()

    def open_recent_file(self, file_path):
        """打开最近的文件"""
        if os.path.exists(file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    content = file.read()
                    
                # 检查文件是否已经打开
                if file_path in self.open_files:
                    # 切换到已打开的标签页
                    tab_data = self.open_files[file_path]
                    tab_index = self.notebook.index(tab_data["frame"])
                    self.notebook.select(tab_index)
                    return
                    
                # 创建新的标签页
                tab_data = self.create_file_tab(file_path)
                
                # 添加到打开文件列表
                self.open_files[file_path] = tab_data
                
                # 设置为当前文件
                self.current_file_path = file_path
                
                # 设置内容
                html_editor = tab_data["html_editor"]
                html_editor.delete(1.0, tk.END)
                html_editor.insert(tk.END, content)
                
                # 切换到新标签页
                tab_index = self.notebook.index("end") - 1
                self.notebook.select(tab_index)
                
                # 更新预览
                self.update_preview()
                
                # 更新标题
                self.root.title(f"网页创建编辑器 - {os.path.basename(file_path)}")
                
                # 添加到最近文件列表
                self.add_recent_file(file_path)
            except Exception as e:
                messagebox.showerror("错误", f"无法打开文件: {str(e)}")
        else:
            messagebox.showerror("错误", f"文件不存在: {file_path}")
            # 从最近文件列表中移除不存在的文件
            recent_files = self.config.get("recent_files", [])
            if file_path in recent_files:
                recent_files.remove(file_path)
                self.config["recent_files"] = recent_files
                self.save_config()

    def update_recent_menu(self):
        """更新最近文件菜单"""
        # 清空现有菜单项
        self.recent_menu.delete(0, tk.END)
        
        # 添加最近文件列表
        recent_files = self.config.get("recent_files", [])
        if recent_files:
            for file_path in recent_files:
                file_name = os.path.basename(file_path)
                self.recent_menu.add_command(
                    label=file_name, 
                    command=lambda fp=file_path: self.open_recent_file(fp)
                )
        else:
            self.recent_menu.add_command(label="无最近文件", state=tk.DISABLED)

    def show_replace_dialog(self):
        """显示替换对话框"""
        replace_window = tk.Toplevel(self.root)
        replace_window.title("替换")
        replace_window.geometry("400x200")
        replace_window.transient(self.root)
        replace_window.grab_set()
        
        # 创建界面
        tk.Label(replace_window, text="查找:").grid(row=0, column=0, sticky="w", padx=10, pady=5)
        find_entry = tk.Entry(replace_window, width=30)
        find_entry.grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(replace_window, text="替换为:").grid(row=1, column=0, sticky="w", padx=10, pady=5)
        replace_entry = tk.Entry(replace_window, width=30)
        replace_entry.grid(row=1, column=1, padx=10, pady=5)
        
        # 按钮框架
        button_frame = tk.Frame(replace_window)
        button_frame.grid(row=2, column=0, columnspan=2, pady=10)
        
        # 获取当前激活的编辑器
        def get_active_editor():
            if self.current_file_path and self.current_file_path in self.open_files:
                tab_data = self.open_files[self.current_file_path]
                html_editor = tab_data["html_editor"]
                css_editor = tab_data["css_editor"]
                js_editor = tab_data["js_editor"]
                
                widget = self.root.focus_get()
                if widget in [html_editor, css_editor, js_editor]:
                    return widget
            return None  # 默认不使用任何编辑器
        
        def find_next():
            editor = get_active_editor()
            if editor:
                find_text = find_entry.get()
                if find_text:
                    start_pos = editor.search(find_text, "insert")
                    if start_pos:
                        end_pos = f"{start_pos}+{len(find_text)}c"
                        editor.tag_remove("sel", "1.0", tk.END)
                        editor.tag_add("sel", start_pos, end_pos)
                        editor.see(start_pos)
                        editor.focus_set()
        
        def replace_once():
            editor = get_active_editor()
            if editor:
                find_text = find_entry.get()
                replace_text = replace_entry.get()
                
                if find_text:
                    try:
                        # 获取当前选中的文本
                        selected_text = editor.get("sel.first", "sel.last")
                        if selected_text == find_text:
                            # 替换选中的文本
                            editor.delete("sel.first", "sel.last")
                            editor.insert("insert", replace_text)
                            # 继续查找下一个
                            find_next()
                    except tk.TclError:
                        # 如果没有选中文本，直接查找
                        find_next()
        
        def replace_all():
            editor = get_active_editor()
            if editor:
                find_text = find_entry.get()
                replace_text = replace_entry.get()
                
                if find_text:
                    content = editor.get("1.0", tk.END)
                    new_content = content.replace(find_text, replace_text)
                    editor.delete("1.0", tk.END)
                    editor.insert("1.0", new_content)
        
        # 创建按钮
        tk.Button(button_frame, text="查找下一个", command=find_next).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="替换", command=replace_once).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="替换全部", command=replace_all).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="关闭", command=replace_window.destroy).pack(side=tk.LEFT, padx=5)
        
        # 绑定回车键
        find_entry.bind("<Return>", lambda e: find_next())
        replace_entry.bind("<Return>", lambda e: replace_once())

    def show_find_dialog(self):
        """显示查找对话框"""
        find_window = tk.Toplevel(self.root)
        find_window.title("查找")
        find_window.geometry("400x120")
        find_window.transient(self.root)
        find_window.grab_set()
        
        # 创建界面
        tk.Label(find_window, text="查找:").grid(row=0, column=0, sticky="w", padx=10, pady=5)
        find_entry = tk.Entry(find_window, width=30)
        find_entry.grid(row=0, column=1, padx=10, pady=5)
        
        # 按钮框架
        button_frame = tk.Frame(find_window)
        button_frame.grid(row=1, column=0, columnspan=2, pady=10)
        
        # 获取当前激活的编辑器
        def get_active_editor():
            if self.current_file_path and self.current_file_path in self.open_files:
                tab_data = self.open_files[self.current_file_path]
                html_editor = tab_data["html_editor"]
                css_editor = tab_data["css_editor"]
                js_editor = tab_data["js_editor"]
                
                widget = self.root.focus_get()
                if widget in [html_editor, css_editor, js_editor]:
                    return widget
            return None  # 默认不使用任何编辑器
        
        def find_next():
            editor = get_active_editor()
            if editor:
                find_text = find_entry.get()
                if find_text:
                    start_pos = editor.search(find_text, "insert")
                    if start_pos:
                        end_pos = f"{start_pos}+{len(find_text)}c"
                        editor.tag_remove("sel", "1.0", tk.END)
                        editor.tag_add("sel", start_pos, end_pos)
                        editor.see(start_pos)
                        editor.focus_set()
                    else:
                        # 如果从当前位置没找到，从开头开始查找
                        start_pos = editor.search(find_text, "1.0")
                        if start_pos:
                            end_pos = f"{start_pos}+{len(find_text)}c"
                            editor.tag_remove("sel", "1.0", tk.END)
                            editor.tag_add("sel", start_pos, end_pos)
                            editor.see(start_pos)
                            editor.focus_set()
                        else:
                            messagebox.showinfo("查找", f"找不到 '{find_text}'")
        
        # 创建按钮
        tk.Button(button_frame, text="查找下一个", command=find_next).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="关闭", command=find_window.destroy).pack(side=tk.LEFT, padx=5)
        
        # 绑定回车键
        find_entry.bind("<Return>", lambda e: find_next())
        
        # 聚焦到输入框
        find_entry.focus_set()
        
    # 网页编写功能按钮的实现
    def add_heading(self):
        """添加标题"""
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            html_editor = tab_data["html_editor"]
            
            # 获取当前光标位置
            cursor_pos = html_editor.index(tk.INSERT)
            
            # 插入标题代码
            heading_code = "<h1>新标题</h1>\n"
            html_editor.insert(cursor_pos, heading_code)
            
            # 将光标移动到标题文本位置
            html_editor.mark_set(tk.INSERT, f"{cursor_pos}+4c")
            html_editor.focus_set()
            
            # 更新预览
            self.update_preview()

    def add_paragraph(self):
        """添加段落"""
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            html_editor = tab_data["html_editor"]
            
            # 获取当前光标位置
            cursor_pos = html_editor.index(tk.INSERT)
            
            # 插入段落代码
            paragraph_code = "<p>新段落内容</p>\n"
            html_editor.insert(cursor_pos, paragraph_code)
            
            # 将光标移动到段落文本位置
            html_editor.mark_set(tk.INSERT, f"{cursor_pos}+3c")
            html_editor.focus_set()
            
            # 更新预览
            self.update_preview()

    def add_image(self):
        """添加图片"""
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            html_editor = tab_data["html_editor"]
            
            # 获取当前光标位置
            cursor_pos = html_editor.index(tk.INSERT)
            
            # 插入图片代码
            image_code = '<img src="图片路径" alt="图片描述">\n'
            html_editor.insert(cursor_pos, image_code)
            
            # 将光标移动到src属性位置
            html_editor.mark_set(tk.INSERT, f"{cursor_pos}+10c")
            html_editor.focus_set()
            
            # 更新预览
            self.update_preview()

    def add_link(self):
        """添加链接"""
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            html_editor = tab_data["html_editor"]
            
            # 获取当前光标位置
            cursor_pos = html_editor.index(tk.INSERT)
            
            # 插入链接代码
            link_code = '<a href="链接地址">链接文本</a>\n'
            html_editor.insert(cursor_pos, link_code)
            
            # 将光标移动到href属性位置
            html_editor.mark_set(tk.INSERT, f"{cursor_pos}+9c")
            html_editor.focus_set()
            
            # 更新预览
            self.update_preview()

    def add_list(self):
        """添加列表"""
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            html_editor = tab_data["html_editor"]
            
            # 获取当前光标位置
            cursor_pos = html_editor.index(tk.INSERT)
            
            # 插入无序列表代码
            list_code = "<ul>\n  <li>列表项1</li>\n  <li>列表项2</li>\n</ul>\n"
            html_editor.insert(cursor_pos, list_code)
            
            # 将光标移动到第一个列表项位置
            html_editor.mark_set(tk.INSERT, f"{cursor_pos}+8c")
            html_editor.focus_set()
            
            # 更新预览
            self.update_preview()

    def add_table(self):
        """添加表格"""
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            html_editor = tab_data["html_editor"]
            
            # 获取当前光标位置
            cursor_pos = html_editor.index(tk.INSERT)
            
            # 插入表格代码
            table_code = "<table>\n  <tr>\n    <th>表头1</th>\n    <th>表头2</th>\n  </tr>\n  <tr>\n    <td>数据1</td>\n    <td>数据2</td>\n  </tr>\n</table>\n"
            html_editor.insert(cursor_pos, table_code)
            
            # 将光标移动到第一个表头位置
            html_editor.mark_set(tk.INSERT, f"{cursor_pos}+14c")
            html_editor.focus_set()
            
            # 更新预览
            self.update_preview()
        
    def add_button(self):
        """添加按钮"""
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            html_editor = tab_data["html_editor"]
            
            # 获取当前光标位置
            cursor_pos = html_editor.index(tk.INSERT)
            
            # 插入按钮代码
            button_code = '<button type="button">按钮文本</button>\n'
            html_editor.insert(cursor_pos, button_code)
            
            # 将光标移动到按钮文本位置
            html_editor.mark_set(tk.INSERT, f"{cursor_pos}+15c")
            html_editor.focus_set()
            
            # 更新预览
            self.update_preview()

    def add_input(self):
        """添加输入框"""
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            html_editor = tab_data["html_editor"]
            
            # 获取当前光标位置
            cursor_pos = html_editor.index(tk.INSERT)
            
            # 插入输入框代码
            input_code = '<input type="text" placeholder="输入提示">\n'
            html_editor.insert(cursor_pos, input_code)
            
            # 将光标移动到placeholder属性位置
            html_editor.mark_set(tk.INSERT, f"{cursor_pos}+23c")
            html_editor.focus_set()
            
            # 更新预览
            self.update_preview()
        
    # CSS样式功能按钮的实现
    def add_text_style(self):
        """添加文本样式"""
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            css_editor = tab_data["css_editor"]
            
            # 获取当前光标位置
            cursor_pos = css_editor.index(tk.INSERT)
            
            # 插入文本样式代码
            text_style_code = """/* 文本样式 */
.text-style {
    font-family: Arial, sans-serif;
    font-size: 16px;
    font-weight: normal;
    color: #333333;
    text-align: left;
    line-height: 1.5;
}
"""
            css_editor.insert(cursor_pos, text_style_code)
            
            # 将光标移动到类名位置
            css_editor.mark_set(tk.INSERT, f"{cursor_pos}+8c")
            css_editor.focus_set()
            
            # 更新预览
            self.update_preview()

    def add_layout_style(self):
        """添加布局样式"""
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            css_editor = tab_data["css_editor"]
            
            # 获取当前光标位置
            cursor_pos = css_editor.index(tk.INSERT)
            
            # 插入布局样式代码
            layout_style_code = """/* 布局样式 */
.container {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    width: 100%;
    max-width: 1200px;
    margin: 0 auto;
    padding: 20px;
}
"""
            css_editor.insert(cursor_pos, layout_style_code)
            
            # 将光标移动到类名位置
            css_editor.mark_set(tk.INSERT, f"{cursor_pos}+12c")
            css_editor.focus_set()
            
            # 更新预览
            self.update_preview()

    def add_border_style(self):
        """添加边框样式"""
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            css_editor = tab_data["css_editor"]
            
            # 获取当前光标位置
            cursor_pos = css_editor.index(tk.INSERT)
            
            # 插入边框样式代码
            border_style_code = """/* 边框样式 */
.bordered {
    border: 2px solid #cccccc;
    border-radius: 8px;
    padding: 15px;
    margin: 10px;
}
"""
            css_editor.insert(cursor_pos, border_style_code)
            
            # 将光标移动到类名位置
            css_editor.mark_set(tk.INSERT, f"{cursor_pos}+10c")
            css_editor.focus_set()
            
            # 更新预览
            self.update_preview()

    def add_background_style(self):
        """添加背景样式"""
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            css_editor = tab_data["css_editor"]
            
            # 获取当前光标位置
            cursor_pos = css_editor.index(tk.INSERT)
            
            # 插入背景样式代码
            background_style_code = """/* 背景样式 */
.bg-style {
    background-color: #f5f5f5;
    background-image: linear-gradient(45deg, #f5f5f5 25%, transparent 25%), 
                      linear-gradient(-45deg, #f5f5f5 25%, transparent 25%), 
                      linear-gradient(45deg, transparent 75%, #f5f5f5 75%), 
                      linear-gradient(-45deg, transparent 75%, #f5f5f5 75%);
    background-size: 20px 20px;
    background-position: 0 0, 0 10px, 10px -10px, -10px 0px;
}
"""
            css_editor.insert(cursor_pos, background_style_code)
            
            # 将光标移动到类名位置
            css_editor.mark_set(tk.INSERT, f"{cursor_pos}+10c")
            css_editor.focus_set()
            
            # 更新预览
            self.update_preview()
        
    # JavaScript功能按钮的实现
    def add_event_handler(self):
        """添加事件处理"""
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            js_editor = tab_data["js_editor"]
            
            # 获取当前光标位置
            cursor_pos = js_editor.index(tk.INSERT)
            
            # 插入事件处理代码
            event_handler_code = """// 事件处理示例
document.addEventListener('DOMContentLoaded', function() {
    // 获取按钮元素
    var button = document.getElementById('myButton');
    
    // 添加点击事件监听器
    button.addEventListener('click', function() {
        alert('按钮被点击了！');
    });
});
"""
            js_editor.insert(cursor_pos, event_handler_code)
            
            # 将光标移动到事件处理位置
            js_editor.mark_set(tk.INSERT, f"{cursor_pos}+50c")
            js_editor.focus_set()
            
            # 更新预览
            self.update_preview()

    def add_function(self):
        """添加函数定义"""
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            js_editor = tab_data["js_editor"]
            
            # 获取当前光标位置
            cursor_pos = js_editor.index(tk.INSERT)
            
            # 插入函数定义代码
            function_code = """// 函数定义示例
function calculateSum(a, b) {
    return a + b;
}

// 调用函数
var result = calculateSum(5, 3);
console.log('计算结果: ' + result);
"""
            js_editor.insert(cursor_pos, function_code)
            
            # 将光标移动到函数名位置
            js_editor.mark_set(tk.INSERT, f"{cursor_pos}+9c")
            js_editor.focus_set()
            
            # 更新预览
            self.update_preview()

    def add_dom_manipulation(self):
        """添加DOM操作"""
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            js_editor = tab_data["js_editor"]
            
            # 获取当前光标位置
            cursor_pos = js_editor.index(tk.INSERT)
            
            # 插入DOM操作代码
            dom_code = """// DOM操作示例
function updateContent() {
    // 获取元素
    var element = document.getElementById('content');
    
    // 修改元素内容
    element.innerHTML = '<p>这是通过JavaScript更新的内容</p>';
    
    // 修改元素样式
    element.style.color = '#336699';
    element.style.fontSize = '18px';
}
"""
            js_editor.insert(cursor_pos, dom_code)
            
            # 将光标移动到函数名位置
            js_editor.mark_set(tk.INSERT, f"{cursor_pos}+9c")
            js_editor.focus_set()
            
            # 更新预览
            self.update_preview()

    def add_ajax_request(self):
        """添加AJAX请求"""
        if self.current_file_path and self.current_file_path in self.open_files:
            tab_data = self.open_files[self.current_file_path]
            js_editor = tab_data["js_editor"]
            
            # 获取当前光标位置
            cursor_pos = js_editor.index(tk.INSERT)
            
            # 插入AJAX请求代码
            ajax_code = """// AJAX请求示例
function fetchData() {
    // 创建XMLHttpRequest对象
    var xhr = new XMLHttpRequest();
    
    // 配置请求
    xhr.open('GET', 'https://api.example.com/data', true);
    
    // 设置响应处理
    xhr.onreadystatechange = function() {
        if (xhr.readyState === 4 && xhr.status === 200) {
            // 请求成功
            var data = JSON.parse(xhr.responseText);
            console.log('获取的数据:', data);
        } else if (xhr.readyState === 4) {
            // 请求失败
            console.error('请求失败，状态码:', xhr.status);
        }
    };
    
    // 发送请求
    xhr.send();
}
"""
            js_editor.insert(cursor_pos, ajax_code)
            
            # 将光标移动到函数名位置
            js_editor.mark_set(tk.INSERT, f"{cursor_pos}+9c")
            js_editor.focus_set()
            
            # 更新预览
            self.update_preview()
        
    def on_closing(self):
        """窗口关闭事件处理"""
        # 停止服务器
        if self.server is not None:
            self.stop_server()
        
        # 保存配置
        self.save_config()
        
        # 关闭窗口
        self.root.destroy()

def main():
    root = tk.Tk()
    app = WebPageEditor(root)
    root.mainloop()

if __name__ == "__main__":
    main()