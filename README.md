# 梨视频数据采集与分析

用 Python 异步采集梨视频公开页面，用 pandas 汇总数据，用 Matplotlib 绘图。两项练习均保留 2026 年 12 月 21 日的采集结果，可直接打开 Notebook 阅读代码和输出。

## 01 · 三个栏目最热视频

[查看 Notebook](pearvideo_live/pearvideo_live.ipynb) · [Python 脚本](pearvideo_live/pearvideo_live.py) · [文章与来源](pearvideo_live/sources.csv) · [统计结果](pearvideo_live/summary.csv)

梨视频排行榜已不显示教材中的分类导航。本次选取[人物](https://www.pearvideo.com/category_1)、[音乐](https://www.pearvideo.com/music)、[万象](https://www.pearvideo.com/panorama)首页的“最热”区。三个栏目各展示 4 条，合计 12 条、7,321 赞。饼图反映展示位的分配，不能据此推断全站内容占比。

| 栏目 | 视频数 | 点赞总量 |
|---|---:|---:|
| 人物 | 4 | 3,134 |
| 音乐 | 4 | 2,804 |
| 万象 | 4 | 1,383 |

![各栏目点赞总量](pearvideo_live/likes.png)
![各栏目文章数量占比](pearvideo_live/counts.png)

## 02 · 新知文章点赞数前 15 名

[查看 Notebook](xinzhi/xinzhi.ipynb) · [Python 脚本](xinzhi/xinzhi.py) · [文章与来源](xinzhi/xinzhi.csv) · [前 15 名](xinzhi/top15.csv) · [作者统计](xinzhi/authors.csv)

沿用教材中“新知”的分类编号 10，接口未返回栏目名称。取分类列表前 5 页，按视频编号去重后得到 67 篇。按单篇点赞数降序排列，同赞保留页面顺序。前 15 篇中，拆盒编辑部有 8 篇、老板联播 4 篇、一手Video 2 篇、动历史 1 篇。

![文章点赞数前 15 名](xinzhi/top15.png)

## 查看与运行

下载后打开根目录的 `index.html`，可离线浏览两份带输出的网页。也可将仓库根目录作为 GitHub Pages 的发布目录。

采集环境为 Python 3.12。若需重新采集，在项目根目录执行以下命令，或用安装相同依赖的 Jupyter 内核分别运行两份 Notebook。

```bash
python -m pip install -r requirements.txt
(cd pearvideo_live && python pearvideo_live.py)
(cd xinzhi && python xinzhi.py)
```

运行脚本会更新对应目录的 CSV 和 PNG。网站内容可能发生变化，HTML 保留本次导出结果。文章标题、简介与作者信息来自梨视频，原文链接见各目录的数据表。
