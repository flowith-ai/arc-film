# arc-film 圆弧宣传片

[English](README.md) · 中文

<p align="center"><img src="docs/harbin.gif" width="800" alt="Harbin, made with arc-film"></p>

**输入一个词，出一支 20–30 秒的宣传片。** 城市、学校、公司、产品，或任何你感兴趣的东西都行。Agent 会找出 30 多样真实细节，每样都拍成同一道圆弧，再写一段新配乐，卡着节拍越剪越快。

- **在 Flowith 一键做同款**：https://flowith.io/community/arc-film-one-word-one-promo-film
- 用 [Flowith](https://flowith.io) 上的 Codex（GPT-6.3 Astra）、Nano Banana 3、Magi-2 和 Seed Audio 1.5 做成。

项目里有五样东西：

- **Agent 技能** [`SKILL.md`](SKILL.md)：教 Agent 采风、找母形、写镜头表、出图出动作，最后检查再交付。
- **风格规范** [`docs/STYLE.md`](docs/STYLE.md)：规定节奏曲线、圆弧的位置和大小、色场、字幕、运动、配乐，以及交付前要过的几道检查。
- **一条命令出片** `scripts/render.py`：读出配乐的节拍，把 30–45 个切点卡在节拍上；每张静图都会动，字幕始终看得清；导出 16:9 或 9:16 的 H.264。
- **圆弧位置可检查** `scripts/arc_guide.py`：画一张构图参考图给出图模型照着摆，每镜的圆弧都落在同一位置；再出一张把目标弧线叠在每张图上的联系表。
- **纯代码演示** `scripts/make_demo.py`：图和配乐都由代码画出来、合成出来，不用下载，不用任何外部素材，直接就能试。

## 快速开始

需要 Python 3.10+、带 `libx264` 的 FFmpeg、NumPy、Pillow、OpenCV，以及一款中文衬线字体和一款英文无衬线字体。Debian/Ubuntu 上这样装：

```bash
sudo apt-get install ffmpeg fonts-noto-cjk fonts-inter
python3 -m pip install -r requirements.txt
```

渲演示片，一分钟以内，什么都不用下载：

```bash
python3 scripts/make_demo.py
python3 scripts/render.py --language both                    # 横屏，中文下面一行英文
python3 scripts/render.py --aspect 9:16 --language en        # 竖屏，英文
```

成片在 `examples/demo/outputs/`。

**字体**：按下面的顺序找，用可变字体时会固定到易读的字重。
1. 环境变量 `ARC_FILM_CJK_FONT` / `ARC_FILM_LATIN_FONT`
2. 放进 `fonts/` 的字体文件
3. fontconfig
4. 常见系统路径（Noto Serif CJK、宋体、Inter、Helvetica、DejaVu）

## 做你自己的片子

1. 新建 `examples/<你的项目>/`，里面放一个 `assets/` 文件夹。
2. 采风，找 30 多样真实细节，选出这个主题自己反复出现的形状。Agent 照 [`SKILL.md`](SKILL.md) 一步步做，标准看 [`docs/STYLE.md`](docs/STYLE.md)。
3. 每镜按最终画幅单独出一张图，另做 4–5 段短动作视频和一段 20–30 秒的原创配乐。
4. 写 `shots.json`（格式见英文页或 `examples/demo/shots.json`），然后渲染：

```bash
python3 scripts/render.py --shots examples/<你的项目>/shots.json --aspect 16:9 --language both --out film.mp4
```

**参数**：
- `--language`：`zh` 只有中文，`en` 只有英文，`both` 中文下面一行英文。
- `--dry-run`：只检查文件，打印节拍和切点，不渲染。
- `--crf`：控制画质，默认 18。

## 原理

- **节拍**：用频谱通量找起音，用自相关估速度，按 120 BPM 先验并纠正半速，得到节拍网格。
- **切点**：用受约束的动态规划，把每个切点放在附近的重拍上。节奏照风格规范走「停、起、冲、收、亮名字」，最短不少于 5 帧。
- **画面**：静图逐帧缓推加横移，动作视频从指定秒数开始播，全片加轻微暗角。
- **字幕**：先量出字幕区的亮度，再用平滑渐变压暗，亮背景上也没有一道横线。Pillow 画字，FFmpeg 把画面和配乐一起编码。
- **检查**：素材比画幅小，渲染前就会发出警告。

运行测试：`python3 -m unittest discover -s tests -v`，覆盖切点规划、字幕对比、测速，以及演示片的完整规划。

## 示例

[`examples/harbin/outputs/`](examples/harbin/outputs) 是哈尔滨片的中英成片：39 个镜头，20 秒，用这套技能在 Flowith 上做成。只公开成片。

## 在 Flowith 上运行

同一套技能已经上线为 Flowith 社区模板：在「拍什么」里输入一个词，点「做同款」。Agent 会在云端机器上采风、出图、出动作镜头、写配乐，然后渲染成片：https://flowith.io/community/arc-film-one-word-one-promo-film

## 许可

- **代码和文档**：MIT 许可，见 [`LICENSE`](LICENSE)。
- **哈尔滨示例片**：由 Flowith 上的模型（Nano Banana 3、Magi-2、Seed Audio）生成，不适用 MIT 许可，使用时遵循相应服务条款。
- **演示片的图和配乐**：由 `scripts/make_demo.py` 在你自己的电脑上生成，归你。
- **字体**：项目不附带。Noto Serif CJK 和 Inter 采用 SIL Open Font License 1.1，见 [`fonts/README.md`](fonts/README.md)。运行时依赖的许可见 [`THIRD-PARTY-LICENSES.md`](THIRD-PARTY-LICENSES.md)。

## 贡献者

<a href="https://github.com/MBreakduGA"><img src="https://github.com/MBreakduGA.png" width="60" alt="MBreakduGA"></a>

- [@MBreakduGA](https://github.com/MBreakduGA)
