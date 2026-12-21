import asyncio
from pathlib import Path

import aiohttp
import pandas as pd
from bs4 import BeautifulSoup
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = "https://www.pearvideo.com"
FIELDS = ["主题类型", "标题", "简介", "作者", "点赞数"]


async def crawl():
    # 只取网站当前三个栏目“最热”区，排除总榜、最新区及推荐视频。
    channels = {"音乐": "music", "人物": "category_1", "万象": "panorama"}
    rows = []
    limit = asyncio.Semaphore(2)
    async with aiohttp.ClientSession(trust_env=True, timeout=aiohttp.ClientTimeout(total=20)) as session:
        async def get(path):
            async with limit:
                await asyncio.sleep(0.8)
                async with session.get(BASE + "/" + path) as resp:
                    resp.raise_for_status()
                    return BeautifulSoup(await resp.text(), "html.parser")

        for category, path in channels.items():
            page = await get(path)
            cards = page.select("#listvideoListUl li")
            if not cards or not page.select_one("h1.category-title").get_text(strip=True).startswith(category):
                raise ValueError(f"{category}栏目结构已变化")
            for card in cards:
                fav = card.select_one(".fav")
                vid = fav["data-id"]
                assert card.select_one('a[href^="video_"]')["href"] == "video_" + vid
                title = card.select_one(".vervideo-title").get_text(strip=True)
                author = card.select_one(".column").get_text(strip=True)
                rows.append((category, title, author, fav.get_text(strip=True), vid))

        async def detail(vid):
            page = await get("video_" + vid)
            node = page.select_one(".summary")
            if not node or not page.select_one(f'.fav[data-id="{vid}"]'):
                raise ValueError(f"请核对视频 {vid} 的详情页")
            return vid, node.get_text(strip=True)

        df = pd.DataFrame(rows, columns=["主题类型", "标题", "作者", "点赞数", "编号"])
        df = df.drop_duplicates(["主题类型", "编号"])
        descriptions = dict(await asyncio.gather(*(detail(v) for v in df["编号"].unique())))
        df["简介"] = df["编号"].map(descriptions)
        df["来源"] = BASE + "/video_" + df["编号"]
        return df[FIELDS + ["来源"]]


def summarize(data):
    # 点赞数缺失时仍计入新闻总数，整类均缺失则保留空值。
    raw = data["点赞数"].astype("string").str.strip()
    valid = raw.str.fullmatch(r"[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+")
    likes = pd.to_numeric(raw.where(valid).str.replace(",", "", regex=False)).astype("Int64")
    groups = data.assign(点赞数=likes).groupby("主题类型")["点赞数"]
    stats = pd.DataFrame({"新闻总数": groups.size(), "点赞总量": groups.sum(min_count=1),
                          "点赞数缺失条数": groups.size() - groups.count()})
    stats["新闻占比"] = (stats["新闻总数"] / len(data)).map("{:.2%}".format)
    assert stats["新闻总数"].sum() == len(data)
    return stats.sort_values("点赞总量", ascending=False)


def draw(stats, source, folder):
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    for font in ["PingFang SC", "Hiragino Sans GB", "Heiti TC", "Microsoft YaHei",
                 "SimHei", "Noto Sans CJK SC", "Source Han Sans SC", "Arial Unicode MS"]:
        if font in fonts:
            plt.rcParams["font.family"] = font
            break
    colors = ["#17677B", "#E59149", "#469C87", "#7971AC", "#C75A66", "#78A6CC",
              "#AC774D", "#B78CB7", "#7E9255", "#D7B54D", "#556380", "#64C5C8"]
    palette = [colors[i % len(colors)] for i in range(len(stats))]
    fig, ax = plt.subplots(figsize=(9, 4.6), layout="constrained")
    totals = stats["点赞总量"]
    bars = ax.bar(stats.index, totals.fillna(0).astype(float), width=.57, color=palette)
    ax.bar_label(bars, labels=["缺失" if pd.isna(v) else f"{v:,}" for v in totals], padding=5)
    ax.set(ylabel="点赞数（次）", xlabel="主题类型", ylim=(0, max(1, totals.fillna(0).max()*1.2)))
    ax.set_title(source + "  |  各类型新闻点赞总量", loc="left", fontsize=16, pad=15)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=.2)
    fig.savefig(folder / "likes.png", dpi=160)
    plt.show()
    plt.close(fig)

    counts = stats["新闻总数"]
    fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
    wedges, _ = ax.pie(counts, colors=palette, startangle=90, counterclock=False,
                       wedgeprops={"edgecolor": "white", "linewidth": 1.6})
    labels = [f"{k}   {n} 条   {n/counts.sum():.1%}" for k, n in counts.items()]
    ax.legend(wedges, labels, loc="center left", bbox_to_anchor=(1, .5), frameon=False)
    ax.set_title(f"{source}  |  新闻数量占比（共 {counts.sum()} 条）", fontsize=16)
    fig.savefig(folder / "counts.png", dpi=160)
    plt.show()
    plt.close(fig)



def report(data):
    assert not data.isna().any().any() and data.ne("").all().all()
    stats = summarize(data)
    print(stats.to_string())
    data[FIELDS].to_csv("content.csv", index=False, encoding="utf-8-sig")
    data.to_csv("sources.csv", index=False, encoding="utf-8-sig")
    stats.to_csv("summary.csv", encoding="utf-8-sig")
    draw(stats, "梨视频栏目最热", Path("."))
    return stats


if __name__ == "__main__":
    data = asyncio.run(crawl())
    stats = report(data)
