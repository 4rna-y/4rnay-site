"""経歴サイトのページを書き出す。デザインは Figma の MyPage をもとにしている。

使い方: リポジトリの直下で python3 -I tools/build.py .

内容(名前、制作物、経歴)はこのファイルの定数にある。見た目は style.css、動きは site.js にある。
書き出すもの: index.html、works/<制作物>.html
"""
import html
import os
import re
import sys

OUT = sys.argv[1]

NAME = "Kyota Ikuyama"
GITHUB = "https://github.com/4rna-y"

# (slug, 名前, 絵文字, 説明, リポジトリ)
# 紹介動画は videos/<slug>.mp4、その最初の画面は posters/<slug>.jpg に置く
WORKS = [
    ("gasho", "Gasho", "🙏", "複数のマシンの Claude Code を、1 画面で動かす",
     "https://github.com/4rtofl/Gasho"),
    ("bobert", "Bobert", "🤖", "使った人が自分の API キーで払う、Discord の AI Bot",
     "https://github.com/4rtofl/Bobert"),
    ("dopagakix", "Dopagakix", "🎥", "AI の作業結果を、ショート動画にまとめる",
     "https://github.com/4rtofl/Dopagakix"),
    ("awakeverify", "AwakeVerify", "👀", "動画教材を見ている人の眠気を推定して、動画を止める",
     "https://github.com/4rna-y/AwakeVerify"),
]

# 制作物のページに載せる詳しい説明。slug ごとに、概要(段落のリスト)、主な機能、使った技術
DETAILS = {
    "gasho": (
        ["Mac や Ubuntu Server で動く Claude Code のセッションを、ブラウザーの 1 画面から起動し、指示を送り、見守るためのダッシュボード。スマホからも使える。公式アプリからも同じセッションを操作できる。"],
        ["マシンとフォルダーを選んでセッションを起動し、指示、停止、権限の確認、モデルの切り替えができる",
         "セッションを worktree ごとに並べ、確認待ちやオフラインがひと目でわかる",
         "ブランチグラフ、フォルダーのファイル、GitHub の Issue と Pull request を、セッションの横に開ける",
         "応答の完了や確認待ちを、iPhone のホーム画面に追加した Gasho に通知する",
         "プラグインで画面と機能を追加できる"],
        ["TypeScript", "React", "Vite", "Tailwind CSS", "Node.js", "Rust", "Playwright"],
    ),
    "bobert": (
        ["Discord 上で AI と会話できる Bot。メンションや返信で話しかけると、AI が答える。",
         "AI の呼び出しはすべて自作の中継 sigw を通り、費用は返答を頼んだ人が払う。Cloudflare Workers の上で動く。"],
        ["メンションや返信に、返信でつながった会話全体をもとに答える",
         "音声メッセージを文字に起こして答える",
         "/knowledge で指定したチャンネルに送られたファイル(PowerPoint など)を文字にして保存し、必要なときに読んで答えに使う",
         "チャンネルの過去の発言を取り込み、検索して答えに使う",
         "/agent で自分専用のチャンネルを作り、そこから Claude Managed Agents のエージェントに作業を頼める",
         "会話を要約した縦型の動画を、Dopagakix で作る"],
        ["TypeScript", "Cloudflare Workers", "Durable Objects", "D1", "Queues", "Vectorize",
         "Workers AI", "R2", "Containers", "Claude Managed Agents", "OpenRouter"],
    ),
    "dopagakix": (
        ["Claude Code が自分の作業を、頼んだ人に縦型の動画(1080 × 1920)で報告するためのスキルと CLI。",
         "頼んだ人がスマホで、作業は終わったのか、何をしてどう確かめたのか、自分が判断すべきことは何かを、短い時間でつかめるようにする。"],
        ["「動画で報告して」と頼むと、Claude Code が台本を書き、動画にして渡す",
         "画面に出す変更ファイルの数、変更行数、作業時間は、セッションのログから機械的に集める",
         "台本の形式、口調、長さ、数値との食い違いを確かめる",
         "VOICEVOX の読み上げと字幕をつける",
         "Discord の会話を要約した動画も作れる。台本は Bobert の AI が書く"],
        ["TypeScript", "Python", "Node.js", "Claude Code", "Chromium", "ffmpeg", "VOICEVOX"],
    ),
    "awakeverify": (
        ["Web カメラの映像から受講者の眠気を推定し、動画教材を流しているだけの「実質的な未受講」を防ぐシステム。",
         "眠気を検知すると動画を自動で止める。眠気のスコアと停止の履歴は、管理者のダッシュボードで確かめられる。"],
        ["顔のランドマークを推定し、人ごとのキャリブレーションをしたうえで、PERCLOS をもとに眠気をスコアにする",
         "眠気が危険な水準になると動画を止め、正常に戻るまで再開させない",
         "解析の結果を SignalR で受講者のブラウザーにリアルタイムで知らせる",
         "眠気のスコアと、停止・再開・完了の記録をダッシュボードで見られる",
         "受講セッションごとのフレームの順序を Service Bus のセッションで保ったまま、Worker の数を増やせる"],
        ["TypeScript", "Next.js", "React", "C#", "ASP.NET Core", "Python", "MediaPipe", "OpenCV",
         "PostgreSQL", "Redis", "Azure"],
    ),
}

# アーキテクチャ図。幅 480 の座標で、部品の箱と矢印の位置を手で決めている。
# 箱: ("box", x, y, 幅, 高さ, 名前, 補足, 種類)。種類 "own" は自作の部品(制作物の色で塗る)、"ext" はそれ以外
# 囲み: ("group", x, y, 幅, 高さ, 名前)
# 線: ("line", [(x, y), ...], 矢印)。矢印は "end"(終わりだけ)、"both"(両端)、""(なし)
# 文字: ("text", x, y, 文字, 寄せ)。寄せは "start"、"middle"、"end"
ARCH = {
    "gasho": (400, [
        ("box", 20, 0, 200, 64, "画面(gasho-web)", "ブラウザー・スマホ", "own"),
        ("box", 280, 6, 180, 52, "GitHub の API", "", "ext"),
        ("box", 60, 112, 360, 64, "Gasho サーバー(gasho-hub)", "Node.js・SQLite", "own"),
        ("box", 0, 236, 230, 64, "gasho-daemon", "working server(Ubuntu)", "own"),
        ("box", 250, 236, 230, 64, "gasho-daemon", "working server(Mac)", "own"),
        ("box", 0, 336, 230, 64, "Claude Code・git", "セッションの端末(Rust)", "ext"),
        ("box", 250, 336, 230, 64, "Claude Code・git", "セッションの端末(Rust)", "ext"),
        ("line", [(120, 64), (120, 112)], "both"),
        ("text", 128, 93, "HTTP・WebSocket", "start"),
        ("line", [(370, 112), (370, 58)], "end"),
        ("text", 378, 90, "情報の取得", "start"),
        ("line", [(115, 176), (115, 236)], "both"),
        ("text", 123, 211, "WebSocket", "start"),
        ("line", [(365, 176), (365, 236)], "both"),
        ("text", 373, 211, "WebSocket", "start"),
        ("line", [(115, 300), (115, 336)], "end"),
        ("line", [(365, 300), (365, 336)], "end"),
    ]),
    "bobert": (672, [
        ("box", 140, 6, 200, 52, "Discord", "", "ext"),
        ("box", 0, 112, 220, 64, "Gateway の常時接続", "Durable Object", "own"),
        ("box", 240, 112, 200, 64, "コマンド・メニュー", "Interactions(HTTP)", "own"),
        ("box", 0, 236, 440, 64, "Queues と Worker", "応答用(返答を作って投稿)と保存用(発言の取り込み)", "own"),
        ("box", 0, 360, 170, 64, "D1・Vectorize・R2", "設定・発言・ファイル", "ext"),
        ("box", 185, 360, 140, 64, "Workers AI", "埋め込み・文字起こし", "ext"),
        ("box", 340, 360, 140, 64, "Containers", "PowerPoint を PDF に", "ext"),
        ("box", 0, 484, 230, 64, "sigw", "AI の呼び出しの中継と精算", "own"),
        ("box", 250, 484, 230, 64, "エージェント・動画の作成", "Durable Object", "own"),
        ("box", 0, 608, 230, 64, "AI のプロバイダ", "Anthropic・OpenRouter・TypeSafe", "ext"),
        ("box", 250, 608, 230, 64, "Claude Managed Agents", "サンドボックスで Dopagakix", "ext"),
        ("line", [(180, 58), (180, 112)], "both"),
        ("text", 172, 90, "WebSocket", "end"),
        ("line", [(300, 58), (300, 112)], "end"),
        ("text", 308, 90, "HTTP", "start"),
        ("line", [(110, 176), (110, 236)], "end"),
        ("line", [(340, 176), (340, 236)], "end"),
        ("text", 118, 211, "仕事を入れる", "start"),
        ("line", [(440, 268), (466, 268), (466, 32), (340, 32)], "end"),
        ("text", 352, 24, "返答の投稿", "start"),
        ("line", [(85, 300), (85, 360)], "end"),
        ("line", [(255, 300), (255, 360)], "end"),
        ("line", [(410, 300), (410, 360)], "end"),
        ("line", [(177.5, 300), (177.5, 484)], "end"),
        ("line", [(332.5, 300), (332.5, 484)], "end"),
        ("line", [(250, 516), (230, 516)], "end"),
        ("line", [(115, 548), (115, 608)], "end"),
        ("line", [(200, 548), (200, 580), (300, 580), (300, 608)], "end"),
    ]),
    "dopagakix": (436, [
        ("box", 0, 0, 200, 64, "指示した人", "スマホで見る", "ext"),
        ("box", 260, 0, 220, 64, "Claude Code", "video-report スキル", "own"),
        ("group", 0, 112, 480, 108, "dopagakix(CLI)"),
        ("box", 16, 148, 136, 56, "prepare", "ログから数値を集計", "own"),
        ("box", 172, 148, 136, 56, "check", "台本を確かめる", "own"),
        ("box", 328, 148, 136, 56, "render", "動画にする", "own"),
        ("box", 0, 276, 148, 52, "VOICEVOX", "", "ext"),
        ("box", 166, 276, 148, 52, "Chromium", "", "ext"),
        ("box", 332, 276, 148, 52, "ffmpeg", "", "ext"),
        ("box", 0, 384, 200, 52, "縦型の動画(mp4)", "", "own"),
        ("line", [(200, 32), (260, 32)], "end"),
        ("text", 230, 24, "依頼", "middle"),
        ("line", [(370, 64), (370, 112)], "end"),
        ("text", 362, 93, "台本を書く", "end"),
        ("line", [(152, 176), (172, 176)], "end"),
        ("line", [(308, 176), (328, 176)], "end"),
        ("line", [(406, 204), (406, 248)], ""),
        ("line", [(74, 248), (406, 248)], ""),
        ("line", [(74, 248), (74, 276)], "end"),
        ("line", [(240, 248), (240, 276)], "end"),
        ("line", [(406, 248), (406, 276)], "end"),
        ("text", 74, 240, "読み上げ", "middle"),
        ("text", 240, 240, "1 コマずつ撮影", "middle"),
        ("line", [(406, 328), (406, 410), (200, 410)], "end"),
        ("text", 214, 402, "指示した人に渡す", "start"),
    ]),
    "awakeverify": (424, [
        ("box", 0, 0, 220, 64, "受講者のブラウザー", "Next.js", "own"),
        ("box", 260, 0, 220, 64, "管理者のダッシュボード", "Next.js", "own"),
        ("box", 0, 124, 300, 64, "Backend", "ASP.NET Core・SignalR", "own"),
        ("box", 340, 124, 140, 64, "PostgreSQL", "記録", "ext"),
        ("box", 0, 248, 140, 52, "Blob Storage", "", "ext"),
        ("box", 160, 248, 140, 52, "Service Bus", "", "ext"),
        ("box", 100, 360, 240, 64, "Worker", "Python・MediaPipe", "own"),
        ("box", 360, 360, 120, 64, "Redis", "PERCLOS", "ext"),
        ("line", [(110, 64), (110, 124)], "both"),
        ("text", 118, 99, "映像・SignalR", "start"),
        ("line", [(280, 64), (280, 124)], "both"),
        ("line", [(300, 148), (340, 148)], "end"),
        ("line", [(70, 188), (70, 248)], "end"),
        ("text", 78, 222, "フレーム", "start"),
        ("line", [(230, 188), (230, 248)], "end"),
        ("line", [(230, 300), (230, 360)], "end"),
        ("line", [(70, 300), (70, 392), (100, 392)], "end"),
        ("line", [(340, 392), (360, 392)], "end"),
        ("line", [(320, 360), (320, 172), (300, 172)], "end"),
        ("text", 328, 290, "解析の結果", "start"),
    ]),
}

# アーキテクチャ図のあとに足す節。slug ごとに、(見出し, 前の段落, 箇条書き, 後の段落) のリスト
EXTRA = {
    "bobert": [(
        "sigw(AI の呼び出しの中継)",
        ["sigw は Org の 3 人で LLM のクレジットを分け合うために作ったゲートウェイで、Bobert と同じく Cloudflare Workers の上で動く。"],
        ["メンバーの誰かが OpenAI・Anthropic・xAI・OpenRouter・TypeSafe の API キーを登録すると、ほかのメンバーも sigw を通してそのキーを使える",
         "各プロバイダの API をそのまま中継するので、SDK もプロバイダ固有の機能も使える",
         "呼び出しごとに、誰が、何の目的で、誰のキーを使ったかを記録する。Managed Agents のセッションの料金も記録する",
         "毎月 1 日に、前の月に使った額を、使った人とキーの持ち主の組ごとに合計して円に直し、自作の台帳(Daichoo)に書き込む"],
        ["Bobert は Service Binding で sigw を呼び、返答を頼んだ人の Discord の ID を一緒に渡す。そのため、Bobert で使った分の費用は頼んだ人が払う。"],
    )],
}

# (アイコン, 役割, 始まり, 終わり, 所属, 所属の言語)
# 終わりが None なら期間を出さず、"" なら続いている("2026 09 -")
CAREER = [
    ("university", "University", "2024-04", None,
     "International Professional University of Technology in Tokyo", "en"),
    ("briefcase", "Internship", "2025-10", "2026-01", "株式会社ベースメントファクトリープロダクション", None),
    ("briefcase", "Internship", "2026-08", "2026-09", "丸紅株式会社 バリュークリエイションオフィス", None),
    ("briefcase", "Freelancer", "2026-09", "", "Digital Experts株式会社", None),
    ("briefcase", "Internship", "2026-10", "2026-11", "株式会社ベースメントファクトリープロダクション", None),
]

e = html.escape

# 途中で改行させない語
NO_BREAK = ["Claude Code", "AI Bot", "1080 × 1920", "Service Bus"]
# 英字や数字と、そのあとに続く和文(助詞など)のあいだの空白
LATIN_THEN_JAPANESE = re.compile(r"(?<=[A-Za-z0-9]) (?=[぀-ヿ㐀-鿿])")


def ja(text):
    for words in NO_BREAK:
        text = text.replace(words, words.replace(" ", " "))
    # 「1 画面」「AI の」のように、和文が行頭に来て前の語と離れないようにする
    text = LATIN_THEN_JAPANESE.sub(" ", text)
    # 狭い画面では、長い会社名を「株式会社」のあとで改行できるようにする。
    # <wbr> は nowrap でも改行されてしまうので、幅のない空白(U+200B)を使う
    return e(re.sub(r"株式会社(?=\S)", "株式会社​", text))


def ym(value):
    return value.replace("-", " ")


def when_html(start, end):
    text = f'<time datetime="{start}">{ym(start)}</time>'
    if end is None:
        return text
    if end == "":
        return text + " -"
    return text + f' - <time datetime="{end}">{ym(end)}</time>'


def icon(prefix, name, size, cls="icon"):
    return f'<img class="{cls}" src="{prefix}assets/icons/{name}.svg" width="{size}" height="{size}" alt="">'


def github_icon(prefix):
    return f'<span class="gh"><img class="icon" src="{prefix}assets/icons/github.svg" width="29" height="32" alt=""></span>'


def head(title, prefix):
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{e(title)}</title>
<script>
  // 保存した設定があればそれを、なければ OS の設定を使う
  (function () {{
    var saved = null;
    try {{ saved = localStorage.getItem("theme"); }} catch (e) {{}}
    var dark = saved ? saved === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    document.documentElement.dataset.theme = dark ? "dark" : "light";
  }})();
</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400&amp;family=Noto+Sans+JP:wght@400&amp;display=swap">
<link rel="stylesheet" href="{prefix}style.css">
</head>
<body>
<div class="topbar">
  <button class="theme" type="button" aria-pressed="false" aria-label="ダークモード" title="ダークモード">
    {icon(prefix, "moon", 48, "icon to-dark")}
    {icon(prefix, "sun", 48, "icon to-light")}
  </button>
</div>
"""


def foot(prefix):
    return f"""<script src="{prefix}site.js"></script>
</body>
</html>
"""


def index_page():
    cards = "".join(f"""
      <li><a class="card tint-{slug}" href="works/{slug}.html">
        <span class="thumb"><span class="emoji" aria-hidden="true">{emoji}</span></span>
        <span class="label"><span>{e(name)}</span>{icon("", "chevron-right", 24)}</span>
      </a></li>""" for slug, name, emoji, _desc, _repo in WORKS)
    career = "".join(f"""
      <li>
        <div class="rail"><span class="badge">{icon("", kind, 48)}</span></div>
        <div class="what">
          <p class="role"><span class="title">{e(role)}</span> <span class="date">{when_html(start, end)}</span></p>
          <p class="org"{f' lang="{lang}"' if lang else ""}>{ja(org)}</p>
        </div>
      </li>""" for kind, role, start, end, org, lang in CAREER)
    return head(NAME, "") + f"""<main>
  <header class="profile">
    <div class="avatar"><img src="assets/avatar.jpg" width="120" height="120" alt=""></div>
    <div class="who">
      <h1>{e(NAME)}</h1>
      <button class="more" type="button" aria-expanded="false" aria-controls="links" aria-label="リンクを表示">{icon("", "chevron-right", 24)}</button>
      <ul class="links" id="links" hidden>
        <li><a href="{GITHUB}" aria-label="GitHub" title="GitHub">{github_icon("")}</a></li>
      </ul>
    </div>
  </header>
  <section class="projects" aria-labelledby="projects">
    <h2 id="projects">Projects.</h2>
    <ul class="cards">{cards}
    </ul>
  </section>
  <section class="career-section" aria-labelledby="career">
    <h2 id="career">Career.</h2>
    <ol class="career">{career}
    </ol>
    <div class="continues" aria-hidden="true"><span></span><span></span><span></span></div>
  </section>
</main>
""" + foot("")


def arch_svg(slug, name):
    height, parts = ARCH[slug]
    marker = f"arrow-{slug}"
    out = []
    for p in parts:
        if p[0] == "box":
            _, x, y, w, h, label, sub, kind = p
            out.append(f'<rect class="{kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="12"/>')
            cx = x + w / 2
            if sub:
                out.append(f'<text class="n {kind}" x="{cx}" y="{y + h / 2 - 3}" text-anchor="middle">{e(label)}</text>')
                out.append(f'<text class="s {kind}" x="{cx}" y="{y + h / 2 + 17}" text-anchor="middle">{e(sub)}</text>')
            else:
                out.append(f'<text class="n {kind}" x="{cx}" y="{y + h / 2 + 6}" text-anchor="middle">{e(label)}</text>')
        elif p[0] == "group":
            _, x, y, w, h, label = p
            out.append(f'<rect class="group" x="{x}" y="{y}" width="{w}" height="{h}" rx="16"/>')
            out.append(f'<text class="s" x="{x + 16}" y="{y + 24}">{e(label)}</text>')
        elif p[0] == "line":
            _, points, arrow = p
            pts = " ".join(f"{x},{y}" for x, y in points)
            ends = ""
            if arrow in ("end", "both"):
                ends += f' marker-end="url(#{marker})"'
            if arrow == "both":
                ends += f' marker-start="url(#{marker})"'
            out.append(f'<polyline class="wire" points="{pts}"{ends}/>')
        elif p[0] == "text":
            _, x, y, text, anchor = p
            out.append(f'<text class="s" x="{x}" y="{y}" text-anchor="{anchor}">{e(text)}</text>')
    body = "\n        ".join(out)
    return f"""<svg class="arch" viewBox="-2 -2 484 {height + 4}" role="img" aria-labelledby="{marker}-title">
        <title id="{marker}-title">{e(name)} のアーキテクチャ図</title>
        <defs><marker id="{marker}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path class="head" d="M0,1 L9,5 L0,9 z"/></marker></defs>
        {body}
      </svg>"""


def extra_html(slug):
    out = ""
    for heading, before, items, after in EXTRA.get(slug, []):
        out += f"\n      <h2>{ja(heading)}</h2>"
        out += "".join(f"\n      <p>{ja(p)}</p>" for p in before)
        if items:
            lis = "".join(f"\n        <li>{ja(i)}</li>" for i in items)
            out += f'\n      <ul class="features">{lis}\n      </ul>'
        out += "".join(f"\n      <p>{ja(p)}</p>" for p in after)
    return out


def details_html(slug, name):
    overview, features, tech = DETAILS[slug]
    paras = "".join(f"\n      <p>{ja(p)}</p>" for p in overview)
    items = "".join(f"\n        <li>{ja(f)}</li>" for f in features)
    tags = "".join(f"\n        <li>{e(t)}</li>" for t in tech)
    return f"""
    <div class="details">
      <h2>概要</h2>{paras}
      <h2>主な機能</h2>
      <ul class="features">{items}
      </ul>
      <h2>アーキテクチャ</h2>
      {arch_svg(slug, name)}{extra_html(slug)}
      <h2>使った技術</h2>
      <ul class="tech">{tags}
      </ul>
    </div>"""


def work_page(slug, name, desc, repo):
    prefix = "../"
    return head(f"{name} — {NAME}", prefix) + f"""<main>
  <a class="back" href="../index.html#projects">{icon(prefix, "chevron-right", 24)}<span>Projects.</span></a>
  <article class="work tint-{slug}">
    <div class="player">
      <video src="../videos/{slug}.mp4" poster="../posters/{slug}.jpg" controls muted loop playsinline preload="metadata" aria-label="{e(name)} の紹介動画"></video>
    </div>
    <div class="info">
      <h1>{e(name)}</h1>
      <p class="desc">{ja(desc)}</p>
      <a class="repo" href="{repo}" aria-label="{e(name)} の GitHub" title="GitHub">{github_icon(prefix)}</a>
    </div>{details_html(slug, name)}
  </article>
</main>
""" + foot(prefix)


def write(rel, text):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("wrote", rel, len(text.encode("utf-8")), "bytes")


write("index.html", index_page())
for slug, name, _emoji, desc, repo in WORKS:
    write(f"works/{slug}.html", work_page(slug, name, desc, repo))
