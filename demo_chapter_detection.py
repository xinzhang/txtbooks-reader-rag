#!/usr/bin/env python3
"""Demo script to show chapter detection feature working."""

from pathlib import Path
import tempfile
import shutil

# Create demo files
demo_dir = Path("demo_books")
demo_dir.mkdir(exist_ok=True)

# File 1: With chapter count
file1 = demo_dir / "龍寵.txt"
file1.write_text("""小說：龍寵
作者：示例作者

章節數：120

第一章 奇遇
這是一個關於龍的故事...

第二章 成長
主角開始了他的旅程...
""", encoding="utf-8")

# File 2: With different format
file2 = demo_dir / "仙侠.txt"
file2.write_text("""仙侠小说

简介：这是一个修仙世界

章节数：350

第一卷 入门
第一章 测试天赋
""", encoding="utf-8")

# File 3: Without chapter count
file3 = demo_dir / "无章节.txt"
file3.write_text("""一本普通的小说

没有章节信息。

第一章 开始
""", encoding="utf-8")

print(f"Created demo files in {demo_dir}/:")
for f in demo_dir.glob("*.txt"):
    print(f"  - {f.name}")

print("\n" + "="*60)
print("To test chapter detection:")
print("="*60)
print(f"1. Run the application: python main.py")
print(f"2. Click '📁 Import' button")
print(f"3. Select the folder: {demo_dir.absolute()}")
print(f"\nExpected results:")
print(f"  - 龍寵.txt → should show as '龍寶 (120)'")
print(f"  - 仙侠.txt → should show as '仙侠 (350)'")
print(f"  - 无章节.txt → should show as '无章节' (no number)")
print("\nThe chapter count will appear in parentheses next to the book title!")
