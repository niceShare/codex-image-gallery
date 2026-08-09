# Codex Image Gallery

一个本地优先的图片管理网页。它会扫描你指定的文件夹，把分散的 Codex / AI 生成图片整理成可搜索、可分类、可预览的图库，并保留提示词、收藏、自定义标签和安全回收站。

[English](README.en.md)

## 特性

- 配置多个扫描目录，可新增、修改、删除并设置默认路径
- 支持 PNG、JPEG、WebP、GIF、AVIF、BMP、HEIC/HEIF、ICO、SVG 和 TIFF 图片
- 自动扫描目录符号链接并阻止链接循环，权限或文件读取问题会显示在扫描目录设置中
- 按扫描目录展示可展开的完整文件夹层级，点击任意层级即可筛选其所有下级图片
- 支持文件名、路径、分类、标签和提示词全文搜索
- 本地自动识别时间、角色、场景、道具、风格、类别、色调、画幅、清晰度、项目、来源和格式等维度
- 支持多维组合筛选与按月时间线浏览
- 自动读取图片旁的 `.json` 侧车元数据并展示生成提示词
- 图片卡片支持收藏和移到回收站，详情页支持标签编辑
- 列表支持勾选当前已显示图片，并可批量保存到指定目录、打包 ZIP、添加标签或移到回收站
- 配置角色库，单张或批量将图片复制到已有角色，或自动创建新角色目录
- 标签管理支持搜索、统计、批量重命名和删除
- 原图预览适配横图、竖图、超宽图和超长图，并支持缩放与拖动
- 本地 WEBP 缩略图缓存和分页加载，适合较大的图片目录
- 严格哈希重复检测，按“收藏、提示词、自定义标签”优先级保留，并将副本安全移到可恢复回收站
- 一键识别并清理 Codex 视频帧，图片及提示词侧车文件会移到可恢复回收站
- 浅色、深色、跟随系统三种主题
- 默认仅监听 `127.0.0.1`，数据不会上传到第三方服务
- macOS、Linux、Windows 启动脚本

## 快速开始

需要 Python 3.10 或更高版本。Pillow 用于生成缩略图，属于推荐依赖；没有 Pillow 时应用仍可运行，但会直接加载原图。

先克隆或下载仓库，然后在项目根目录运行：

```bash
python3 -m pip install -r requirements.txt
```

按系统启动：

- macOS：双击 `start.command`，或运行 `./start.command`
- Linux：运行 `./start.sh`
- Windows：双击 `start.bat`
- 通用方式：运行 `python3 server.py --open`

默认地址是 [http://127.0.0.1:4177](http://127.0.0.1:4177)。第一次启动会提供 `~/Pictures` 作为默认扫描路径；如果目录不存在，可在网页的“扫描目录设置”中直接修改。

## 角色库

先在侧栏打开“角色库设置”，选择一个已存在的文件夹作为角色库根目录。根目录下每个一级子文件夹代表一个角色。

在图片详情中点击“设为角色”，或在列表勾选图片后点击“添加到角色库”。可以选择已有角色，也可以直接输入新角色名称。应用会：

- 角色不存在时自动创建子文件夹
- 将图片和可用的提示词 JSON 侧车文件复制到角目录
- 遇到同名文件时自动追加序号，永不覆盖已有文件
- 图片已在目标角色目录时跳过重复复制

## 本地数据与隐私

默认状态目录是：

- macOS / Linux：`~/.codex-image-gallery`
- Windows：用户主目录下的 `.codex-image-gallery`

其中保存扫描路径、收藏、自定义标签、缩略图缓存和图库回收站。图片本身不会复制进仓库，也不会被上传。

为了兼容早期本地版本，如果应用目录的上一级已经存在 `.codex-image-library`，应用会继续使用它，不会迁移或丢失现有配置。

删除图片时，应用会先把图片及其提示词侧车文件移动到图库回收站。只有在回收站中执行“永久删除”或“清空回收站”才会真正删除文件。

## 配置

可通过环境变量覆盖默认位置：

```bash
CODEX_IMAGE_ROOT="$HOME/Pictures/AI" \
CODEX_IMAGE_STATE_DIR="$HOME/.codex-image-gallery" \
python3 server.py --open
```

常用参数：

```text
--host 127.0.0.1   监听地址
--port 4177        监听端口
--open             启动后打开浏览器
--allow-network    明确允许局域网访问
```

默认只允许本机访问。只有在信任的局域网中才应组合使用非本机 `--host` 和 `--allow-network`。

## 提示词侧车格式

应用会查找与图片同名的 `图片名.png.json` 或 `图片名.json`。以下字段会优先识别：

```json
{
  "prompt": "生成这张图片时使用的完整提示词",
  "category": "可选分类",
  "collection": "可选集合",
  "created_at": "2026-07-15T10:00:00+08:00"
}
```

也兼容 `final_prompt`、`image_prompt`、`generation_prompt`、`original_prompt` 等常见字段。

## 开发与测试

项目不需要前端构建步骤，后端使用 Python 标准库，前端使用原生 HTML / CSS / JavaScript。

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile server.py
node --check static/app.js
```

贡献方式见 [CONTRIBUTING.md](CONTRIBUTING.md)，安全问题见 [SECURITY.md](SECURITY.md)。

## 许可证

[MIT](LICENSE)
