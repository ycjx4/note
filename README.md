# 加页手记路线提示器

本项目是围绕《第五人格》“加页手记”模式的本地小抄路线提示工具。它用于玩家人工判断当前小抄地图后，在工具中手动选择对应地图，查看地图图片，并按预先整理好的 JSON 路线逐段切换提示。

项目仓库：https://github.com/ycjx4/note.git

## 当前版本用途

当前最小验证版实现：

- 启动时递归扫描项目内 `map_images/`。
- 地图下拉框选项来自图片所在文件夹路径。
- 显示当前选择地图的图片。
- 读取 `routes/{map_id}.json`。
- 显示路线段标题、路线说明、到达提示和当前进度。
- 支持“上一步 / 下一步”切换，且不会越界。
- 支持打开/关闭地图显示区，关闭后不影响路线切换。
- 识别同目录 txt 路线草稿路径，并在 JSON 缺失时提示尚未转换。

当前版本不实现：

- 游戏自动操作。
- 读取游戏进程。
- 模拟键鼠。
- 视觉识别。
- 自动理解图片路线。
- 把路线提示硬编码进 UI 逻辑。

## 安装和运行

建议先安装依赖：

```bash
pip install -r requirements.txt
```

运行：

```bash
python main.py
```

图片显示使用 Pillow 读取 `.png`、`.jpg`、`.jpeg`、`.webp`。如果未安装 Pillow，程序不会崩溃，但 UI 会提示需要安装依赖后才能显示图片。

## 图片文件夹规则

程序只扫描项目内 `map_images/`，不会依赖固定的外部素材路径。外部素材路径可能变化，请先把图片整理或复制到 `map_images/` 后再运行。

支持图片格式：

- `.png`
- `.jpg`
- `.jpeg`
- `.webp`

示例结构：

```text
map_images/
├─ ┣/
│  └─ 侧门在下/
│     ├─ 左路右路.png
│     └─ route.txt
├─ ▁┃━/
│  └─ 侧门在上/
│     ├─ 左路右路下路.png
│     └─ route.txt
└─ ┗/
   └─ 侧门在中/
      ├─ 侧门在中.png
      └─ route.txt
```

UI 名称来自 `map_images/` 下的文件夹路径，不来自图片文件名。当某个文件夹内只有一张图片时，`map_id` 不加入图片文件名。

## map_id 生成规则

单图文件夹：

```text
map_images/┣/侧门在下/左路右路.png
```

生成：

```text
map_id: ┣__侧门在下
display_name: ┣ / 侧门在下
route: routes/┣__侧门在下.json
```

多图文件夹：

```text
map_images/┣/侧门在下/a.png
map_images/┣/侧门在下/b.png
```

生成：

```text
map_id: ┣__侧门在下__a
map_id: ┣__侧门在下__b
display_name: ┣ / 侧门在下 / a
display_name: ┣ / 侧门在下 / b
```

`map_id` 会保留中文和符号，但不会包含路径分隔符，也不会包含 `map_images` 根目录名。

早期“一侧__路线1/2/3”只是草稿命名；当前验证版已改为真实 UI 文件夹名。

## routes JSON 规则

正式路线提示来自 `routes/{map_id}.json`。JSON 示例：

```json
{
  "map_id": "┣__侧门在下",
  "display_name": "┣ / 侧门在下",
  "steps": [
    {
      "title": "0-1",
      "instruction": "左转直行",
      "arrival": "到达1"
    }
  ]
}
```

如果 JSON 不存在，UI 显示“该地图尚未配置路线提示。”；如果 JSON 格式错误，UI 显示“路线 JSON 格式错误，请检查文件。”

## txt 草稿

图片同目录下可以放 `route.txt` 或其他 `.txt` 草稿文件。当前版本只识别 txt 路径，用于在 JSON 缺失时提示“已发现路线草稿 txt，但尚未转换为 JSON。”。

当前版本不会自动解析 txt，也不会把 txt 混入 UI 逻辑。后续可以独立扩展 txt 到 JSON 草稿转换工具。

## 如何新增地图图片

1. 在 `map_images/` 下按地图形状、侧门位置等信息建立文件夹。
2. 把地图图片放入该文件夹。
3. 运行程序或点击“刷新地图列表”。
4. 确认下拉框中出现由文件夹路径生成的选项。

## 如何新增路线提示

1. 根据 UI 中的 `map_id` 创建 `routes/{map_id}.json`。
2. 在 JSON 的 `steps` 中按顺序写入 `title`、`instruction`、`arrival`。
3. 保存后重新选择地图或重启程序。

## 本次修改说明

本次实现了 Python + Tkinter 的最小验证版，新增图片递归扫描、真实文件夹命名 map_id、Pillow 图片显示、路线 JSON 加载、路线状态切换、txt 草稿提示和三份测试路线 JSON。

程序没有硬编码当前 D 盘素材路径；D 盘路径只作为本次整理测试素材的来源。
