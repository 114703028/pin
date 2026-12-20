import threading
import time
import keyboard

# 大千鍵盤按鍵 -> 對應注音符號（用於即時預覽顯示）
DACHEN_KEY_TO_BOPOMOFO = {
    "1": "ㄅ", "q": "ㄆ", "a": "ㄇ", "z": "ㄈ",
    "2": "ㄉ", "w": "ㄊ", "s": "ㄋ", "x": "ㄌ",
    "e": "ㄍ", "d": "ㄎ", "c": "ㄏ",
    "r": "ㄐ", "f": "ㄑ", "v": "ㄒ",
    "5": "ㄓ", "t": "ㄔ", "g": "ㄕ", "b": "ㄖ",
    "y": "ㄗ", "h": "ㄘ", "n": "ㄙ",
    "u": "ㄧ", "j": "ㄨ", "m": "ㄩ",
    "8": "ㄚ", "i": "ㄛ", "k": "ㄜ", ",": "ㄝ",
    "9": "ㄞ", "o": "ㄟ", "l": "ㄠ", ".": "ㄡ",
    "0": "ㄢ", "p": "ㄣ", ";": "ㄤ", "/": "ㄥ",
    "-": "ㄦ",
}

def is_modifier_active():
    return (
        keyboard.is_pressed("ctrl")
        or keyboard.is_pressed("left ctrl")
        or keyboard.is_pressed("right ctrl")
        or keyboard.is_pressed("shift")
        or keyboard.is_pressed("left shift")
        or keyboard.is_pressed("right shift")
        or keyboard.is_pressed("alt")
        or keyboard.is_pressed("left alt")
        or keyboard.is_pressed("right alt")
        or keyboard.is_pressed("windows")
        or keyboard.is_pressed("left windows")
        or keyboard.is_pressed("right windows")
    )

def keys_to_bopomofo_text(key_items):
    """把大千按鍵清單（如 ['f', 'u', '/']）轉成注音字串（如 'ㄑㄧㄥ'）。"""
    chars = []
    for item in key_items:
        if item == "space":
            continue
        for ch in str(item):
            sym = DACHEN_KEY_TO_BOPOMOFO.get(ch)
            if sym:
                chars.append(sym)
    return "".join(chars)

def preview_bopomofo(buf):
    """
    根據目前 buffer（0~2 碼）產生即時注音預覽字串：
    - 1 碼：顯示聲母／零聲母起手對應符號
    - 2 碼：優先查 SYLLABLE_OVERRIDE，查不到再拼 INITIAL_MAP + FINAL_MAP
    """
    if not buf:
        return ""

    if len(buf) == 1:
        k1 = buf[0]
        if (k1, k1) in SYLLABLE_OVERRIDE:
            return keys_to_bopomofo_text(SYLLABLE_OVERRIDE[(k1, k1)])
        return keys_to_bopomofo_text([INITIAL_MAP.get(k1, "")])

    k1, k2 = buf[0], buf[1]
    pair = (k1, k2)
    if pair in SYLLABLE_OVERRIDE:
        return keys_to_bopomofo_text(SYLLABLE_OVERRIDE[pair])

    b1 = INITIAL_MAP.get(k1, "")
    b2 = FINAL_MAP.get(k2, "")
    return keys_to_bopomofo_text([b1, b2])


# 1. 第 3 鍵聲調映射 -> 大千注音聲調鍵位
# g=2聲(6), h=3聲(3), j=4聲(4), k=輕聲(7), space=1聲(space)
TONE_MAP = {
    "g": "6",
    "h": "3",
    "j": "4",
    "k": "7",
    "space": "space",
}

# 2. 小鶴雙拼第 1 鍵（聲母） -> 大千注音鍵位
INITIAL_MAP = {
    "b": "1", "p": "q", "m": "a", "f": "z",
    "d": "2", "t": "w", "n": "s", "l": "x",
    "g": "e", "k": "d", "h": "c",
    "j": "r", "q": "f", "x": "v",
    "v": "5", "i": "t", "u": "g", "r": "b",
    "z": "y", "c": "h", "s": "n", 
    "y": "u", "w": "j",
}

# 3. 小鶴雙拼第 2 鍵（單字母韻母鍵） -> 大千注音基本鍵位（已校正）
FINAL_MAP = {
    "a": "8",   # ㄚ
    "o": "ji",   # ㄛ / ㄨㄛ（三拼建議走 SYLLABLE_OVERRIDE）
    "e": "k",   # ㄜ / ㄝ（視組合微調）
    "i": "u",   # ㄧ
    "u": "j",   # ㄨ / ㄩ
    "v": "jo",   # ㄩ / ㄨㄟ / ㄩ
    "d": "9",   # ㄞ
    "w": "o",   # ㄟ
    "c": "l",   # ㄠ
    "z": ".",   # ㄡ
    "j": "0",   # ㄢ
    "f": "p",   # ㄣ
    "h": ";",   # ㄤ
    "g": "/",   # ㄥ
    "s": "j/",   # ㄨㄥ / ㄩㄥ 尾碼 ㄥ
    "k": "u/",   # ㄧㄥ / ㄨㄞ 尾碼
    "n": "ul",   # ㄧㄠ
    "l": "u;",   # ㄧㄤ / ㄨㄤ
    "r": "j0",   # ㄨㄢ / ㄩㄢ
    "t": "m,",   # ㄩㄝ / ㄝ
    "y": "jp",   # ㄨㄣ / ㄩㄣ
    "p": "u,",   # ㄧㄝ
    "x": "j8",   # ㄨㄚ / ㄧㄚ
    "m": "u0",   # ㄧㄢ
    "b": "up",   # ㄧㄣ
    "q": "u.",   # ㄧㄡ
}

# 4. 特殊完整音節 / 零聲母 / 衍生直譯表（優先查這個）
# 格式：(第1鍵, 第2鍵) -> 大千注音按鍵清單（不含聲調）
SYLLABLE_OVERRIDE = {
    # 零聲母與常見衍生（aa / oo / ee / yi 等）
    ("a", "a"): ["8"],               # aa -> ㄚ
    ("o", "o"): ["i"],               # oo -> ㄛ
    ("e", "e"): ["k"],               # ee -> ㄜ
    ("e", "i"): ["o"],               # ei -> ㄟ
    #("y", "i"): ["u"],               # yi -> ㄧ
    #("w", "u"): ["j"],               # wu -> ㄨ
    ("y", "u"): ["m"],               # yu -> ㄩ
    ("a", "i"): ["9"],               # ai -> ㄞ
    ("a", "o"): ["k"],               # ao -> ㄠ
    ("o", "u"): ["l"],               # ou -> ㄡ
    ("a", "n"): ["0"],               # an -> ㄢ
    ("e", "n"): ["p"],               # en -> ㄣ
    #("a", "h"): [","],               # ang -> ㄤ
    #("e", "g"): [";"],               # eng -> ㄥ
    ("e", "r"): ["-"],               # er -> ㄦ

    
    ("b", "o"): ["1", "i"],               # bo -> ㄅㄛ
    ("p", "o"): ["q", "i"],               # po -> ㄆㄛ
    ("m", "o"): ["a", "i"],               # mo -> ㄇㄛ
    ("f", "o"): ["z", "i"],               # fo -> ㄈㄛ
    
    ("n", "v"): ["s", "m"],        # ㄋㄩ
    ("l", "v"): ["x", "m"],        # ㄌㄩ
    ("j", "u"): ["r", "m"],        # ㄐㄩ
    ("q", "u"): ["f", "m"],        # ㄑㄩ
    ("x", "u"): ["v", "m"],        # ㄒㄩ

    ("j", "x"): ["r", "u", "8"],   # ㄐㄧㄚ
    ("q", "x"): ["f", "u", "8"],   # ㄑㄧㄚ
    ("x", "x"): ["v", "u", "8"],   # ㄒㄧㄚ

    ("j", "y"): ["s", "m", "p"],   # ㄐㄩㄣ
    ("q", "y"): ["f", "m", "p"],   # ㄑㄩㄣ
    ("x", "y"): ["v", "m", "p"],   # ㄒㄩㄣ

    ("j", "r"): ["s", "m", "0"],   # ㄐㄩㄢ
    ("q", "r"): ["f", "m", "0"],   # ㄑㄩㄢ
    ("x", "r"): ["v", "m", "0"],   # ㄒㄩㄢ

    ("g", "k"): ["e", "j", "9"],   # ㄍㄨㄞ
    ("k", "k"): ["d", "j", "9"],   # ㄎㄨㄞ
    ("h", "k"): ["c", "j", "9"],   # ㄏㄨㄞ

    ("v", "l"): ["5", "j", ";"],   # ㄓㄨㄤ
    ("i", "l"): ["t", "j", ";"],   # ㄔㄨㄤ
    ("u", "l"): ["g", "j", ";"],   # ㄕㄨㄤ
    ("r", "l"): ["b", "j", ";"],   # ㄖㄨㄤ
    ("g", "l"): ["e", "j", ";"],   # ㄍㄨㄤ
    ("k", "l"): ["d", "j", ";"],   # ㄎㄨㄤ
    ("h", "l"): ["c", "j", ";"],   # ㄏㄨㄤ

    ("n", "v"): ["s", "m"],   # ㄋㄩ
    ("l", "v"): ["x", "m"],   # ㄌㄩ
    ("j", "v"): ["r", "m"],   # ㄐㄩ
    ("q", "v"): ["f", "m"],   # ㄑㄩ
    ("x", "v"): ["v", "m"],   # ㄒㄩ
    #("v", "v"): ["5", "j", "o"],   # ㄓㄨㄟ
    #("i", "v"): ["t", "j", "o"],   # ㄔㄨㄟ
    #("u", "v"): ["g", "j", "o"],   # ㄕㄨㄟ
    #("r", "v"): ["b", "j", "o"],   # ㄖㄨㄟ
    #("z", "v"): ["y", "j", "o"],   # ㄗㄨㄟ
    #("c", "v"): ["h", "j", "o"],   # ㄘㄨㄟ
    #("s", "v"): ["n", "j", "o"],   # ㄙㄨㄟ
    #("g", "v"): ["e", "j", "o"],   # ㄍㄨㄟ
    #("k", "v"): ["d", "j", "o"],   # ㄎㄨㄟ
    #("h", "v"): ["c", "j", "o"],   # ㄏㄨㄟ

    ("y", "e"): ["u", ","],               # ye -> ㄧㄝ

    ("y", "t"): ["m", ","],        # ㄩㄝ
    ("y", "r"): ["m", "0"],        # ㄩㄢ
    ("y", "y"): ["m", "p"],        # ㄩㄣ
    ("y", "s"): ["m", "/"],        # ㄩㄥ

    ("v", "i"): ["5"],        # ㄓ
    ("i", "i"): ["t"],        # ㄔ
    ("u", "i"): ["g"],        # ㄕ
    ("r", "i"): ["b"],        # ㄖ
    ("z", "i"): ["y"],        # ㄗ
    ("c", "i"): ["h"],        # ㄘ
    ("s", "i"): ["n"],        # ㄙ


    # 常見三拼與高頻音節直譯
    #("n", "i"): ["s", "u"],            # ㄋㄧ (ni)
    #("h", "c"): ["c", "k"],            # ㄏㄠ (hao)
    #("h", "o"): ["c", "k"],            # 容錯支援 ho -> ㄏㄠ
    #("q", "k"): ["f", "u", ";"],       # ㄑㄧㄥ (qing)
    #("t", "n"): ["w", "u", "0"],       # ㄊㄧㄢ (tian)
    #("d", "s"): ["2", "j", ";"],       # ㄉㄨㄥ (dong)
    #("h", "h"): ["c", ","],            # ㄏㄤ (hang)
}

buffer = []
enabled = True
ignore_until = 0.0
stop_event = threading.Event()


def send_bopomofo_seq(keys_to_send):
    global ignore_until
    ignore_until = time.monotonic() + (len(keys_to_send) * 0.035) + 0.14
    for item in keys_to_send:
        target = "space" if item == "space" else item
        if target == "/":
            keyboard.press(53)
            time.sleep(0.025)
            keyboard.release(53)
            print("[除錯 / 送出後] 已完成 scan_code=53 的 press 與 release")
        elif target == "-":
            keyboard.press(12)
            time.sleep(0.025)
            keyboard.release(12)
            print("[除錯 / 送出後] 已完成 scan_code=12 的 press 與 release")
        else:
            keyboard.press(target)
            time.sleep(0.02)
            keyboard.release(target)
        time.sleep(0.02)
    ignore_until = time.monotonic() + 0.01

def append_key_or_chars(target_list, value):
    if not value:
        return
    if value == "space":
        target_list.append("space")
    else:
        # 若是 "j0"、"u," 這類多鍵字串，會拆成 ["j", "0"]、["u", ","] 依序送出
        for ch in value:
            target_list.append(ch)


def emit_bopomofo(k1, k2, k3_token):
    tone_key = TONE_MAP.get(k3_token)
    if tone_key is None:
        return False

    keys_to_send = []
    pair = (k1, k2)

    if pair in SYLLABLE_OVERRIDE:
        for item in SYLLABLE_OVERRIDE[pair]:
            append_key_or_chars(keys_to_send, item)
    else:
        b1 = INITIAL_MAP.get(k1)
        b2 = FINAL_MAP.get(k2)
        if not b1 or not b2:
            return False
        append_key_or_chars(keys_to_send, b1)
        append_key_or_chars(keys_to_send, b2)

    append_key_or_chars(keys_to_send, tone_key)
    send_bopomofo_seq(keys_to_send)
    print(f"\n[送出序列] {k1}{k2} -> {keys_to_send}")
    return True


def handle_key_event(event):
    global buffer, enabled

    if event.event_type != keyboard.KEY_DOWN:
        return True

    if time.monotonic() < ignore_until:
        return True

    key_name = (event.name or "").lower()

    if is_modifier_active() or key_name in (
        "ctrl", "left ctrl", "right ctrl",
        "shift", "left shift", "right shift",
        "alt", "left alt", "right alt",
        "windows", "left windows", "right windows",
    ):
        if key_name in ("ctrl", "left ctrl", "right ctrl"):
            buffer.clear()
        return True

    if key_name == "f8":
        enabled = not enabled
        buffer.clear()
        print(f"\n[狀態] 轉譯已{'開啟' if enabled else '暫停'}")
        return True

    if key_name == "esc":
        print("\n[結束] 收到 Esc，正在解除鍵盤監聽...")
        stop_event.set()
        return False

    if not enabled:
        return True

    if key_name == "backspace":
        if buffer:
            buffer.pop()
        return True

    is_single_alpha = len(key_name) == 1 and "a" <= key_name <= "z"

    if len(buffer) < 2:
        if is_single_alpha:
            buffer.append(key_name)
            now_preview = preview_bopomofo(buffer)
            print(f"\n[緩衝] {buffer} (已收 {len(buffer)}/2 碼) | 注音預覽: {now_preview}")
            return False
        return True

    if len(buffer) == 2:
        tone_token = "space" if key_name == "space" else (key_name if is_single_alpha else None)
        if tone_token in TONE_MAP:
            k1, k2 = buffer[0], buffer[1]
            buffer.clear()
            ok = emit_bopomofo(k1, k2, tone_token)
            #if not ok:
                #print(f"\n[未收錄組合] ({k1}, {k2})，請補進 SYLLABLE_OVERRIDE 或查表")
            return False
        else:
            buffer.clear()
            return True

    return True


def main():
    print("啟動中（純 keyboard 套件 + suppress=True）...")
    print("按 F8 暫停/恢復，按 Esc 結束。")
    print("規則：第1鍵(聲母) + 第2鍵(韻母) + 第3鍵(g=2聲, h=3聲, j=4聲, k=輕聲, Space=1聲)")

    keyboard.hook(handle_key_event, suppress=True)
    try:
        while not stop_event.is_set():
            stop_event.wait(timeout=0.2)
    finally:
        keyboard.unhook_all()
        print("\n[已關閉] 鍵盤監聽已完全解除")


if __name__ == "__main__":
    main()