#!/usr/bin/env python3
"""豆瓣双层采样（书籍解释视频链路第 3 步）。

宏观层: 长评 20 + 短评 100（评分/情绪分布）；精读层: 10 位不同读者
(4 长 6 短，含低分/反对读法优先标记)，同一人只算一人。
不绕过登录；403/登录墙时报实数与缺口并退出，不编造。

用法: python3 douban_sample.py <subject_id> --out 03-读者样本-raw/
输出: raw HTML、reviews.json、comments.json、summary.md（覆盖与分布）
依赖: requests + beautifulsoup4（缺失时提示安装，不自动装）。
"""
import argparse, json, re, sys, time
from collections import Counter
from pathlib import Path

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    sys.exit("缺依赖: pip install requests beautifulsoup4")

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}


def fetch(url, out, name, session):
    r = session.get(url, headers=UA, timeout=20)
    (out / name).write_text(r.text, encoding="utf-8", errors="ignore")
    if r.status_code != 200 or "登录" in r.text[:2000] and "reviews" not in r.text:
        print(f"WARN {url} status={r.status_code}，可能登录墙/受限，记录缺口")
    time.sleep(1.5)
    return r


def parse_reviews(html):
    soup, items = BeautifulSoup(html, "html.parser"), []
    for el in soup.select(".review-item, .main.review-item"):
        a = el.select_one("h2 a, .title a")
        user = el.select_one(".name, .author a")
        star = el.select_one("[class*=rating]")
        useful = el.select_one(".useful-count, [id^=r-useful_count]")
        items.append({
            "title": a.get_text(strip=True) if a else "",
            "url": a.get("href", "") if a else "",
            "author": user.get_text(strip=True) if user else "",
            "stars": star.get("class", [""])[-1] if star else "",
            "useful": int(re.sub(r"\D", "", useful.get_text()) or 0) if useful else 0,
        })
    return items


def parse_comments(html):
    soup, items = BeautifulSoup(html, "html.parser"), []
    for el in soup.select(".comment-item, li.comment-item"):
        user = el.select_one(".comment-info a")
        star = el.select_one(".comment-info [class*=rating]")
        text = el.select_one(".short, .comment-content")
        vote = el.select_one(".vote-count")
        items.append({
            "author": user.get_text(strip=True) if user else "",
            "stars": star.get("class", [""])[-1] if star else "",
            "text": text.get_text(strip=True) if text else "",
            "useful": int(re.sub(r"\D", "", vote.get_text()) or 0) if vote else 0,
        })
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("subject_id")
    ap.add_argument("--out", default="03-读者样本-raw")
    ap.add_argument("--long", type=int, default=20)
    ap.add_argument("--short", type=int, default=100)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    base = f"https://book.douban.com/subject/{a.subject_id}"
    reviews, comments = [], []
    page = 0
    while len(reviews) < a.long and page < 4:
        r = fetch(f"{base}/reviews?sort=score&start={page*20}", out, f"reviews-{page}.html", s)
        got = parse_reviews(r.text)
        if not got: break
        reviews += got; page += 1
    reviews = sorted(reviews, key=lambda x: -x["useful"])[:a.long]
    page = 0
    while len(comments) < a.short and page < 6:
        r = fetch(f"{base}/comments?sort=new_score&start={page*20}", out, f"comments-{page}.html", s)
        got = parse_comments(r.text)
        if not got: break
        comments += got; page += 1
    comments = comments[:a.short]
    (out / "reviews.json").write_text(json.dumps(reviews, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "comments.json").write_text(json.dumps(comments, ensure_ascii=False, indent=1), encoding="utf-8")
    # 精读层: 4 长 + 6 短，去重作者，低星优先纳入
    seen, deep = set(), []
    for it in reviews:
        if it["author"] not in seen and len(deep) < 4:
            deep.append({"kind": "长评", **it}); seen.add(it["author"])
    low = [c for c in comments if "1" in c["stars"] or "2" in c["stars"]]
    for it in low + comments:
        if it["author"] not in seen and len(deep) < 10:
            deep.append({"kind": "短评", **it}); seen.add(it["author"])
    dist = Counter(c["stars"] for c in comments)
    summary = [
        "# 读者样本（脚本生成，需人工编码论点/情绪）", "",
        f"- 覆盖: 长评 {len(reviews)}/{a.long}，短评 {len(comments)}/{a.short}（受限时以实数为准，不外推）",
        f"- 短评星级分布: {dict(dist)}",
        f"- 精读层 {len(deep)} 人（4 长 6 短目标，低分优先）:", "",
    ] + [f"  - [{d['kind']}] {d['author']} {d['stars']} {d.get('title') or d.get('text','')[:40]}" for d in deep]
    (out / "summary.md").write_text("\n".join(summary), encoding="utf-8")
    print("\n".join(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
