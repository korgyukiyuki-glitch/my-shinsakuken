#!/usr/bin/env python3
"""Readability gate for guide pages (docs/*/guide/*/index.html).

Teacher's 5 rules (2026-12-01, repeated many times):
  1. 行間を開ける      .article p の line-height >= 2.1 / margin-bottom >= 22px
  2. 題名を読みやすく   h1 は本題<span class="h1-sub">副題</span>、本題は20字以内、h2 は24字以内
  3. 改行する          本文の段落は2文まで、箇条の1項目も2文ごとに <br>
  4. 画像を使う        本文の各 h2 の章に、図か画面（img / .cards / .flow-steps / .sheet / table）を1つ以上
  5. 文字だけにしない   本文 1,200字ごとに図か画面が1つ以上

Usage: python3 tools/guide_check.py <file> [...]   (no args = all guide pages)
Exit 1 when any page fails.
"""
import re, sys, glob, os

EXEMPT_H2 = ('faq', 'sources-title', 'app', 'related')
VISUAL = re.compile(r'<img\b|class="cards|class="flow-steps|class="sheet|<table\b|class="app-shots|class="shot-one|<svg\b')

def sentences(inner):
    out, buf, depth, elem, i = [], '', 0, 0, 0
    while i < len(inner):
        c = inner[i]
        if c == '<':
            j = inner.index('>', i); tag = inner[i:j+1]
            if re.match(r'<(a|strong|span|em|code|time|b)\b', tag): elem += 1
            elif re.match(r'</(a|strong|span|em|code|time|b)>', tag): elem -= 1
            buf += tag; i = j + 1; continue
        buf += c
        if c in '「（': depth += 1
        elif c in '」）': depth = max(0, depth - 1)
        elif c == '。' and depth == 0 and elem == 0:
            out.append(buf); buf = ''
        i += 1
    if re.sub(r'<[^>]+>|\s', '', buf): out.append(buf)
    return out

def text(t): return re.sub(r'\s+', '', re.sub(r'<[^>]+>', '', t))

def check(path):
    s = open(path, encoding='utf-8').read()
    errs = []
    # 1. line spacing
    m = re.search(r'\.article p\s*\{[^}]*line-height:\s*([\d.]+)', s)
    lh = max([float(x) for x in re.findall(r'\.article p\s*\{[^}]*line-height:\s*([\d.]+)', s)] or [0])
    if lh < 2.1: errs.append(f'行間: .article p の line-height が {lh}（2.1 以上にする）')
    mb = max([int(x) for x in re.findall(r'\.article p\s*\{[^}]*margin-bottom:\s*(\d+)px', s)] + [int(x) for x in re.findall(r'\.article p\s*\{[^}]*margin:\s*0 0 (\d+)px', s)] or [0])
    if mb < 22: errs.append(f'行間: 段落の間が {mb}px（22px 以上にする）')
    main = s[s.find('<main'):s.find('</main>')] if '<main' in s else s
    # 2. titles
    h1 = re.search(r'<h1>(.*?)</h1>', main, re.S)
    if not h1 or 'h1-sub' not in h1.group(1):
        errs.append('題名: h1 を 本題<span class="h1-sub">──副題</span> に分ける')
    else:
        head = text(h1.group(1).split('<span')[0])
        if len(head) > 20: errs.append(f'題名: h1 の本題が {len(head)}字（20字以内）「{head}」')
    for h2 in re.findall(r'<h2[^>]*>(.*?)</h2>', main, re.S):
        t = text(h2)
        if len(t) > 24: errs.append(f'題名: h2 が {len(t)}字（24字以内）「{t}」')
    # 3. line breaks
    for attrs, inner in re.findall(r'<p((?:\s[^>]*)?)>(.*?)</p>', main, re.S):
        if 'class=' in attrs: continue
        n = len(sentences(inner))
        if n > 2: errs.append(f'改行: {n}文の段落「{text(inner)[:30]}…」')
    for inner in re.findall(r'<li(?:\s[^>]*)?>(.*?)</li>', main, re.S):
        if '<ul' in inner or '<ol' in inner: continue
        for part in re.split(r'<br\s*/?>', inner):
            if len(sentences(part)) > 2: errs.append(f'改行: 箇条の中に3文以上「{text(part)[:30]}…」')
    # 4. every body h2 section has a visual
    parts = re.split(r'(<h2\b[^>]*>)', main)
    for k in range(1, len(parts), 2):
        idm = re.search(r'id="([^"]+)"', parts[k]); hid = idm.group(1) if idm else ''
        if hid in EXEMPT_H2: continue
        body = parts[k+1]
        title = text(body.split('</h2>')[0])
        if not VISUAL.search(body): errs.append(f'画像: 章「{title}」に図も画面も無い')
    # 5. not text-only overall
    body_chars = sum(len(text(p)) for p in re.findall(r'<p(?:\s[^>]*)?>(.*?)</p>', main, re.S))
    visuals = len(VISUAL.findall(main)) - main.count('class="app-box')
    need = body_chars // 1200 + 1
    if visuals < need: errs.append(f'文字だけ: 本文 {body_chars}字に図・画面が {visuals}個（{need}個以上）')
    return errs

if __name__ == '__main__':
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    files = sys.argv[1:] or sorted(glob.glob(os.path.join(root, 'docs/*/guide/*/index.html')))
    bad = 0
    for f in files:
        e = check(f)
        rel = os.path.relpath(f, root)
        if e:
            bad += 1; print(f'✗ {rel}'); [print('   - ' + x) for x in e]
        else:
            print(f'✓ {rel}')
    print(f'\n{len(files) - bad}/{len(files)} pages pass')
    sys.exit(1 if bad else 0)
