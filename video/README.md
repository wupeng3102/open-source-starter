# Storyboard to Video / 原创短视频生成器

Render a short, silent vertical MP4 from a JSON storyboard. No footage, network service, stock images, or watermarks. Scenes are drawn by code.

**[Preview / 下载样片](demo.mp4)** · 10 seconds · 540 × 960 · 24 fps.

Requires Python 3.9+ and FFmpeg with libx264.

```sh
python3 -m pip install -r video/requirements.txt
python3 video/render.py video/storyboard.json my-video.mp4
```

每个场景设置 `style`、`seconds`、`title` 和 `caption`。各场景不是换色：`orbit` 为轨道与光点、`rain` 为雨丝与水纹、`dawn` 为日出与远山。另有松月、莲舟两个诗词场景。顺序、时长和文案均可改，输入中文时用 `--font /path/to/cjk-font.ttc` 指定本机中文字体。项目不会上传字体或素材。

This first version renders scripted scenes only. It does not interpret a poem, generate narration, or synthesize footage.

## 诗词制作 / Poetry workflow

从[原创风格目录](styles.md)选分镜，再按[工作流](AGENTS.md)写 JSON、渲染、抽帧验收。古诗样片：[《山居秋暝》三句选段](poetry.mp4)（11 秒，无配音）。

```sh
python3 video/render.py video/poetry.json poem.mp4 --font /path/to/cjk-font.ttc
```
