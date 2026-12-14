# Konsep Entry — CoinGecko × Superteam "Long Tail", Track AI Agents

Disusun: 6 Des 2026 (23:2x WIB) · Status: scope disetujui user 8 Des 17:08 WIB; build dimulai via koordinator + reviewer Gemini/Codex (Grok kehabisan kredit, tidak bisa menjawab). Belum ada pendaftaran.
Semua klaim aturan/deadline/hadiah di bawah dikutip dari halaman resmi atau Builder Kit — bukan dari postingan X atau artikel pihak ketiga saja. Tautan sumber ada di tiap bagian.

---

## 1. Aturan terverifikasi

### 1.1 Hackathon-nya
- **Nama:** Long Tail: a CoinGecko API Hackathon on Solana — CoinGecko API × Superteam.
- **Jendela build:** 1–15 Des 2026. **Hasil:** 22 Des 2026.
  Sumber: halaman hackathon resmi https://superteam.fun/earn/hackathon/long-tail ("Build window 1–15 Dec", "Results 22 Dec").
- **Deadline submit: 15 Des 2026, 23:59 UTC = 16 Des 2026, 06:59 WIB.**
  Catatan kejujuran: teks halaman resmi yang terbaca hanya menulis jendela "1–15 Dec" — jam 23:59 UTC berasal dari **data halaman resmi + form submit** (bukan dari postingan X): dua ringkasan independen yang membaca page data resmi Superteam sama-sama menulis "deadline 15 December 2026, 23:59:59 UTC", dan layar konfirmasi form akses API juga menulis "submit projects through Superteam Earn by 15 December, 23:59 UTC". Target internal kita: submit **15 Des siang WIB** supaya ada margin.
- **Total hadiah hackathon (5 track, 25 pemenang):** $31.250 USDC + paket API CoinGecko senilai $90.432 + 8 HP Seeker; pool ditulis "$125.000+".
  Sumber: halaman hackathon resmi (angka ini naik dari $100.000+ / 4 track karena track Seeker ditambahkan 4 Des).

### 1.2 Hadiah track AI Agents (5 pemenang)
| Tempat | Hadiah |
|---|---|
| 1 | **$3.000 USDC** + paket API Lite 1 tahun (senilai $5.988) |
| 2 | **$2.000 USDC** + paket API Lite 1 tahun (senilai $5.988) |
| 3 | **$1.250 USDC** + paket API Lite 1 tahun (senilai $5.988) |
| 4 | Paket API Analyst 1 tahun (senilai $1.548) — **bukan cash** |
| 5 | Paket API Analyst 1 tahun (senilai $1.548) — **bukan cash** |

USDC hanya untuk juara 1–3, dibayar Superteam via Earn. Paket API tidak bisa diuangkan/ditransfer. Pemenang mengirim email akun CoinGecko via form privat dalam 14 hari setelah pengumuman 22 Des; paket diterapkan paling lambat 15 Jan 2027.
Sumber: halaman track resmi https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/ , bagian Prizes + Prize terms.

### 1.3 Akses API gratis (Analyst)
- **Isi form akses sebelum 12 Des 2026, 23:59 UTC (= 13 Des 06:59 WIB).** Key dikirim **via email**.
- Yang didapat: key API CoinGecko paket **Analyst — 500.000 calls, 500 RPM**, gratis **sampai 31 Des 2026**, mencakup REST + WebSocket, plus endpoint eksklusif seperti **onchain megafilter**. Webhook TIDAK termasuk.
- Form meminta profil Superteam Earn. Key hanya untuk proyek hackathon sendiri — dilarang dibagikan/dijual/dipakai menjual ulang data; penyalahgunaan bisa dicabut.
- Target internal: isi form **7–8 Des** (jangan mepet 12 Des) supaya key sempat datang sebelum hari build inti.
Sumber: halaman track resmi, bagian "How to get started" + "Access terms".

### 1.4 Syarat submit
- Link aplikasi/demo live — kalau tidak ada UI (agent/bot), link repo.
- **Repo GitHub publik.**
- **Video demo maks 3 menit** (YouTube, Loom, atau X), bisa dilihat siapa pun lewat link.
- **README** berisi: langkah setup + `.env.example` (tanpa key asli), seksi singkat **"How Coingecko API is used"**, seksi **"How Solana is used"**, **2–4 screenshot atau GIF**, dan — untuk proyek lama — **apa yang dibangun sejak 1 Des**.
- Data CoinGecko harus diberi atribusi di mana pun ditampilkan ("Data by Coingecko API", mengikuti attribution guide).
- Dokumen/deck tambahan boleh ditaruh di repo.
Sumber: halaman track resmi, bagian "What to submit".

### 1.5 Eligibilitas (ini yang paling menentukan desain entry)
- Terbuka untuk individu/tim di seluruh dunia, tunduk pada syarat Superteam Earn + **regional eligibility CoinGecko**.
- **Proyek harus dibangun selama hackathon. Proyek lama hanya boleh ikut dengan fitur baru yang jelas terpisah, dibangun mulai 1 Des, dan README wajib menjelaskan fitur itu.**
- Satu proyek, satu track. Tim boleh ikut beberapa track dengan proyek berbeda; menang maks 1x per track.
- **Data CoinGecko API wajib jadi bagian inti produk.** API/data/infrastruktur lain boleh dipakai sebagai pelengkap.
- **Proyek wajib memakai Solana:** data onchain Solana, atau user menghubungkan wallet Solana, menandatangani transaksi, membayar, atau memakai program Solana.
- **Jangan pernah commit API key. Key bocor atau hasil fabrikasi = langsung gugur.**
Sumber: halaman track resmi, bagian "Eligibility".

### 1.6 Kriteria juri
- **Usefulness** — masalah nyata untuk user spesifik; apakah orang akan memakainya minggu depan?
- **Coingecko data at work** — data yang menggerakkan produk, dan dipakai dengan baik.
- **Execution** — jalan end-to-end, dan **juri bisa menjalankannya dari README**.
- **Solana integration** — pemakaian Solana yang bermakna: data onchain, wallet, pembayaran, program, Actions/Blinks.
- **Design and demo** — UX jelas dan cerita 3 menit yang jelas.
- **Lensa track ini: apakah agent bertindak andal sendiri, dan apakah jawabannya berdasar data?** ("does it act reliably on its own, and are its answers grounded in data?")
- FAQ resmi: agent **tidak wajib trading** — agent riset, monitoring, dan pelaporan sama diterimanya.
Sumber: halaman track resmi, bagian "What judges look for" + FAQ.

### 1.7 Yang TIDAK dipertimbangkan
- Slide, mock-up, atau video konsep tanpa build yang bekerja.
- Proyek yang menyebut CoinGecko tapi tidak memakai API secara bermakna.
- **Template, starter, atau resep Builder Kit dengan skin baru dan sedikit perubahan.**
- Key bocor, hasil fabrikasi, atau satu proyek didaftarkan ke beberapa track.
Sumber: halaman track resmi, bagian "Not considered for prizes".

### 1.8 MCP vs REST — tidak butuh Claude Code
Halaman track resmi menulis persis: **"Use the Coingecko MCP server, the Agent Skill, the SDKs or plain REST."**
Jadi **REST biasa diperbolehkan penuh** — tidak ada kewajiban memakai MCP atau Claude Code. Kita tidak punya Claude Code (butuh akun berbayar) dan itu bukan penghalang. Yang dipakai: REST langsung dari Python (bot yang sudah ada juga Python), sesuai contoh curl di Builder Kit.
Sumber: halaman track resmi, bagian "About this track"; Builder Kit https://faint-thicket-5vqq.here.now/index.html.

---

## 2. Konsep entry: "GoneeeeBot — New Pool Scout"

### 2.1 Ide dalam satu kalimat
Modul **baru** di @GoneeeeBot yang **menyaring pool baru Solana dengan data CoinGecko**, memberi tiap pool **skor + alasan berbasis angka yang bisa dilacak ke sumbernya**, lalu mengirim hasilnya ke Telegram — sebagai perintah on-demand dan brief harian otomatis.

### 2.2 Kenapa ide ini
- Ide ini adalah **ide contoh resmi #4 di halaman track** ("New-pool scout"): *"Screens new Solana pools against your rules, drops obvious risks (mint authority still live, thin liquidity) and posts a short daily brief with its reasons to Telegram or Discord. Data: megafilter, Token Info, recent trades."*
- Ini nyambung langsung dengan yang sudah ada: @GoneeeeBot hari ini sudah bisa **scan token** (paste alamat kontrak / link DexScreener / $CASHTAG → kartu scan, terverifikasi di SOL) + AI chat via Gemini. Scout adalah **modul terpisah dengan sumber data berbeda (CoinGecko, bukan DexScreener)** dan fungsi berbeda (menemukan pool baru, bukan menjawab scan atas permintaan token tertentu).
- Ini juga nyambung dengan CryptoNite: brief harian scout bisa melengkapi price board 3×/hari yang sudah berjalan di channel.

### 2.3 Apa yang dilakukan agent (alur pengguna)
1. **Discovery otomatis (cron, mis. tiap 30 menit):** ambil pool Solana yang baru dibuat ≤24 jam via megafilter, urutkan dari yang terbaru.
2. **Filter risiko keras (gugur langsung):** mint authority masih hidup, freeze authority masih hidup, `is_honeypot` true, nama/simbol NSFW, likuiditas di bawah ambang, tidak ada trade sama sekali.
3. **Scoring transparan (0–100) untuk yang lolos filter**, tiap komponen skor menampilkan angka + sumbernya:
   - Likuiditas (`reserve_in_usd`) dan volume 24j
   - Aktivitas: jumlah buys/sells dan **buyer unik** (h1/h24) — pembeli banyak lebih bermakna dari volume besar
   - Kepercayaan: **GT score** + breakdown-nya (pool, transaction, creation, info, holders)
   - Konsentrasi holder: top-10 ≤ ambang (mis. 35%), jumlah holder
   - Developer: `developer_holding_percentage` rendah lebih baik
   - Status launchpad: `graduation_percentage` / sudah migrasi dari pump.fun atau belum
   - Momentum harga: perubahan harga h1/h24 (dilaporkan apa adanya, bukan sebagai prediksi)
4. **Kartu Telegram** (memakai gaya kartu scan Rick-style yang sudah ada di bot): nama/symbol, skor, 3–5 alasan teratas **dengan angka**, 1–2 risiko yang tercatat, link GeckoTerminal per pool, dan label **"Data by Coingecko API"** + "Bukan financial advice".
5. **Dua cara pakai:**
   - `/scout` — scan on-demand, kembalikan top 5 pool terbaru yang lolos.
   - **Brief harian otomatis** (pagi, mengikuti jadwal CryptoNite ~08:00 WIB) — top 5 pool 24 jam terakhir ke channel/grup.
6. **Anti-duplikat:** bot menyimpan pool yang sudah dilaporkan (pola `bot_state.json` yang sudah ada) supaya pool yang sama tidak dikirim berulang.

### 2.4 Yang membuat fitur ini "jelas terpisah" (syarat eligibilitas proyek lama)
- File/modul **baru** (mis. `scout.py` + `coingecko_client.py`), ditulis mulai 7 Des 2026 — bukan edit kosmetik pada scan DexScreener yang lama.
- Sumber data **baru dan berbeda**: seluruh angka scout berasal dari CoinGecko API (tanpa API ini fiturnya tidak ada datanya).
- Perintah **baru** (`/scout`) + cron brief **baru**.
- README akan punya seksi eksplisit **"What was built from 1 Dec 2026"** yang menjelaskan keempat poin di atas.
- Handler scan lama (`/scan` via DexScreener) **tidak diubah** — supaya batas lama vs baru bisa dibuktikan dari git history.

### 2.5 Kenapa cocok dengan lensa juri
- **Bertindak sendiri:** cron discovery + brief harian berjalan tanpa perintah; `/scout` on-demand.
- **Tiap angka tertelusur:** skor dipecah per komponen, tiap angka dikutip dari field API + link GeckoTerminal; tidak ada angka karangan (pelajaran yang sama dengan yang dipakai di Delphi: klaim tanpa sumber = tidak lolos).
- **CoinGecko inti:** discovery (megafilter), keamanan (Token Info), detail (Pool Data), harga (token_price) — semuanya CoinGecko; DexScreener tidak dipakai di modul ini.
- **Solana bermakna:** network `solana`, DEX Solana (Raydium/pump.fun/dll.), data launchpad pump.fun — bukan sekadar menyebut Solana.
- **Usefulness spesifik:** user CryptoNite / trader Solana yang mau daftar pool baru yang sudah disaring risiko dasarnya, tanpa membaca 50 pool mentah.
- **Execution:** bot sudah hidup (bot.py ~30 KB, sudah jalan di VM ini); juri bisa menjalankan dari README dengan key sendiri.

### 2.6 Diferensiasi (risiko: ide ini ide contoh resmi — peserta lain bisa bikin yang sama)
Yang membedakan dari sekadar "resep Builder Kit dengan skin baru" (yang eksplisit tidak dipertimbangkan):
- Aturan skor **transparan dan bisa dijelaskan** (bukan black box): tiap komponen + ambangnya ditulis di README, jadi juri bisa mengaudit kenapa satu pool dapat skor 82 dan yang lain 41.
- **Alasan berbahasa manusia per pool**, bukan dump tabel mentah.
- Integrasi ke **bot Telegram yang sudah hidup** dengan format kartu yang sudah teruji di pengguna nyata, plus brief harian otomatis.
- **Jejak audit**: tiap kartu menyimpan snapshot angka + waktu pengambilan, jadi angka di kartu bisa dicek ulang ke API.
- Bukan salinan resep Builder Kit "24/7 market agent" — resep itu hanya dipakai sebagai referensi endpoint.

---

## 3. Arsitektur

### 3.1 Komponen
```
Telegram (@GoneeeeBot, bot.py yang sudah ada — TIDAK diubah kecuali tambah command)
   │
   ├── scout.py (BARU) — orkestrasi: discovery → filter → scoring → format kartu
   ├── coingecko_client.py (BARU) — REST client CoinGecko (header x-cg-pro-api-key dari .env)
   ├── scoring.py (BARU, boleh gabung ke scout.py) — aturan skor transparan + ambang
   ├── scout_state.json (BARU) — pool yang sudah dilaporkan (anti-duplikat)
   └── cron — scan tiap 30 mnt + brief harian ~08:00 WIB
```
- Bahasa: Python (sama dengan bot yang ada).
- Lokasi bot saat ini: `~/workspace/telegram-cryptonite/bot/bot.py` (+ `test_handlers.py`, `bot_state.json`, `bot.log`).
- Key: `.env` (tidak pernah di-commit) + `.env.example` (nama variabel saja) + `.gitignore`.
- Atribusi: "Data by Coingecko API" di tiap kartu + README.

### 3.2 Endpoint CoinGecko yang dipakai
Base: `https://pro-api.coingecko.com/api/v3` · Auth: header `x-cg-pro-api-key: $COINGECKO_API_KEY`.
Semua path di bawah terverifikasi dari docs.coingecko.com (dibaca 6 Des 2026).

| # | Endpoint | Dipakai untuk | Field kunci |
|---|---|---|---|
| 1 | `GET /onchain/pools/megafilter` | **Discovery pool baru** — filter network Solana, DEX, likuiditas, FDV, volume; `sort=pool_created_at_desc` untuk pool terbaru (pola launchpad dari panduan resmi) | `pool_created_at`, `fdv_usd`, `reserve_in_usd`, `volume_usd` (m5–h24), `price_change_percentage`, `transactions` (buys/sells/buyers/sellers) |
| 2 | `GET /onchain/networks/solana/tokens/{address}/info` | **Token Info — keamanan & kepercayaan** | `gt_score` + `gt_score_details`, `holders.count`, `holders.distribution_percentage` (Solana: top_10 / 11_20 / 21_40 / rest), `mint_authority`, `freeze_authority`, `is_honeypot`, `is_nsfw`, `developer_address`, `developer_holding_percentage`, `launchpad_details.graduation_percentage`, `gt_verified` |
| 3 | `GET /onchain/networks/solana/pools/{address}` | **Pool Data — detail pool kandidat** | `base_token_price_usd`, `pool_created_at`, `fdv_usd`, `market_cap_usd`, `reserve_in_usd`, `volume_usd`, `transactions`, `locked_liquidity_percentage`, `launchpad_details` |
| 4 | `GET /onchain/simple/networks/solana/token_price/{address}?include_24hr_price_change=true` | **Harga live + perubahan 24j** (contoh curl persis dari Builder Kit) | harga USD, perubahan 24j |
| 5 | (opsional) Recent trades pool — disebut di halaman track sebagai data scout | Konfirmasi aktivitas nyata di balik volume | **Path pasti dikonfirmasi dari referensi saat build** |

**Catatan kejujuran:** untuk megafilter, yang terverifikasi dari panduan resmi adalah *pola* filternya (filter by liquidity/FDV/volume/network/DEX; `sort=pool_created_at_desc`) dan bentuk responsnya — **nama parameter query persisnya belum saya baca dari halaman referensi endpoint**. Tugas pertama hari build (7 Des): buka halaman referensi megafilter dan kunci parameternya sebelum menulis kode discovery. Hal yang sama untuk endpoint recent trades (#5).

### 3.3 Alur data
```
cron / /scout
  → megafilter (pool Solana baru ≤24j, sort terbaru)
  → untuk tiap kandidat: Token Info + Pool Data (+ token_price)
  → filter keras (mint/freeze/honeypot/NSFW/likuiditas/trade nol) → gugur
  → scoring 0–100 + alasan per komponen (tiap angka + link GeckoTerminal)
  → dedup via scout_state.json
  → kartu Telegram ke user/channel + simpan snapshot angka (audit trail)
```
### 3.4 Anggaran rate limit
Analyst: 500.000 calls, 500 RPM. Perkiraan: scan 30 menit × ~50 pool × ~3 call = ±150 call/jam — **jauh di bawah limit**. Tidak butuh WebSocket untuk v1 (polling REST cukup); WebSocket dicatat sebagai peningkatan pasca-hackathon, bukan janji demo.

---

## 4. Rencana build harian (7–15 Des 2026, WIB)

| Hari | Kerja | Tenggat / catatan |
|---|---|---|
| **Sen 7 Des** | Kunci parameter megafilter dari halaman referensi; kerangka `coingecko_client.py` + `scout.py` (struktur + mock data dulu kalau key belum datang); repo publik disiapkan | **Bentrok:** build point-and-click 03:05 + news-image 09:00 — slot hackathon sore/malam saja. **User: isi form API hari ini (7–8 Des).** |
| **Sel 8 Des** | Discovery megafilter nyata + scoring v1; uji di pool Solana nyata | Butuh key Analyst sudah di tangan |
| **Rab 9 Des** | Integrasi Token Info + filter risiko (mint/freeze/honeypot/holder/dev) | |
| **Kam 10 Des** | Command `/scout` + format kartu Telegram + dedup state | |
| **Jum 11 Des** | Brief harian otomatis (cron) + uji end-to-end di grup/channel CryptoNite | Uji dengan pengguna nyata (Irwan) |
| **Sab 12 Des** | Polish; README lengkap (setup, `.env.example`, "How Coingecko API is used", "How Solana is used", **"Built from 1 Dec"**, 2–4 screenshot/GIF); atribusi | **Form API ditutup 12 Des 23:59 UTC = 13 Des 06:59 WIB** — jangan sampai key belum diklaim. Delphi berakhir 12 Des 00:00 WIB (hari padat). |
| **Min 13 Des** | Rekam video demo (user, lihat §6); freeze fitur — tidak ada fitur baru setelah ini | Naskah + storyboard disiapkan 12 Des |
| **Sen 14 Des** | **Uji juri:** clone segar dari repo publik, jalankan HANYA dari README (tanpa bantuan), perbaiki yang gagal | Buffer sehari penuh |
| **Sel 15 Des** | **SUBMIT ke Superteam Earn — target siang WIB** (batas 23:59 UTC = 16 Des 06:59 WIB) | Repo + video + README + handle X harus lengkap |
| **Sel 22 Des** | Pengumuman hasil | |

---

## 5. Risiko & kesenjangan

1. **Key API tergantung aksi user + email.** Tanpa key Analyst, megafilter (endpoint eksklusif Analyst) tidak bisa dipakai dan discovery tidak jalan. Mitigasi: isi form 7–8 Des; build hari pertama memakai mock/struktur supaya tidak idle menunggu key.
2. **Waktu mepet + bentrok.** 9 hari kalender, tapi 7 Des sudah terisi 2 build bounty dan 12 Des penutupan Delphi. Mitigasi: scope v1 ketat (4 endpoint, 1 command, 1 brief harian); fitur tambahan (WebSocket, filter lanjutan) dicoret dari v1.
3. **Ide ini ide contoh resmi.** Peserta lain bisa membangun scout serupa. Mitigasi: diferensiasi di §2.6 (skor transparan + alasan + bot hidup + audit trail) — dan jangan sekali-kali menyalin resep Builder Kit.
4. **Parameter megafilter belum dikunci** (lihat §3.2). Risiko kecil, teratasi di hari pertama build.
5. **Demo video — keputusan user 6 Des 23:28 WIB: "kamu yg rakit saja".** Gone yang merakit: naskah + tangkapan layar asli bot + voiceover + perakitan video ≤3 menit (13 Des). Tidak butuh waktu Irwan merekam layar HP.
6. **Handle X tim belum diketahui** (akun X baru user). Wajib ada sebelum submit 15 Des.
7. **Regional eligibility CoinGecko** — periksa saat mengisi form (Indonesia umumnya eligible, tapi konfirmasi di form; bukan asumsi).
8. **Bot berjalan di mana pasca-hackathon?** Bot saat ini jalan dari VM ini. Untuk juri, yang penting README bisa dijalankan dari clone segar — uji itu dilakukan 14 Des. Hosting jangka panjang di luar scope hackathon.
9. **Data holder bersifat Beta** (catatan resmi Token Info: data holders masih Beta, cakupan/frekuensi update masih ditingkatkan) — jadi distribusi holder dipakai sebagai sinyal, bukan angka mutlak; tulis itu di kartu/README supaya jujur.
10. **Bukan financial advice.** Semua kartu + README wajib menulis ini; agent tidak pernah menyuruh beli/jual — hanya menyaring + memberi alasan.

---

## 6. Aksi yang butuh user (checklist)

- [ ] **Isi form akses Analyst (7–8 Des, paling lambat sebelum 12 Des 23:59 UTC)** — butuh profil Superteam Earn; key dikirim ke email. Jangan bagikan key di chat; simpan ke `.env` saat build.
- [ ] **Beri tahu handle X tim** (akun X baru) — wajib di form submit.
- [ ] **Setujui scope:** `/scout` on-demand + brief harian otomatis ke channel/grup CryptoNite (posting otomatis channel sudah diizinkan, tapi ini fitur baru — konfirmasi sekali lagi).
- [ ] **Putuskan nama proyek + repo publik:** repo baru (mis. `goneeee-scout`) atau folder/repo bot yang ada — putuskan saat build 7 Des.
- [ ] **Video demo ≤3 menit (13 Des)** — **keputusan user 6 Des 23:28 WIB: Gone yang merakit** dari tangkapan layar asli bot + voiceover; agent siapkan naskah + storyboard pada 12 Des, tidak butuh Irwan merekam layar HP.
- [ ] **Uji brief harian (11 Des):** baca kartu scout pertama dan beri masukan (ambang skor, format, jam kirim).
- [ ] **Jangan commit/publish API key** di mana pun (repo, screenshot, video) — cek ulang sebelum submit.

---

## 7. Sumber (dibaca 6 Des 2026)

1. Halaman track resmi — https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/
2. Halaman hackathon resmi — https://superteam.fun/earn/hackathon/long-tail
3. Long Tail Builder Kit — https://faint-thicket-5vqq.here.now/index.html
4. CoinGecko docs: Querying Onchain Data — https://docs.coingecko.com/docs/querying-onchain-data
5. CoinGecko docs: Megafilter for Pools — https://docs.coingecko.com/reference/pools-megafilter
6. CoinGecko docs: Token Info by Token Address — https://docs.coingecko.com/reference/token-info-contract-address
7. CoinGecko docs: Specific Pool Data by Pool Address — https://docs.coingecko.com/reference/pool-address
8. Jam deadline 23:59 UTC — data halaman resmi + form submit, dikonfirmasi dua ringkasan independen atas page data resmi (teks halaman yang terlihat hanya menulis jendela "1–15 Dec").

*Dokumen ini hanya konsep. Tidak ada pendaftaran, form, API key, kode, atau submit yang dilakukan saat penyusunannya.*
