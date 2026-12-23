# -*- coding: utf-8 -*-
"""月衡：输入一个月的账单和这个月的生活费，算出今天还能花多少。

用法：
    python 月衡.py
    python 月衡.py 我的账单.csv 1200
"""

import calendar
import csv
import os
import sys
from math import floor

# 关键词 -> 类目，从上往下匹配，命中就停
RULES = [
    ("吃饭", ["食堂", "早餐", "午餐", "晚餐", "餐厅"]),
    ("外卖零食", ["奶茶", "咖啡", "外卖", "烧烤", "火锅", "聚餐", "零食"]),
    ("日用", ["超市", "洗衣液", "洗发水", "纸巾", "牙膏", "理发"]),
    ("学习", ["教材", "书", "打印", "文具", "笔记本"]),
    ("通讯", ["话费", "流量", "宽带"]),
    ("交通", ["地铁", "公交", "单车", "火车票"]),
    ("衣物", ["卫衣", "外套", "鞋", "衣服", "裤子"]),
]


def read_bill(path):
    """读支付宝导出的 CSV，只留真正的消费。返回 (消费列表, 剔掉的条数)。"""
    with open(path, encoding="utf-8-sig") as f:
        lines = f.read().splitlines()

    # 导出文件前面通常有几行说明，找到真正的表头
    start = 0
    for i, line in enumerate(lines):
        if "交易时间" in line and "金额" in line:
            start = i
            break

    bills, skipped = [], 0
    for row in csv.DictReader(lines[start:]):
        if "退款" in row["交易状态"] or "关闭" in row["交易状态"]:
            skipped += 1        # 退款 / 交易关闭，钱没花出去
            continue
        if row["收/支"] != "支出":
            skipped += 1        # 只算支出
            continue
        if row["交易分类"] in ("转账", "红包", "投资理财"):
            skipped += 1        # 左右口袋互转，不算消费
            continue
        bills.append({
            "日期": row["交易时间"][:10],
            "天": int(row["交易时间"][8:10]),
            "金额": float(row["金额"]),
            "说明": row["商品说明"],
        })
    return bills, skipped


def classify(text):
    """按关键词把一笔消费归到一个类目。"""
    for name, words in RULES:
        for word in words:
            if word in text:
                return name
    return "其他"


def main(path, budget):
    bills, skipped = read_bill(path)
    if not bills:
        print("这个月没有有效消费记录，检查一下账单文件。")
        return

    month = bills[0]["日期"][:7]
    year, mon = int(month[:4]), int(month[5:7])
    days = calendar.monthrange(year, mon)[1]   # 这个月有多少天
    last_day = max(b["天"] for b in bills)     # 账单记到第几天

    spent = sum(b["金额"] for b in bills)
    left = budget - spent
    left_days = days - last_day

    # 今天能花：剩余 ÷ 剩余天数，向下取整（宁可少说）
    allowance = floor(left / left_days) if left_days > 0 else left

    # 预计见底：剩余按本月日均还能撑几天
    avg = spent / last_day
    depletion = last_day + left / avg if avg > 0 else float(days)
    depletion = min(depletion, float(days))

    # 按类目汇总
    by_cat = {}
    for b in bills:
        c = classify(b["说明"])
        by_cat[c] = by_cat.get(c, 0) + b["金额"]

    print("=" * 46)
    print("月衡 · %s" % month)
    print("=" * 46)
    print("账单 %d 条，剔掉 %d 条（退款 / 转账），有效消费 %d 笔，共 %.2f 元（生活费 %.0f 元）"
          % (len(bills) + skipped, skipped, len(bills), spent, budget))
    print()
    print("  今天能花    %d 元" % allowance)
    print("  剩余        %.2f 元，还剩 %d 天" % (left, left_days))
    if depletion >= days:
        print("  预计见底    能撑到月底")
    else:
        print("  预计见底    第 %.0f 天（比月底早 %.0f 天）" % (depletion, days - depletion))
    print()
    print("  钱漏在哪：")
    for name, amount in sorted(by_cat.items(), key=lambda x: -x[1]):
        print("    %-6s %8.2f 元  %4.1f%%" % (name, amount, amount / spent * 100))


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "账单示例.csv")
    budget = float(sys.argv[2]) if len(sys.argv) > 2 else 1200
    main(path, budget)
