import asyncio
from pathlib import Path
import aiohttp
import pandas as pd
from bs4 import BeautifulSoup
import matplotlib.pyplot as plt
from matplotlib import font_manager
from textwrap import fill

BASE = "https://www.pearvideo.com/"
PAGES = 5  # 取前五页，可按需要增加
FIELDS = ["主题类型", "标题", "简介", "作者", "点赞数"]

async def collect(pages=PAGES):
    rows = {}
    limit = asyncio.Semaphore(2)
    async with aiohttp.ClientSession(trust_env=True, timeout=aiohttp.ClientTimeout(total=25)) as session:
        async def get(path, params=None):
            async with limit:
                for attempt in range(3):
                    await asyncio.sleep(0.65 + attempt)
                    try:
                        async with session.get(BASE + path, params=params) as resp:
                            resp.raise_for_status()
                            return BeautifulSoup(await resp.text(), "html.parser")
                    except (aiohttp.ClientConnectionError, asyncio.TimeoutError):
                        if attempt == 2:
                            raise

        # 分类列表提供标题、作者、点赞数。按视频编号去重，保留首次出现的顺序。
        for start in range(0, pages * 24, 24):
            params = {"reqType": 5, "categoryId": 10, "start": start}
            page = await get("category_loading.jsp", params)
            cards = page.select("li.categoryem")
            if not cards:
                if "没有更多内容" in str(page):
                    break
                raise ValueError(f"偏移量 {start} 未返回文章")
            for card in cards:
                fav = card.select_one(".fav")
                vid = fav["data-id"]
                link = "video_" + vid
                assert card.select_one(f'a[href="{link}"]')
                title = card.select_one(".vervideo-title").get_text(strip=True)
                author = card.select_one(".column").get_text(strip=True)
                likes = fav.get_text(strip=True).replace(",", "")
                if not likes.isdecimal():
                    raise ValueError(f"{link} 点赞数需核对，原值为 {likes!r}")
                rows.setdefault(vid, ["新知", title, "", author, int(likes), BASE + link])

        async def add_summary(vid, row):
            page = await get("video_" + vid)
            if not page.select_one(f'.fav[data-id="{vid}"]'):
                raise ValueError(f"详情页编号不匹配 {vid}")
            summary = page.select_one(".summary") or page.select_one('meta[name="Description"]')
            row[2] = (summary.get("content") or summary.get_text(strip=True)) if summary else ""

        await asyncio.gather(*(add_summary(k, v) for k, v in rows.items()))
    df = pd.DataFrame(rows.values(), columns=FIELDS + ["来源"])
    assert df["来源"].is_unique and len(df) >= 15
    print(f"去重后共 {len(df)} 篇，简介为空 {df['简介'].eq('').sum()} 篇")
    return df

# 每篇文章单独排名，同赞时保留原页面顺序。
def ranking(df):
    top = df.sort_values("点赞数", ascending=False, kind="stable").head(15).copy()
    top.insert(0, "排名", range(1, 16))
    assert top["点赞数"].tolist() == sorted(df["点赞数"], reverse=True)[:15]
    authors = top.groupby("作者", sort=False)["排名"].apply(list).reset_index()
    authors["上榜篇数"] = authors["排名"].map(len)
    authors["排名"] = authors["排名"].map(lambda x: "、".join(map(str, x)))
    assert authors["上榜篇数"].sum() == 15
    df.to_csv("xinzhi.csv", index=False, encoding="utf-8-sig")
    top.to_csv("top15.csv", index=False, encoding="utf-8-sig")
    authors.to_csv("authors.csv", index=False, encoding="utf-8-sig")
    print(top[["排名", "标题", "作者", "点赞数"]].to_string(index=False))
    print("\n上榜作者及对应文章名次")
    print(authors.to_string(index=False))
    return top

def plot_top(top, n):
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    for font in ["PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "SimHei", "Noto Sans CJK SC"]:
        if font in fonts:
            plt.rcParams["font.family"] = font
            break
    fig, ax = plt.subplots(figsize=(14, 10))
    fig.subplots_adjust(left=.47, right=.94, top=.89, bottom=.08)
    fig.text(.045, .946, "梨视频 · 新知    |    文章点赞数前 15 名", fontsize=21, color="#14384a")
    fig.text(.045, .91, f"分类编号 10    /    去重后 {n} 篇    /    每根柱代表一篇文章，右侧标注点赞数及作者", fontsize=12, color="#466478")
    bars = ax.barh(range(15), top["点赞数"], height=.56, color=["#cb612c"]*3+["#187779"]*12)
    labels = [f"{i:02d}   {fill(t, 24)}" for i, t in zip(top["排名"], top["标题"])]
    ax.set_yticks(range(15), labels, fontsize=10.5)
    ax.set_ylim(14.5, -.5)
    ax.set_xlim(0, top["点赞数"].max()*1.55)
    ax.bar_label(bars, labels=[f"{v:,}   {a}" for v,a in zip(top["点赞数"],top["作者"])], padding=6, fontsize=10)
    ax.grid(axis="x", color="#e0e9eb")
    ax.set_axisbelow(True)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=8)
    ax.set_xlabel("点赞数（次）", labelpad=8)
    fig.savefig("top15.png", dpi=160, bbox_inches="tight", pad_inches=.35)
    plt.show()
    plt.close(fig)

if __name__ == "__main__":
    df = asyncio.run(collect())
    top = ranking(df)
    plot_top(top, len(df))
