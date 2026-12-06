# Bloomora — Premium Name Studio

Bloomora ek Telegram bot hai jo kisi bhi naam ko premium fonts, frames, symbols
aur cute combos me sajata hai, aur uska expensive-looking photo card banata hai.
Built with Python + python-telegram-bot + Pillow.

---

## 1. Pehli baar chalane ke steps (Windows)

**Step 1 — Python.** Python 3.10 ya naya install karo (python.org). Install karte
waqt "Add Python to PATH" ✔ zaroor karo.

**Step 2 — Bot token.** Telegram me `@BotFather` kholo → `/newbot` → naam aur
username do → wo ek token dega (jaise `123456:ABC...`). Ise kisi ko mat dikhana.

**Step 3 — Folder.** Zip ko extract karo. **Poora folder** rakhna: `bot.py` ke
saath `fonts/` aur `assets/` folders bhi hone chahiye (card inhi se bante hain).

**Step 4 — Terminal.** Folder me PowerShell kholo (folder me Shift + right-click →
"Open PowerShell window here") aur ye chalao:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env
notepad .env
```

**Step 5 — `.env` bharo.** Notepad me ye likho aur save karo:

```
TELEGRAM_BOT_TOKEN=yahan_apna_token_paste_karo
ADMIN_IDS=
```

(`ADMIN_IDS` abhi khali chhod sakte ho, Step 7 me bharenge.)

**Step 6 — Bot start.**

```powershell
python bot.py
```

Terminal me ye line dikhni chahiye: `Name cards: ok`. Bot ko Telegram me `/start` bhejo.
Band karne ke liye `Ctrl + C`.

**Step 7 — Admin banna.** Bot ko `/myid` bhejo, jo number mile use `.env` me likho:
`ADMIN_IDS=123456789` (kai admin ho to `111,222`). Bot band karke dobara `python bot.py`.

**Step 8 — Inline mode (optional).** BotFather → `/setinline` → apna bot chuno →
placeholder likho, jaise `Type a name...`. Phir kisi bhi chat me `@YourBot Aria` likho.

Dobara chalane ke liye har baar:

```powershell
.\.venv\Scripts\Activate.ps1
python bot.py
```

---

## 2. Features

- **Stylish Studio** — koi bhi naam bhejo, 15 collections milte hain: 8 frame themes,
  1 **Signature Mix** aur 6 pure-font families. 228 alag fonts, 700+ designs ek naam ke liye.
- **Name Boutique** — 9 sections, 108 premium naam. Har naam ka apna font aur frame hai,
  aur har naam ek button hai (tap = sirf wahi copy).
  Sections: Royal, Noir & Fierce, Celestial, Floral, Cute Symbols, Love & Soft,
  Neon & Anime, **Signature Mix**, Desi Royal.
- **Signature Mix** — alag-alag alphabets ke milte-julte letters + symbol ornaments, jaise
  `⏤͟͞•Ħʏƥ𝐞ɾ•⚡️` aur `𝁾⃬𝂰…🌜𝁾` wala style.
- **Cute Symbols** — moon, star, heart jaise words symbols ban jaate hain (☾ ✦ ♡).
- **Name Card** — 7 premium card styles, har ek ka apna alag design:

  | Style | Look |
  |---|---|
  | 🖤 Gold Noir | laurel + crown medallion, golden rays |
  | 🌸 Rose Pearl | floral petals, rounded frame |
  | 💚 Emerald Gold | art-deco sunburst |
  | ❤️ Ruby Velvet | baroque pattern, wax seal |
  | 🤍 Platinum Navy | geometric compass star |
  | 🔮 Midnight Violet | orbits, moon phases, crescent |
  | 🖤 Onyx Silver | giant monogram, diamond frame |

  Har card par naam ke hisaab se alag "Nº" number aata hai. Hindi naam bhi chalta hai.
- **Symbol Vault** — 1,000+ symbols 25 sections me, har symbol ek button.
- **Kaomoji, Cute Combos (130+), Bio Lines, Dividers** — one tap, one copy.
- **Royal Frames**, **Usernames**, **Surprise Me**, **My Saved** (max 100), **Inline mode**.
- **Welcome banner** — `assets/banner.png` ko apne logo se replace kar sakte ho.
- **Hindi / English** — 🌐 button ya `/language`.
- **Admin broadcast** — niche dekho.

Kuch Unicode styles phone/app ke hisaab se thode alag dikh sakte hain.

## 3. Commands

`/start`, `/help`, `/about`, `/language`, `/myid` sabke liye. `/stats` aur `/broadcast`
sirf admins ke liye. Bot start hote hi apna command menu khud set kar leta hai —
BotFather me `/setcommands` karne ki zaroorat nahi.

## 4. Broadcast (sabhi users ko message)

1. Photo / video / file / post bot ko bhejo, phir us par **reply** karke `/broadcast` likho.
2. Sirf text ho to: `/broadcast Aapka update yahan`
3. Preview aayega → **Send** dabao → sabko chala jayega. Jinhone bot block kiya hai
   wo apne aap hat jaate hain.

`/stats` se active / blocked / total users dikhte hain. Users `bloomora.db` me save hote hain.

## 5. Problem aaye to

| Problem | Fix |
|---|---|
| "Sorry, I could not make the card" | Terminal me `Card rendering failed` ke neeche error padho. Admin ko reply me bhi error dikhta hai. Check karo `fonts/` folder bot.py ke saath hai aur `pip install -r requirements.txt` chala hai. |
| Card me Hindi naam English letters me aata hai | Pillow me "raqm" text engine nahi hai. Card kharab nahi hota, bas Hindi English letters me likha jaata hai. Check: `python -c "from PIL import features; print(features.check('raqm'))"` |
| Card me kuch symbols/emoji nahi dikhte | Card me sirf letters aate hain; symbols wale designs copy-buttons me milte hain. |
| `.env` / token error | `.env` me `TELEGRAM_BOT_TOKEN=` ke baad token sahi paste hua hai? Space ya quotes mat lagao. |
| Bot reply nahi karta | Terminal me `python bot.py` chal raha hona chahiye. Ek hi token se do jagah bot mat chalao. |
| Token leak ho gaya | BotFather → `/revoke` → naya token `.env` me daalo. |

## 6. Tests

```powershell
python -m unittest discover -s tests -v
```

## 7. Files

- `bot.py` — Telegram UI aur callbacks
- `names.py` — 108 premium naam aur unke designs
- `cards.py` — name cards aur banner (Pillow); `fonts/` me free fonts
- `styles.py` — fonts, frames, collections, Signature Mix
- `vaults.py` — symbols, kaomoji, cute combos, bio lines, dividers, usernames
- `strings.py` — English / Hindi text
- `users.py`, `broadcast.py` — user database aur safe mass-sending
- `.env` — aapka token (kisi ko mat bhejna; `.env.example` sirf namuna hai)
