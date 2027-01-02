"""20 款 LINE Flex 經文卡。build(編號, data, theme, now) 回傳該款卡片的 contents。

版面 08（水墨禪意）上方的「日期＋主題色塊」是每一款共用的樣式，只換配色（SEAL）。
"""

CARD_COUNT = 20


def build(number, data, theme, now):
    V, R, N = data["verse"], data["ref"], data["reflection"]
    TH, DATE = theme, now.strftime("%Y.%m.%d")

    def T(t, **k): return {"type": "text", "text": t, "wrap": True, **k}
    def B(c, layout="vertical", **k): return {"type": "box", "layout": layout, "contents": c or [{"type": "filler"}], **k}
    def SEP(c, **k): return {"type": "separator", "color": c, **k}
    def grad(a, b, ang="160deg"): return {"type": "linearGradient", "angle": ang, "startColor": a, "endColor": b}
    def chip(t, bg, fg, center=False):
        one = B([T(t, size="xs", weight="bold", color=fg, align="center")], flex=0, backgroundColor=bg, cornerRadius="20px",
                paddingTop="3px", paddingBottom="3px", paddingStart="12px", paddingEnd="12px")
        return B([{"type": "filler"}, one, {"type": "filler"}] if center else [one], "horizontal")
    def body(c, bg=None, grad_=None, pad="20px", spacing="md"):
        k = {"paddingAll": pad, "spacing": spacing}
        if bg: k["backgroundColor"] = bg
        if grad_: k["background"] = grad_
        return {"type": "bubble", "size": "mega", "body": B(c, **k)}
    def std(ink, accent, sub, align="start", line=None, head=None, verse_size="lg"):
        return [*(head or []),
                T(f"「{V}」", size=verse_size, weight="bold", color=ink, align=align, margin="lg"),
                T(R, size="sm", color=accent, align="end" if align == "start" else align),
                SEP(line or accent + "55", margin="lg"),
                T("今日領受", size="xs", weight="bold", color=accent, align=align),
                T(N, size="sm", color=sub, align=align)]
    def sun(size, color, **k): return B([], width=size, height=size, cornerRadius="100px", backgroundColor=color, **k)
    def centered(x): return B([{"type": "filler"}, x, {"type": "filler"}], "horizontal")

    C = []
    def card(name, b): C.append((name, b))

    card("晨光日出", body([centered(sun("56px", "#FFB347")), *std("#5A2E0E", "#B4550F", "#6B4527", "center")], grad_=grad("#FFD9A8", "#FFF8EC", "180deg")))
    card("黃昏暮色", body(std("#FFFFFF", "#FFD6A5", "#F6E8F0", head=[T(f"{TH} ・ {DATE}", size="xs", color="#FFD6A5")]), grad_=grad("#3D2C6B", "#B4536B")))
    card("深海寧靜", body(std("#FFFFFF", "#8FE3F0", "#CFE9F2", head=[T("～ 可安歇的水邊 ～", size="xs", color="#8FE3F0", align="center")]), grad_=grad("#06283D", "#1B7A9C", "180deg")))
    card("星空守望", body([T("✦　　　　　·　　　✧", size="sm", color="#FFE9A8"), T("　　　·　　✦　　　　　·", size="sm", color="#FFE9A8"), *std("#F5F7FF", "#FFE9A8", "#B9C2E0", "center")], grad_=grad("#0B0F2A", "#242B5C", "180deg")))
    card("森林步道", body([B([B([], width="6px", backgroundColor="#7FB069", cornerRadius="3px"), B(std("#F4F1DE", "#A7D38C", "#D5E2CF", head=[T(f"今日步道 ・ {TH}", size="xs", color="#A7D38C")]), spacing="md")], "horizontal", spacing="lg")], "#1F3D2B"))
    card("金色麥田", body(std("#4A3200", "#8C6200", "#5C4510", "center", head=[T("❖ ❖ ❖", size="sm", color="#8C6200", align="center")]), grad_=grad("#FFF3C4", "#F2C94C", "180deg")))
    card("櫻花春日", body(std("#6D2E46", "#C2557A", "#7A4B5C", "center", head=[T("✿　❀　✿", size="xl", color="#E58AAB", align="center")]), grad_=grad("#FFE3EC", "#FFF9FB", "180deg")))
    card("水墨禪意", body([B([T(f"每日靈修 ・ {DATE}", size="xs", color="#777777"), B([T(TH, size="sm", weight="bold", color="#FFFFFF", align="center")], flex=0, width="46px", backgroundColor="#B03A2E", cornerRadius="4px", paddingAll="6px")], "horizontal"), *std("#1A1A1A", "#555555", "#444444", line="#1A1A1A")], "#F5F3EE", pad="24px"))
    stripes = B([B([], flex=1, height="12px", backgroundColor=c) for c in ["#C0392B", "#E67E22", "#F1C40F", "#27AE60", "#2980B9", "#8E44AD"]], "horizontal", spacing="xs")
    card("彩窗之光", body([stripes, *std("#FFFFFF", "#F1C40F", "#D8D8E8", "center"), stripes], "#1C1B29"))
    cross = B([centered(B([], width="8px", height="16px", backgroundColor="#A0782C")), centered(B([], width="36px", height="8px", backgroundColor="#A0782C")), centered(B([], width="8px", height="30px", backgroundColor="#A0782C"))])
    card("十字架極簡", body([cross, *std("#222222", "#A0782C", "#555555", "center")], "#FFFFFF", pad="26px"))
    card("書籤", body([B([B([T(c, size="sm", weight="bold", color="#FFFFFF", align="center") for c in "每日靈修"], width="34px", backgroundColor="#8B3A3A", cornerRadius="6px", paddingTop="12px", spacing="sm"), B(std("#2E1F1F", "#8B3A3A", "#5A4343"), spacing="md")], "horizontal", spacing="lg")], "#FBF6EF", pad="16px"))
    card("便利貼", body([centered(B([], width="90px", height="18px", backgroundColor="#D9C58A")), *std("#33312A", "#9A6B00", "#4D4938", head=[T("給今天的你 ✎", size="sm", weight="bold", color="#9A6B00")])], "#FFF7A8"))
    photo = B([T(TH, size="xxl", weight="bold", color="#FFFFFF", align="center"), T(R, size="sm", color="#FFFFFF", align="center")], height="130px", background=grad("#5B86E5", "#36D1DC", "135deg"), paddingTop="34px")
    card("拍立得", body([photo, T(V, size="md", weight="bold", color="#222222", margin="lg"), T(R, size="sm", color="#777777", align="end"), SEP("#DDDDDD"), T(N, size="sm", color="#555555")], "#FFFFFF", pad="14px"))
    card("黑板教室", body([B(std("#F5F5F0", "#FFE58A", "#CFE3D5", head=[T(f"今天的功課：{TH}", size="sm", color="#9FD8FF", align="center")]), backgroundColor="#234F3A", paddingAll="18px", spacing="md")], "#8B5A2B", pad="9px"))
    card("霹靂掃描儀", body([B([B([], flex=1, height="7px", backgroundColor=c) for c in ["#2A0000", "#550000", "#990000", "#FF1A1A", "#990000", "#550000", "#2A0000"]], "horizontal", spacing="xs"), *std("#FFFFFF", "#FF5A4F", "#B8C4CC", head=[T("SYSTEM ONLINE ▸ 今日守護模式", size="xs", color="#FF5A4F")])], "#0A0A0C"))
    card("成就解鎖", body([B([B([T("★", size="xl", color="#FFFFFF", align="center")], flex=0, width="44px", height="44px", cornerRadius="100px", backgroundColor="#C9A227", paddingTop="7px"), B([T("成就解鎖", size="xs", color="#8FB8FF"), T(f"{TH}之盾", size="lg", weight="bold", color="#FFFFFF")])], "horizontal", spacing="md", backgroundColor="#FFFFFF1A", cornerRadius="12px", paddingAll="10px"), *std("#FFFFFF", "#8FB8FF", "#CBD8F0")], grad_=grad("#0A1A3F", "#1E4FA0")))
    route = B([B([T("FROM", size="xxs", color="#888888"), T("今天", size="xl", weight="bold", color="#222222")]), B([T("✈", size="xl", color="#1565C0", align="center")]), B([T("TO", size="xxs", color="#888888", align="end"), T(TH, size="xl", weight="bold", color="#1565C0", align="end")])], "horizontal")
    card("登機證", {"type": "bubble", "size": "mega",
        "header": B([T("BOARDING PASS ・ 恩典航空", size="sm", weight="bold", color="#FFFFFF")], backgroundColor="#1565C0", paddingAll="14px"),
        "body": B([route, SEP("#CCCCCC"), T(V, size="md", weight="bold", color="#222222"), B([T(f"航班 {R}", size="xs", color="#1565C0"), T(DATE, size="xs", color="#888888", align="end", flex=0)], "horizontal"), SEP("#CCCCCC"), T("機長廣播", size="xs", weight="bold", color="#1565C0"), T(N, size="sm", color="#444444")], backgroundColor="#FFFFFF", paddingAll="18px", spacing="md")})
    card("日曆撕頁", {"type": "bubble", "size": "mega",
        "header": B([T(f"{now.year} 年 {now.month} 月", size="md", weight="bold", color="#FFFFFF", align="center")], backgroundColor="#C0392B", paddingAll="12px"),
        "body": B([T(str(now.day), size="5xl", weight="bold", color="#C0392B", align="center"), T("星期" + "一二三四五六日"[now.weekday()], size="sm", color="#888888", align="center"), SEP("#DDDDDD"), T(V, size="md", weight="bold", color="#222222", align="center"), T(R, size="sm", color="#C0392B", align="center"), SEP("#DDDDDD"), T(N, size="sm", color="#555555")], backgroundColor="#FFFDF8", paddingAll="18px", spacing="md")})
    card("雜誌大引號", body([T("❝", size="5xl", color="#FF6B35"), T(V, size="xl", weight="bold", color="#111111"), B([B([], width="40px", height="4px", backgroundColor="#FF6B35")]), T(R, size="sm", weight="bold", color="#111111"), T(N, size="sm", color="#666666", margin="xl")], "#F4F4F2", pad="26px"))
    card("天父的信", body([T("親愛的孩子：", size="md", weight="bold", color="#5B4636"), T("今天出門前，想讓你記得這句話——", size="sm", color="#7A6552"), B([T(V, size="md", weight="bold", color="#3E2C1C"), T(R, size="xs", color="#9C6B30", align="end")], backgroundColor="#FFFFFF", cornerRadius="10px", paddingAll="14px", spacing="sm", borderWidth="1px", borderColor="#E5D3B8"), T(N, size="sm", color="#5B4636"), T("永遠看顧你的天父", size="sm", color="#9C6B30", align="end", margin="lg")], "#F6EBD9", pad="22px"))

    # ---- approximate renderer ----
    SIZE = dict(xxs=11, xs=13, sm=14, md=16, lg=19, xl=22, xxl=29, **{"3xl": 35, "4xl": 48, "5xl": 74})
    GAP = dict(none="0", xs="2px", sm="4px", md="8px", lg="12px", xl="16px", xxl="20px")
    def render(n, parent="vertical"):
        m = GAP.get(n.get("margin"), n.get("margin"))
        s = [f"margin-{'left' if parent=='horizontal' else 'top'}:{m}"] if m else []
        if "flex" in n: s.append("flex:0 0 auto" if n["flex"] == 0 else f"flex:{n['flex']} 1 0")
        t = n["type"]
        if t == "filler": return '<div style="flex:1"></div>'
        if t == "separator": return f'<div style="{";".join(s)};border-top:1px solid {n["color"]};flex:none"></div>'
        if t == "text":
            s += [f"font-size:{SIZE[n.get('size','md')]}px", f"color:{n.get('color','#000')}", f"text-align:{ {'start':'left','end':'right','center':'center'}[n.get('align','start')]}", "line-height:1.45"]
            if n.get("weight") == "bold": s.append("font-weight:700")
            if "flex" not in n and parent == "horizontal": s.append("flex:1 1 0")
            return f'<div style="{";".join(s)}">{html.escape(n["text"])}</div>'
        d = n["layout"]
        s += ["display:flex", "min-width:0", f"flex-direction:{'row' if d=='horizontal' else 'column'}"]
        if "flex" not in n and parent == "horizontal" and "width" not in n: s.append("flex:1 1 0")
        if "width" in n: s += [f"width:{n['width']}", "flex:none"]
        if "height" in n: s += [f"height:{n['height']}"] + (["flex:none"] if parent == "vertical" else [])
        if "spacing" in n: s.append(f"gap:{GAP.get(n['spacing'], n['spacing'])}")
        for key, css in [("backgroundColor","background-color"),("cornerRadius","border-radius"),("paddingAll","padding"),("paddingTop","padding-top"),("paddingBottom","padding-bottom"),("paddingStart","padding-left"),("paddingEnd","padding-right")]:
            if key in n: s.append(f"{css}:{n[key]}")
        if "borderWidth" in n: s.append(f"border:{n['borderWidth']} solid {n['borderColor']}")
        if "background" in n:
            g = n["background"]; s.append(f"background:linear-gradient({g['angle']},{g['startColor']},{g['endColor']})")
        return f'<div style="{";".join(s)}">{"".join(render(c, d) for c in n["contents"])}</div>'

    def bubble(b):
        return '<div class="bubble">' + (render(b["header"]) if "header" in b else "") + render(b["body"]) + "</div>"

    SEAL = {1:("#B4550F","#FFFFFF","#8A5A38"),2:("#FFD6A5","#3D2C6B","#FFD6A5"),3:("#8FE3F0","#06283D","#8FE3F0"),
     4:("#FFE9A8","#0B0F2A","#FFE9A8"),5:("#A7D38C","#1F3D2B","#A7D38C"),6:("#8C6200","#FFFFFF","#7A5500"),
     7:("#C2557A","#FFFFFF","#A4607A"),8:("#B03A2E","#FFFFFF","#777777"),9:("#F1C40F","#1C1B29","#D8D8E8"),
     10:("#A0782C","#FFFFFF","#888888"),11:("#8B3A3A","#FFFFFF","#8B6A6A"),12:("#9A6B00","#FFFFFF","#8A7A3A"),
     13:("#3E7BD6","#FFFFFF","#888888"),14:("#FFE58A","#234F3A","#CFE3D5"),15:("#FF1A1A","#FFFFFF","#FF8A80"),
     16:("#C9A227","#0A1A3F","#8FB8FF"),17:("#1565C0","#FFFFFF","#888888"),18:("#C0392B","#FFFFFF","#888888"),
     19:("#FF6B35","#FFFFFF","#888888"),20:("#9C6B30","#FFFFFF","#9C6B30")}
    def header_row(no):
        bg, fg, ink = SEAL[no]
        seal = B([T(TH, size="sm", weight="bold", color=fg, align="center")], flex=0, width="52px",
                 backgroundColor=bg, cornerRadius="4px", paddingAll="5px")
        return B([T(f"每日靈修 ・ {DATE}", size="xs", color=ink), seal], "horizontal", spacing="md")
    def column(box):  # the text column of designs that wrap their content
        return next(x for x in box["contents"] if x.get("layout") == "vertical" and any(c.get("type") == "text" and c["text"].startswith("「") for c in x["contents"]))
    for no, (name, b) in enumerate(C, 1):
        top = b["body"]["contents"]
        if no == 8: continue
        if no in (5, 11): top = column(top[0])["contents"]
        if no == 14: top = top[0]["contents"]
        # drop the older per-card date/theme line so the theme is not shown twice
        if no in (2, 5): top.pop(0)
        top.insert(0, header_row(no))

    return C[number - 1][1]
