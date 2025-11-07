import javax.swing.*;
import java.awt.*;
import java.awt.event.ActionEvent;
import java.awt.event.ActionListener;
import java.io.*;
import java.nio.file.Files;
import java.nio.file.Paths;

public class SimpleWebEditor {
    private JFrame frame;
    private JTextArea htmlArea;
    private JTextArea cssArea;
    private JTextArea jsArea;
    private JEditorPane previewPane;
    private String currentFile = null;
    
    public SimpleWebEditor() {
        initializeGUI();
    }
    
    private void initializeGUI() {
        frame = new JFrame("网页创建编辑器 - Java版");
        frame.setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);
        frame.setSize(1200, 800);
        frame.setLocationRelativeTo(null);
        
        // 创建菜单栏
        JMenuBar menuBar = createMenuBar();
        frame.setJMenuBar(menuBar);
        
        // 创建主面板
        JSplitPane mainSplitPane = new JSplitPane(JSplitPane.HORIZONTAL_SPLIT);
        
        // 左侧编辑区域
        JTabbedPane editorTabbedPane = new JTabbedPane();
        htmlArea = new JTextArea();
        htmlArea.setFont(new Font("Consolas", Font.PLAIN, 14));
        JScrollPane htmlScrollPane = new JScrollPane(htmlArea);
        editorTabbedPane.addTab("HTML", htmlScrollPane);
        
        cssArea = new JTextArea();
        cssArea.setFont(new Font("Consolas", Font.PLAIN, 14));
        JScrollPane cssScrollPane = new JScrollPane(cssArea);
        editorTabbedPane.addTab("CSS", cssScrollPane);
        
        jsArea = new JTextArea();
        jsArea.setFont(new Font("Consolas", Font.PLAIN, 14));
        JScrollPane jsScrollPane = new JScrollPane(jsArea);
        editorTabbedPane.addTab("JavaScript", jsScrollPane);
        
        mainSplitPane.setLeftComponent(editorTabbedPane);
        
        // 右侧预览区域
        previewPane = new JEditorPane();
        previewPane.setEditable(false);
        previewPane.setContentType("text/html");
        JScrollPane previewScrollPane = new JScrollPane(previewPane);
        
        JPanel previewPanel = new JPanel(new BorderLayout());
        previewPanel.add(new JLabel("实时预览", SwingConstants.CENTER), BorderLayout.NORTH);
        previewPanel.add(previewScrollPane, BorderLayout.CENTER);
        
        JButton updatePreviewButton = new JButton("更新预览");
        updatePreviewButton.addActionListener(e -> updatePreview());
        previewPanel.add(updatePreviewButton, BorderLayout.SOUTH);
        
        mainSplitPane.setRightComponent(previewPanel);
        mainSplitPane.setDividerLocation(600);
        
        frame.add(mainSplitPane);
        
        // 设置默认内容
        String defaultHTML = "<!DOCTYPE html>\n" +
                "<html lang=\"zh-CN\">\n" +
                "<head>\n" +
                "    <meta charset=\"UTF-8\">\n" +
                "    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n" +
                "    <title>我的网页</title>\n" +
                "    <style>\n" +
                "        body {\n" +
                "            font-family: Arial, sans-serif;\n" +
                "            margin: 0;\n" +
                "            padding: 20px;\n" +
                "            background-color: #f5f5f5;\n" +
                "        }\n" +
                "        .container {\n" +
                "            max-width: 1200px;\n" +
                "            margin: 0 auto;\n" +
                "            background-color: white;\n" +
                "            padding: 20px;\n" +
                "            border-radius: 8px;\n" +
                "            box-shadow: 0 2px 10px rgba(0,0,0,0.1);\n" +
                "        }\n" +
                "        h1 {\n" +
                "            color: #333;\n" +
                "        }\n" +
                "    </style>\n" +
                "</head>\n" +
                "<body>\n" +
                "    <div class=\"container\">\n" +
                "        <h1>欢迎使用网页编辑器</h1>\n" +
                "        <p>这是一个简单的网页编辑器，您可以在这里编辑HTML、CSS和JavaScript。</p>\n" +
                "    </div>\n" +
                "    <script>\n" +
                "        // 在这里添加JavaScript代码\n" +
                "        console.log(\"页面加载完成\");\n" +
                "    </script>\n" +
                "</body>\n" +
                "</html>";
        
        htmlArea.setText(defaultHTML);
        updatePreview();
    }
    
    private JMenuBar createMenuBar() {
        JMenuBar menuBar = new JMenuBar();
        
        // 文件菜单
        JMenu fileMenu = new JMenu("文件");
        
        JMenuItem newItem = new JMenuItem("新建");
        newItem.addActionListener(e -> newFile());
        fileMenu.add(newItem);
        
        JMenuItem openItem = new JMenuItem("打开");
        openItem.addActionListener(e -> openFile());
        fileMenu.add(openItem);
        
        JMenuItem saveItem = new JMenuItem("保存");
        saveItem.addActionListener(e -> saveFile());
        fileMenu.add(saveItem);
        
        JMenuItem saveAsItem = new JMenuItem("另存为");
        saveAsItem.addActionListener(e -> saveAsFile());
        fileMenu.add(saveAsItem);
        
        fileMenu.addSeparator();
        
        JMenuItem exitItem = new JMenuItem("退出");
        exitItem.addActionListener(e -> System.exit(0));
        fileMenu.add(exitItem);
        
        menuBar.add(fileMenu);
        
        // 预览菜单
        JMenu previewMenu = new JMenu("预览");
        
        JMenuItem previewInBrowserItem = new JMenuItem("在浏览器中预览");
        previewInBrowserItem.addActionListener(e -> previewInBrowser());
        previewMenu.add(previewInBrowserItem);
        
        menuBar.add(previewMenu);
        
        return menuBar;
    }
    
    private void newFile() {
        htmlArea.setText("");
        cssArea.setText("");
        jsArea.setText("");
        currentFile = null;
        frame.setTitle("网页创建编辑器 - Java版 - 新文件");
    }
    
    private void openFile() {
        JFileChooser fileChooser = new JFileChooser();
        fileChooser.setFileFilter(new javax.swing.filechooser.FileNameExtensionFilter("HTML文件", "html", "htm"));
        int result = fileChooser.showOpenDialog(frame);
        
        if (result == JFileChooser.APPROVE_OPTION) {
            try {
                String content = new String(Files.readAllBytes(Paths.get(fileChooser.getSelectedFile().getAbsolutePath())));
                htmlArea.setText(content);
                currentFile = fileChooser.getSelectedFile().getAbsolutePath();
                frame.setTitle("网页创建编辑器 - Java版 - " + fileChooser.getSelectedFile().getName());
            } catch (IOException e) {
                JOptionPane.showMessageDialog(frame, "无法打开文件: " + e.getMessage(), "错误", JOptionPane.ERROR_MESSAGE);
            }
        }
    }
    
    private void saveFile() {
        if (currentFile != null) {
            try {
                FileWriter writer = new FileWriter(currentFile);
                writer.write(htmlArea.getText());
                writer.close();
                JOptionPane.showMessageDialog(frame, "文件已保存", "成功", JOptionPane.INFORMATION_MESSAGE);
            } catch (IOException e) {
                JOptionPane.showMessageDialog(frame, "无法保存文件: " + e.getMessage(), "错误", JOptionPane.ERROR_MESSAGE);
            }
        } else {
            saveAsFile();
        }
    }
    
    private void saveAsFile() {
        JFileChooser fileChooser = new JFileChooser();
        fileChooser.setFileFilter(new javax.swing.filechooser.FileNameExtensionFilter("HTML文件", "html"));
        int result = fileChooser.showSaveDialog(frame);
        
        if (result == JFileChooser.APPROVE_OPTION) {
            try {
                String filePath = fileChooser.getSelectedFile().getAbsolutePath();
                if (!filePath.endsWith(".html")) {
                    filePath += ".html";
                }
                
                FileWriter writer = new FileWriter(filePath);
                writer.write(htmlArea.getText());
                writer.close();
                
                currentFile = filePath;
                frame.setTitle("网页创建编辑器 - Java版 - " + fileChooser.getSelectedFile().getName());
                JOptionPane.showMessageDialog(frame, "文件已保存", "成功", JOptionPane.INFORMATION_MESSAGE);
            } catch (IOException e) {
                JOptionPane.showMessageDialog(frame, "无法保存文件: " + e.getMessage(), "错误", JOptionPane.ERROR_MESSAGE);
            }
        }
    }
    
    private void updatePreview() {
        String htmlContent = htmlArea.getText();
        String cssContent = cssArea.getText();
        String jsContent = jsArea.getText();
        
        if (htmlContent.trim().isEmpty()) {
            htmlContent = "<!DOCTYPE html><html><head><title>预览</title></head><body><p>编辑内容以查看预览</p></body></html>";
        }
        
        // 如果HTML中没有<style>标签，添加CSS
        if (!htmlContent.contains("<style>") && !cssContent.trim().isEmpty()) {
            htmlContent = htmlContent.replace("</head>", "  <style>\n" + cssContent + "\n  </style>\n</head>");
        }
        
        // 如果HTML中没有<script>标签，添加JS
        if (!htmlContent.contains("<script>") && !jsContent.trim().isEmpty()) {
            htmlContent = htmlContent.replace("</body>", "  <script>\n" + jsContent + "\n  </script>\n</body>");
        }
        
        previewPane.setText(htmlContent);
    }
    
    private void previewInBrowser() {
        try {
            String content = htmlArea.getText();
            if (content.trim().isEmpty()) {
                String defaultHTML = "<!DOCTYPE html><html><head><title>预览</title></head><body><p>编辑内容以查看预览</p></body></html>";
                content = defaultHTML;
            }
            
            File tempFile = File.createTempFile("preview", ".html");
            FileWriter writer = new FileWriter(tempFile);
            writer.write(content);
            writer.close();
            
            Desktop.getDesktop().browse(tempFile.toURI());
        } catch (Exception e) {
            JOptionPane.showMessageDialog(frame, "无法在浏览器中预览: " + e.getMessage(), "错误", JOptionPane.ERROR_MESSAGE);
        }
    }
    
    public void show() {
        frame.setVisible(true);
    }
    
    public static void main(String[] args) {
        SwingUtilities.invokeLater(() -> {
            try {
                UIManager.setLookAndFeel(UIManager.getSystemLookAndFeelClassName());
            } catch (Exception e) {
                e.printStackTrace();
            }
            
            new SimpleWebEditor().show();
        });
    }
}