#!/usr/bin/env python3
"""Emoji pools: common, wide (whole emoji blocks, ZWJ, skin tones, flags, keycaps) and pools held out for val / test."""
import hashlib
import unicodedata

COMMON = ("🔥 🎉 🚨 ⚠️ ✅ ❌ ❤️ 😂 😍 👍 🙏 💪 📢 📌 📍 📞 📧 📅 ⏰ ⚡ 💡 🔔 🔋 🌧️ ☀️ ❄️ 🌡️ 💨 🌍 🌊 🚗 🚌 🚆 ✈️ 🚲 🛵 🚑 🚒 🚓 🏠 🏥 🏫 🏢 🏆 ⚽ 🏀 🎾 🎁 🎂 🎵 🎬 📷 "
          "💻 📱 🖥️ 🛒 💰 💳 📈 📉 📊 🍕 🍔 ☕ 🍺 🥗 🍎 🌸 🌳 🐶 🐱 🐻 👶 👩 👨 😀 😊 😉 😎 😢 😭 😡 🤔 🤣 🥳 😴 🤒 😱 👏 👋 ✌️ 💔 💥 ✨ ⭐ 🌟 🔴 🟢 🔵 🆕 🆘 ➡️ ⬇️ ☎️ ✉️ "
          "✏️ 🔧 🔨 🧰 🔒 🔑 📦 🚚 💊 💉 🩺 🧪 🧹 🛠️ 🛏️ 🚿 🪑 📚 🎓 📝 🗳️ ⚖️ 🕐 ⏳ ❗ ❓ ‼️ 💬 🗓️ 🧾").split()
SEQ = ("👨‍👩‍👧‍👦 👩‍⚕️ 👨‍🚒 👩‍💻 👨‍🏫 👩‍🍳 👨‍🔧 👩‍🎓 👨‍🌾 👩‍🚀 🧑‍⚖️ 🏳️‍🌈 👁️‍🗨️ 🐕‍🦺 🐻‍❄️ ❤️‍🔥 ❤️‍🩹 🧑‍🚒 👩‍🔬 👨‍👧 👩‍👦 🙋‍♀️ 🤷‍♂️ 🤦‍♀️ 🏃‍♂️ 🚴‍♀️ 🏊‍♂️ 🧘‍♀️ 💆‍♀️ 🙅‍♂️ "
       "👍🏻 👍🏽 👍🏿 👋🏼 🙏🏽 💪🏻 👏🏾 ✌🏼 👶🏽 🤝 🇵🇱 🇺🇦 🇩🇪 🇬🇧 🇫🇷 🇪🇸 🇮🇹 🇨🇿 🇪🇺 🇺🇸 🇸🇰 🇱🇹 1️⃣ 2️⃣ 3️⃣ 4️⃣ 5️⃣ 9️⃣ 🔟 #️⃣ *️⃣").split()


def _wide() -> list[str]:
    out = []
    for a, b in ((0x1F300, 0x1F321), (0x1F32D, 0x1F394), (0x1F3A0, 0x1F3CB), (0x1F3CF, 0x1F3D4), (0x1F3E0, 0x1F3F1), (0x1F3F8, 0x1F3FB),
                 (0x1F400, 0x1F43F), (0x1F442, 0x1F4FD), (0x1F500, 0x1F53E), (0x1F550, 0x1F568), (0x1F5FB, 0x1F650), (0x1F680, 0x1F6C6),
                 (0x1F6EB, 0x1F6ED), (0x1F6F4, 0x1F6FD), (0x1F7E0, 0x1F7EC), (0x1F90C, 0x1F93B), (0x1F93C, 0x1F946), (0x1F947, 0x1FA00),
                 (0x1FA70, 0x1FA75), (0x1FA78, 0x1FA7D), (0x1FA80, 0x1FA87), (0x1FA90, 0x1FAAD), (0x1FAB0, 0x1FABB), (0x1FAC0, 0x1FAC6)):
        for c in range(a, b):
            if unicodedata.category(chr(c)) == "So":
                out.append(chr(c))
    return out + [x + "\ufe0f" for x in "☁☂☃☄☎☔☕☘☠☢☣☮☯☹♠♣♥♦♨♻♿⚒⚓⚔⚗⚙⚛⚽⚾⛄⛅⛈⛏⛑⛔⛪⛰⛲⛳⛵⛷⛸⛹⛺⛽✂✈✍✒✔✖✡✳✴❄❇❎⏱⏲⏸⏹⏺"]


def _h(e: str) -> int:
    return int(hashlib.md5(e.encode()).hexdigest(), 16) % 100


WIDE = [e for e in dict.fromkeys(_wide() + SEQ) if e not in COMMON]
HELD = {"val": [e for e in WIDE if _h(e) < 8], "test": [e for e in WIDE if 8 <= _h(e) < 16]}
TRAIN_WIDE = [e for e in WIDE if _h(e) >= 16]


def pool(split: str, rng) -> list[str]:
    if split == "train":
        return COMMON if rng.random() < 0.55 else TRAIN_WIDE
    r = rng.random()
    return HELD[split] if r < 0.5 else COMMON


if __name__ == "__main__":
    print(len(COMMON), len(TRAIN_WIDE), {k: len(v) for k, v in HELD.items()})
