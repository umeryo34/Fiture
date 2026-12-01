"""定番メニュー（FoodPresets.json）を作るスクリプト。

文部科学省「日本食品標準成分表（八訂）増補2023年」第2章（データ）の Excel から
可食部100gあたりの値を読み、下の MENU に書いた1人前の量を掛けて kcal と PFC を計算する。

使い方:
  1. https://www.mext.go.jp/a_menu/syokuhinseibun/mext_00001.html から「第2章（データ）」の Excel を保存
  2. python3 make_food_presets.py 保存したExcel
     → Fiture/Fiture/Resources/FoodPresets.json を上書きする

メニューを増やすときは MENU に1行足す。parts は (食品番号, グラム) の組。
成分表に無い商品などは、JSON に "parts" を使わず数値を直接書いた項目を手で足してもよい（EXTRA を参照）。
"""
import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "Fiture", "Fiture", "Resources", "FoodPresets.json")

SOURCE = "日本食品標準成分表（八訂）増補2023年から引用"
SOURCE_URL = "https://www.mext.go.jp/a_menu/syokuhinseibun/mext_00001.html"

# (カテゴリID, 名前, 絵文字)
CATEGORIES = [
    ("staple", "主食", "🍚"),
    ("dish", "ごはんもの・麺", "🍛"),
    ("protein", "肉・魚・卵・大豆", "🍗"),
    ("side", "おかず", "🍳"),
    ("plant", "野菜・くだもの", "🥦"),
    ("drink", "乳製品・飲み物", "🥛"),
    ("sweets", "パン・おやつ", "🍪"),
]

# (カテゴリID, ID, 名前, 量の目安, [(食品番号, g), ...])
MENU = [
    ("staple", "rice", "ごはん", "茶碗1杯 150g", [("01088", 150)]),
    ("staple", "rice-large", "ごはん（大盛り）", "250g", [("01088", 250)]),
    ("staple", "brown-rice", "玄米ごはん", "茶碗1杯 150g", [("01085", 150)]),
    ("staple", "onigiri", "おにぎり（塩むすび）", "1個 100g", [("01111", 100)]),
    ("staple", "bread", "食パン", "6枚切り1枚 60g", [("01026", 60)]),
    ("staple", "roll", "ロールパン", "1個 30g", [("01034", 30)]),
    ("staple", "croissant", "クロワッサン", "1個 40g", [("01209", 40)]),
    ("staple", "bagel", "ベーグル", "1個 90g", [("01148", 90)]),
    ("staple", "udon", "うどん（ゆで）", "1玉 230g", [("01039", 230)]),
    ("staple", "soba", "そば（ゆで）", "1玉 170g", [("01128", 170)]),
    ("staple", "pasta", "スパゲッティ（ゆで）", "1人前 250g", [("01064", 250)]),
    ("staple", "oatmeal", "オートミール", "30g", [("01004", 30)]),
    ("staple", "cornflakes", "コーンフレーク", "40g", [("01137", 40)]),
    ("staple", "mochi", "もち", "1個 50g", [("01117", 50)]),

    ("dish", "curry-rice", "カレーライス", "ごはん250g＋ポークカレー200g", [("01088", 250), ("18041", 200)]),
    ("dish", "oyakodon", "親子丼", "ごはん250g＋具200g", [("01088", 250), ("18030", 200)]),
    ("dish", "fried-rice", "チャーハン", "1人前 250g", [("18057", 250)]),
    ("dish", "meat-sauce", "ミートソーススパゲッティ", "めん250g＋ソース150g", [("01064", 250), ("17033", 150)]),
    ("dish", "okonomiyaki", "お好み焼き", "1枚 250g", [("18053", 250)]),
    ("dish", "gratin", "えびグラタン", "1人前 250g", [("18003", 250)]),
    ("dish", "cup-noodle", "カップめん（しょうゆ味）", "1個 めん・スープ込み 78g", [("01191", 78)]),
    ("dish", "instant-noodle", "袋めん（油揚げ）", "1袋 スープ込み 100g", [("01057", 100)]),

    ("protein", "chicken-breast", "鶏むね肉（皮なし・焼き）", "100g", [("11288", 100)]),
    ("protein", "sasami", "ささみ（ゆで）", "1本 50g", [("11229", 50)]),
    ("protein", "chicken-thigh", "鶏もも肉（皮つき・生）", "100g", [("11221", 100)]),
    ("protein", "pork-loin", "豚ロース（生）", "100g", [("11123", 100)]),
    ("protein", "salmon", "鮭（焼き）", "1切れ 80g", [("10136", 80)]),
    ("protein", "mackerel", "さば（焼き）", "1切れ 80g", [("10156", 80)]),
    ("protein", "tuna-sashimi", "まぐろ赤身（刺身）", "5切れ 60g", [("10253", 60)]),
    ("protein", "tuna-can-water", "ツナ缶（水煮）", "1缶 70g", [("10260", 70)]),
    ("protein", "tuna-can-oil", "ツナ缶（油漬）", "1缶 70g", [("10263", 70)]),
    ("protein", "boiled-egg", "ゆで卵", "1個 50g", [("12005", 50)]),
    ("protein", "fried-egg", "目玉焼き", "1個 50g", [("12021", 50)]),
    ("protein", "natto", "納豆", "1パック 45g", [("04046", 45)]),
    ("protein", "tofu-firm", "木綿豆腐", "1/2丁 150g", [("04032", 150)]),
    ("protein", "tofu-silken", "絹ごし豆腐", "1/2丁 150g", [("04033", 150)]),
    ("protein", "ham", "ロースハム", "2枚 20g", [("11176", 20)]),
    ("protein", "sausage", "ウインナー", "2本 40g", [("11186", 40)]),
    ("protein", "bacon", "ベーコン", "1枚 17g", [("11183", 17)]),

    ("side", "karaage", "鶏のから揚げ", "5個 150g", [("18054", 150)]),
    ("side", "tonkatsu", "とんかつ（ロース）", "1枚 120g", [("11276", 120)]),
    ("side", "hamburg", "ハンバーグ", "1個 150g", [("18050", 150)]),
    ("side", "gyoza", "ぎょうざ", "6個 150g", [("18002", 150)]),
    ("side", "shumai", "しゅうまい", "4個 80g", [("18012", 80)]),
    ("side", "harumaki", "春巻き", "1本 50g", [("18056", 50)]),
    ("side", "croquette", "ポテトコロッケ", "1個 70g", [("18018", 70)]),
    ("side", "ebi-fry", "えびフライ", "2本 60g", [("18020", 60)]),
    ("side", "mapo-tofu", "麻婆豆腐", "1人前 200g", [("18049", 200)]),
    ("side", "nikujaga", "肉じゃが", "1人前 200g", [("18036", 200)]),
    ("side", "happosai", "八宝菜", "1人前 200g", [("18048", 200)]),
    ("side", "subuta", "酢豚", "1人前 200g", [("18047", 200)]),
    ("side", "chikuzenni", "筑前煮", "1人前 150g", [("18035", 150)]),
    ("side", "kinpira", "きんぴらごぼう", "小鉢 60g", [("18033", 60)]),

    ("plant", "banana", "バナナ", "1本 100g", [("07107", 100)]),
    ("plant", "apple", "りんご", "1/2個 120g", [("07148", 120)]),
    ("plant", "mikan", "みかん", "1個 80g", [("07027", 80)]),
    ("plant", "strawberry", "いちご", "5粒 75g", [("07012", 75)]),
    ("plant", "kiwi", "キウイ", "1個 90g", [("07054", 90)]),
    ("plant", "avocado", "アボカド", "1/2個 70g", [("07006", 70)]),
    ("plant", "broccoli", "ブロッコリー（ゆで）", "50g", [("06264", 50)]),
    ("plant", "sweet-potato", "さつまいも（蒸し）", "1/2本 100g", [("02007", 100)]),
    ("plant", "potato", "じゃがいも（蒸し）", "1個 100g", [("02018", 100)]),

    ("drink", "milk", "牛乳", "コップ1杯 200g", [("13003", 200)]),
    ("drink", "soy-milk", "豆乳", "コップ1杯 200g", [("04052", 200)]),
    ("drink", "yogurt-plain", "ヨーグルト（無糖）", "100g", [("13025", 100)]),
    ("drink", "yogurt-sweet", "ヨーグルト（加糖）", "1個 100g", [("13026", 100)]),
    ("drink", "cheese", "プロセスチーズ", "1切れ 20g", [("13040", 20)]),
    ("drink", "orange-juice", "オレンジジュース", "コップ1杯 200g", [("07042", 200)]),
    ("drink", "cola", "コーラ", "1缶 350g", [("16053", 350)]),
    ("drink", "beer", "ビール", "1缶 350g", [("16006", 350)]),

    ("sweets", "melon-pan", "メロンパン", "1個 100g", [("15132", 100)]),
    ("sweets", "anpan", "あんパン", "1個 100g", [("15069", 100)]),
    ("sweets", "cream-pan", "クリームパン", "1個 100g", [("15070", 100)]),
    ("sweets", "donut", "ドーナツ", "1個 60g", [("15077", 60)]),
    ("sweets", "shortcake", "いちごのショートケーキ", "1個 110g", [("15170", 110)]),
    ("sweets", "pudding", "プリン", "1個 100g", [("15086", 100)]),
    ("sweets", "castella", "カステラ", "1切れ 50g", [("15009", 50)]),
    ("sweets", "chocolate", "ミルクチョコレート", "1/2枚 25g", [("15116", 25)]),
    ("sweets", "chips", "ポテトチップス", "1/2袋 30g", [("15103", 30)]),
    ("sweets", "ice-cream", "アイスクリーム", "1個 100g", [("13043", 100)]),
    ("sweets", "almond", "アーモンド（素焼き）", "10粒 15g", [("05040", 15)]),
]

# 検索用の読み（ひらがな）。漢字の名前でも「からあげ」「とうふ」などで見つかるようにする
READING = {
    "rice": "ごはん", "rice-large": "ごはん おおもり", "brown-rice": "げんまいごはん", "onigiri": "おにぎり しおむすび",
    "bread": "しょくぱん", "roll": "ろーるぱん", "croissant": "くろわっさん", "bagel": "べーぐる", "udon": "うどん",
    "soba": "そば", "pasta": "すぱげってぃ ぱすた", "oatmeal": "おーとみーる", "cornflakes": "こーんふれーく", "mochi": "もち",
    "curry-rice": "かれーらいす", "oyakodon": "おやこどん", "fried-rice": "ちゃーはん", "meat-sauce": "みーとそーす すぱげってぃ ぱすた",
    "okonomiyaki": "おこのみやき", "gratin": "えびぐらたん", "cup-noodle": "かっぷめん かっぷらーめん", "instant-noodle": "ふくろめん いんすたんとらーめん",
    "chicken-breast": "とりむねにく", "sasami": "ささみ", "chicken-thigh": "とりももにく", "pork-loin": "ぶたろーす",
    "salmon": "さけ しゃけ", "mackerel": "さば", "tuna-sashimi": "まぐろ さしみ", "tuna-can-water": "つなかん みずに",
    "tuna-can-oil": "つなかん あぶらづけ", "boiled-egg": "ゆでたまご", "fried-egg": "めだまやき たまご", "natto": "なっとう",
    "tofu-firm": "もめんどうふ とうふ", "tofu-silken": "きぬごしどうふ とうふ", "ham": "はむ", "sausage": "ういんなー そーせーじ",
    "bacon": "べーこん", "karaage": "とりのからあげ からあげ 唐揚げ", "tonkatsu": "とんかつ", "hamburg": "はんばーぐ",
    "gyoza": "ぎょうざ", "shumai": "しゅうまい", "harumaki": "はるまき", "croquette": "ころっけ", "ebi-fry": "えびふらい",
    "mapo-tofu": "まーぼーどうふ", "nikujaga": "にくじゃが", "happosai": "はっぽうさい", "subuta": "すぶた",
    "chikuzenni": "ちくぜんに", "kinpira": "きんぴらごぼう", "banana": "ばなな", "apple": "りんご", "mikan": "みかん",
    "strawberry": "いちご", "kiwi": "きうい", "avocado": "あぼかど", "broccoli": "ぶろっこりー", "sweet-potato": "さつまいも",
    "potato": "じゃがいも", "milk": "ぎゅうにゅう みるく", "soy-milk": "とうにゅう", "yogurt-plain": "よーぐると むとう",
    "yogurt-sweet": "よーぐると かとう", "cheese": "ちーず", "orange-juice": "おれんじじゅーす", "cola": "こーら",
    "beer": "びーる", "melon-pan": "めろんぱん", "anpan": "あんぱん", "cream-pan": "くりーむぱん", "donut": "どーなつ",
    "shortcake": "しょーとけーき けーき", "pudding": "ぷりん", "castella": "かすてら", "chocolate": "ちょこれーと",
    "chips": "ぽてとちっぷす", "ice-cream": "あいすくりーむ あいす", "almond": "あーもんど なっつ",
}

# 成分表に無いものを数値で直接書く場合はここに足す（出典が成分表でないことが分かるよう source を書く）
EXTRA = [
    # {"category": "drink", "id": "my-protein", "name": "プロテイン", "portion": "1杯 30g",
    #  "calories": 120, "protein": 24, "fat": 1.5, "carbs": 3, "source": "商品の栄養成分表示"},
]

# 列: 食品番号, 食品名, エネルギー(kcal), たんぱく質, 脂質, 炭水化物（成分識別子 ENERC_KCAL, PROT-, FAT-, CHOCDF-）
COL_CODE, COL_NAME, COL_KCAL, COL_PROT, COL_FAT, COL_CARB = 1, 3, 6, 9, 12, 20


def read_table(path):
    z = zipfile.ZipFile(path)
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns):
            shared.append("".join(t.text or "" for t in si.iter("{%s}t" % ns["m"])))

    def col(ref):
        n = 0
        for ch in re.match(r"[A-Z]+", ref).group(0):
            n = n * 26 + ord(ch) - 64
        return n - 1

    table = {}
    for row in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter("{%s}row" % ns["m"]):
        values = {}
        for c in row.findall("m:c", ns):
            v = c.find("m:v", ns)
            if v is None:
                continue
            value = shared[int(v.text)] if c.get("t") == "s" else v.text
            values[col(c.get("r"))] = value
        code = (values.get(COL_CODE) or "").strip()
        if re.fullmatch(r"\d{5}", code):
            table[code] = values
    return table


def number(text):
    """成分表の表記（推定値の括弧、Tr=微量、-=未測定）を数値にする"""
    text = (text or "").strip().strip("()")
    if text in ("", "-", "Tr", "(Tr)"):
        return 0.0
    return float(text)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    missing = [fid for _, fid, *_ in MENU if fid not in READING]
    if missing:
        sys.exit(f"READING に読みがありません: {missing}")
    table = read_table(sys.argv[1])
    categories = {cid: {"id": cid, "name": name, "emoji": emoji, "foods": []} for cid, name, emoji in CATEGORIES}

    for cid, fid, name, portion, parts in MENU:
        total = {"calories": 0.0, "protein": 0.0, "fat": 0.0, "carbs": 0.0}
        for code, grams in parts:
            row = table.get(code)
            if row is None:
                sys.exit(f"食品番号 {code}（{name}）が見つかりません")
            for key, column in (("calories", COL_KCAL), ("protein", COL_PROT), ("fat", COL_FAT), ("carbs", COL_CARB)):
                total[key] += number(row.get(column)) * grams / 100
        categories[cid]["foods"].append({
            "id": fid,
            "name": name,
            "reading": READING.get(fid, ""),
            "portion": portion,
            "calories": round(total["calories"]),
            "protein": round(total["protein"], 1),
            "fat": round(total["fat"], 1),
            "carbs": round(total["carbs"], 1),
            "foodCodes": [code for code, _ in parts],
        })

    for item in EXTRA:
        item = dict(item)
        categories[item.pop("category")]["foods"].append(item)

    data = {
        "version": 1,
        "source": SOURCE,
        "sourceURL": SOURCE_URL,
        "note": "量は一般的な1人前の目安です。成分表の可食部100gあたりの値から計算しています。",
        "categories": [c for c in categories.values() if c["foods"]],
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"{sum(len(c['foods']) for c in data['categories'])} 品を書き出しました: {os.path.normpath(OUT)}")


if __name__ == "__main__":
    main()
