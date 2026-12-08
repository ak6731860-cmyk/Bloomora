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
  har naam ek button hai (tap = sirf wahi copy).
- **Signature Mix** — alag-alag alphabets ke milte-julte letters + symbol ornaments,
  jaise `⏤͟͞•Ħʏƥ𝐞ɾ•⚡️`. **🌀 Surprise Mix** me 🎲 dabao to har baar naye designs.
- **Name Card** — naam bhejo to **ek hi picture me saare 5 styles** dikhte hain (numbered),
  phir ek chuno. Har style ka alag design hai:

  | Style | Look | Lock |
  |---|---|---|
  | 🖤 Gold Noir | laurel + crown, golden rays | free |
  | 🌸 Rose Pearl | floral petals, rounded frame | free |
  | 🔮 Midnight Violet | orbits, moon phases | free |
  | 💚 Emerald Gold | art-deco sunburst | 🔒 |
  | 🤍 Platinum Navy | geometric compass star | 🔒 |

  Cards me chrome-metal letters, frosted plaque, lens flare, gem aur "Nº" number hai.
- **📸 Photo Card** — apni photo bhejo (caption me naam likho, ya baad me naam bhejo);
  photo gol frame me card par lagti hai. Photo sirf memory me use hoti hai, save nahi hoti.
- **💞 Couple Names** — alag button: `Aria & Kabir` bhejo, 24 joined designs (sirf copy-text) milte hain.
- **💘 Love Card** — alag button: do naam bhejo, seedha 4 love cards ka preview aata hai. 4 tall cards (gold, purple, red, blue) — tumhara diya hua art,
  usme sample naam hata kar tumhare dono naam script style me likhe jaate hain (Hindi naam bhi chalte hain):
  🌕 Golden Destiny · 🔮 Violet Forever · 🌧 Ruby Rain · 🌙 Sapphire Moon.
- **💍 Wedding Card** — `Aria & Kabir, 14 Feb 2027` bhejo (tareekh optional, comma ke bina bhi chalega), 2 invitation cards me se
  chuno: 👑 Golden Crown ya 💜 Violet Royal.
  Art files: `assets/art/love-*.png`, `wed-*.png`. Apni art lagani ho to same naam se replace karo.
  Naam ka font: `fonts/Script.ttf` rakh do (jaise Great Vibes / Allura) to wahi use hoga.
  Art ke licence/rights ka dhyan rakhna.
- **🎀 Bow Designs** — Name Studio me "Bow Designs" aur "Hindi + English Bow" collections
  (`۶ৎ𐙚⋆.𐙚 ̊𝜗ৎ`, `ʚ🎀ɞ`, `୨ৎ` jaise frames). Bow combos Cute Combos, Dividers aur couple frames me bhi hain (`bows.py`).
- **🔤 Name Converter** — English ⇄ Hindi (approximate, spelling check kar lena).
- **🎁 Invite & Unlock** — `/invite` se apna link; `REF_UNLOCK` (default 3) dost judne par
  premium card styles khul jaate hain. Admin ke liye sab hamesha khule.
- **Symbol Vault** (1,000+ symbols), **Kaomoji**, **Cute Combos** (130+), **Bio Lines**,
  **Dividers**, **Royal Frames**, **Usernames**, **Surprise Me**, **My Saved**, **Inline mode**.
- **Welcome banner** — roz naya banner (weekday ke hisaab se) aur festival par (New Year,
  Republic Day, Valentine's, Independence Day, Christmas). Apna logo `assets/banner.png`
  me rakho to wahi dikhega. Diwali/Holi/Eid jaise festivals ke liye `cards.py` ke
  `FESTIVALS_BY_DATE` me date aur greeting likh do.
- **Hindi / English** — 🌐 button ya `/language`.

Kuch Unicode styles phone/app ke hisaab se thode alag dikh sakte hain.

## 3. Commands

`/start`, `/help`, `/about`, `/language`, `/invite`, `/myid` sabke liye. `/stats`, `/broadcast`
aur `/backup` sirf admins ke liye. Bot start hote hi apna command menu khud set kar leta hai —
BotFather me `/setcommands` karne ki zaroorat nahi.

## 4. Broadcast (sabhi users ko message)

1. Photo / video / file / post bot ko bhejo, phir us par **reply** karke `/broadcast` likho.
2. Sirf text ho to: `/broadcast Aapka update yahan`
3. Preview aayega → **Send** dabao → sabko chala jayega. Jinhone bot block kiya hai
   wo apne aap hat jaate hain.

`/stats` me dikhta hai: active / blocked / total, aaj aur 7 din ke naye users, kitne
log aaj active the, Hindi/English ginti, invite se kitne aaye, aur 7 din ke top features.
Users `bloomora.db` me save hote hain.

## 4b. Backup

Bot har `BACKUP_HOURS` (default 24) ghante me database ki copy admins ko Telegram par
bhejta hai aur `backups/` folder me last 7 copies rakhta hai. Abhi turant chahiye to
admin `/backup` bheje. Restore: bot band karo, backup file ka naam `bloomora.db` karke
bot folder me rakh do.

## 4c. Settings (`.env`)

| Naam | Matlab | Default |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | BotFather ka token | zaroori |
| `ADMIN_IDS` | admin ke Telegram ID (comma se alag) | khali |
| `REF_UNLOCK` | kitne invite par premium styles khulein (0 = sab khule) | 3 |
| `BACKUP_HOURS` | backup kitne ghante me | 24 |

## 5. Problem aaye to

| Problem | Fix |
|---|---|
| "Sorry, I could not make the card" | Terminal me `Card rendering failed` ke neeche error padho. Admin ko reply me bhi error dikhta hai. Check karo `fonts/` folder bot.py ke saath hai aur `pip install -r requirements.txt` chala hai. |
| Card me Hindi naam English letters me aata hai | Pillow me "raqm" text engine nahi hai. Card kharab nahi hota, bas Hindi English letters me likha jaata hai. Check: `python -c "from PIL import features; print(features.check('raqm'))"` |
| Banner roz change nahi hota | `assets/banner.png` (purana) delete kar do; wo apna logo samjha jaata hai. |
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
- `translit.py`, `couples.py` — name converter aur couple names
- `couple_cards.py`, `art_cards.py`, `wedding_card.py` — 5 love/wedding cards (`silhouette.py`, `people.py`, `figures.py` wedding ke couple ke liye)
- `cards.py` — name cards aur banner (Pillow); `fonts/` me free fonts
- `styles.py` — fonts, frames, collections, Signature Mix
- `vaults.py` — symbols, kaomoji, cute combos, bio lines, dividers, usernames
- `strings.py` — English / Hindi text
- `users.py`, `broadcast.py` — user database aur safe mass-sending
- `.env` — aapka token (kisi ko mat bhejna; `.env.example` sirf namuna hai)
