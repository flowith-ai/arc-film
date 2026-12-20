# arc-film 圆弧宣传片

[English](README.md) · 中文

<p align="center"><img src="docs/harbin.gif" width="800" alt="Harbin, made with arc-film"></p>

**输入一个词，出一支 20–30 秒的宣传片。** 城市、学校、公司、产品，或任何你感兴趣的东西都行。Agent 会找出 30 多样真实细节，真实照片和生成画面搭着用，每样都落在同一道圆弧上；再写一段新配乐，越剪越快，每一刀都在拍子上。

- **在 Flowith 一键做同款**：https://flowith.io/community/arc-film-one-word-one-promo-film
- 用 [Flowith](https://flowith.io) 上的 Codex（GPT-6.3 Astra）、Nano Banana 3、Magi-2 和 Seed Audio 1.5 做成。

项目里有五样东西：

- **Agent 技能** [`SKILL.md`](SKILL.md)：教 Agent 采风、找母形、写镜头表、出图出动作，最后检查再交付。
- **风格规范** [`docs/STYLE.md`](docs/STYLE.md)：规定节奏曲线、按主题选圆弧大小、真实照片和生成画面怎么搭、色场、字幕、运动、配乐，以及交付前要过的几道检查。
- **一条命令出片** `scripts/render.py`：精确测出配乐的速度，每个切点都落在拍子上，结尾名字卡落在配乐的重音上；每张图都对齐到圆弧，全片只有一个很慢的推镜，切镜时圆弧纹丝不动；相邻镜头的明暗和色调自动拉近，快剪不闪；字幕始终看得清；导出 16:9 或 9:16 的 H.264。
- **圆弧位置可检查** `scripts/arc_guide.py`：按这部片的圆弧大小画构图参考图给出图模型照着摆；出一张把目标弧线叠在每张图上的联系表；`fit` 能在真实照片里找出那个圆，让渲染器把照片对齐到圆弧上。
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
3. 按主题给整部片定一个圆弧大小（`full` 占满、`large` 大、`medium` 中、`small` 小，或直接给数字）。真实存在的东西用有授权的真实照片，用 `arc_guide.py fit` 对齐；其余每镜按最终画幅单独出一张图。另做 4–5 段短动作视频和一段 20–30 秒的原创配乐。
4. 写 `shots.json`（格式见英文页或 `examples/demo/shots.json`），然后渲染：

```bash
python3 scripts/render.py --shots examples/<你的项目>/shots.json --aspect 16:9 --language both,en --out film.mp4 --poster poster.jpg
```

**参数**：
- `--language`：`zh` 只有中文，`en` 只有英文，`both` 中文下面一行英文。写成 `both,en` 一次出两版。
- `--poster`：顺便存一张结尾名字卡的海报图。
- `--dry-run`：只检查文件，打印节拍和切点，不渲染。
- `--crf`：控制画质，默认 18。

## 原理

- **节拍**：用频谱通量找起音，自相关估速度（120 BPM 先验，纠正半速），再用最小二乘把周期和相位拟合到起音峰上，30 秒下来误差只有几毫秒。
- **重音**：配乐结尾「停一下再砸下来」的那一下，由响度跳变找出，结尾名字卡从这里开始。
- **节奏**：固定七段：开头、铺垫（每镜 2 拍）、主体（1 拍）、冲刺（半拍）、高潮（最大的画面停约 2.4 秒）、「这就是」落在配乐的停顿里、名字卡落在重音上。每一刀都在节拍网格上，冲刺段落在半拍上，优先选重拍。片单最后三镜就是高潮、「这就是」和名字卡；高潮最后半秒压暗到黑，「这就是」从黑里亮起，名字卡在重音上硬切进来；其余全是硬切，任何时候画面上只有一张图，不做叠化。视频模型改了取景的动态片段不会贴回底图里，这一镜直接用底图。
- **画面**：每帧用一次仿射变换把素材放到圆弧上：生成图照原构图，真实照片按它自己的圆对齐，动作视频先对齐回它的原图、再去掉镜头抖动。全片共用一个很慢的推镜，以圆弧为锚点，切镜时圆弧不动。大图先缩一次再动，细纹理不闪烁。
- **调色**：每镜一条色调曲线，把明暗和色调往相邻镜头拉近，快剪不闪；纯黑纯白不变。全片加轻微暗角。
- **字幕**：先量出字幕区的亮度，再用平滑渐变压暗，亮背景上也没有一道横线。Pillow 画字，FFmpeg 把画面和配乐一起编码。
- **检查**：素材比画幅小，渲染前就会发出警告。

运行测试：`python3 -m unittest discover -s tests -v`，覆盖拍点切镜、找重音、明暗拉平、照片对齐、推镜、圆弧大小、字幕对比、测速，以及演示片的完整规划。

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
