# 贡献指南

感谢你改进 Codex Image Gallery。

## 开发环境

1. 安装 Python 3.10 或更高版本。
2. 创建虚拟环境并安装 `requirements.txt`。
3. 运行 `python3 server.py --open`。
4. 使用测试目录，不要把个人图片、提示词或 `.codex-image-gallery` 状态提交到仓库。

## 提交前检查

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile server.py
node --check static/app.js
```

请同时手动检查：

- 桌面和移动宽度下的搜索、分类和设置入口
- 横图、竖图、超宽图、超长图是否完整适应预览区
- 收藏、标签、回收站恢复和永久删除流程
- 浅色与深色主题的可读性和键盘焦点

## Pull Request

- 一个 Pull Request 只处理一个清晰问题。
- 描述改动原因、测试方式和涉及的文件操作风险。
- UI 变更请附改动前后截图。
- 不要提交真实图片库、个人绝对路径、访问令牌或其他隐私数据。
- 不要把默认监听地址改成公开网络地址。

提交代码即表示你同意以仓库的 MIT License 发布贡献。
