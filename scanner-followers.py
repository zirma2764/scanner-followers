# Versi GRATIS menggunakan twscrape (tidak perlu API key berbayar)
# Cukup pakai akun Twitter biasa
#
# Install: pip install twscrape
# Jalankan: python big_follower_checker_free.py

import asyncio
import json
import os
import time
from datetime import datetime
from twscrape import API
from twscrape.logger import set_log_level

# ──────────────────────────────────────────
# Konfigurasi warna Termux
# ──────────────────────────────────────────
class C:
    GREEN  = '\033[92m'
    RED    = '\033[91m'
    YELLOW = '\033[93m'
    BLUE   = '\033[94m'
    CYAN   = '\033[96m'
    RESET  = '\033[0m'

# ──────────────────────────────────────────
# Konfigurasi — ubah sesuai kebutuhan
# ──────────────────────────────────────────
MIN_FOLLOWERS = 50_000   # Minimal followers agar masuk daftar
MAX_CHECK     = 500      # Maks followers target yang diperiksa
DB_PATH       = "accounts.db"  # File sesi login (otomatis dibuat)


def print_banner():
    print(f"""{C.BLUE}
╔══════════════════════════════════════════╗
║   BIG FOLLOWERS CHECKER v3.0 (FREE)     ║
║   Gratis · Tanpa API key berbayar       ║
║   Cari akun 50K+ yang tidak di-follow   ║
╚══════════════════════════════════════════╝{C.RESET}
""")


# ──────────────────────────────────────────
# Setup akun Twitter untuk scraping
# ──────────────────────────────────────────
async def setup_account(api: API):
    """Tambah & login akun Twitter. Sesi disimpan otomatis."""
    accounts = await api.pool.accounts_info()
    active = [a for a in accounts if a.get("active")]

    if active:
        print(f"{C.GREEN}✅ Akun aktif ditemukan: {len(active)} akun{C.RESET}")
        return True

    print(f"{C.YELLOW}━━━ SETUP AKUN TWITTER ━━━{C.RESET}")
    print(f"{C.CYAN}Masukkan akun Twitter kamu untuk login.")
    print(f"Sesi akan disimpan otomatis, tidak perlu login ulang.{C.RESET}\n")

    username   = input(f"{C.GREEN}Username Twitter kamu (tanpa @): {C.RESET}").strip()
    password   = input(f"{C.GREEN}Password Twitter kamu: {C.RESET}").strip()
    email      = input(f"{C.GREEN}Email akun Twitter: {C.RESET}").strip()
    email_pass = input(f"{C.GREEN}Password email (untuk verifikasi, bisa dikosongkan): {C.RESET}").strip()

    if not username or not password or not email:
        print(f"{C.RED}❌ Username, password, dan email wajib diisi!{C.RESET}")
        return False

    print(f"\n{C.YELLOW}🔐 Mencoba login ke @{username}...{C.RESET}")

    try:
        await api.pool.add_account(
            username,
            password,
            email,
            email_pass or "dummy_email_pass",
        )
        await api.pool.login_all()

        accounts = await api.pool.accounts_info()
        active = [a for a in accounts if a.get("active")]

        if active:
            print(f"{C.GREEN}✅ Login berhasil! Sesi tersimpan di {DB_PATH}{C.RESET}")
            return True
        else:
            print(f"{C.RED}❌ Login gagal. Cek username/password.{C.RESET}")
            print(f"{C.YELLOW}💡 Tips: Coba cara cookie di bawah ini.{C.RESET}")
            return False

    except Exception as e:
        print(f"{C.RED}❌ Error login: {e}{C.RESET}")
        print(f"\n{C.YELLOW}💡 Alternatif: login pakai cookie (lebih stabil){C.RESET}")
        print(f"   1. Buka x.com di browser, login")
        print(f"   2. F12 → Application → Cookies → salin nilai 'auth_token' dan 'ct0'")
        print(f"   3. Jalankan skrip lagi dan pilih opsi cookie\n")
        return False


async def setup_account_cookie(api: API):
    """Login menggunakan cookie browser (lebih stabil)."""
    print(f"\n{C.YELLOW}━━━ LOGIN DENGAN COOKIE ━━━{C.RESET}")
    print(f"{C.CYAN}Cara dapat cookie:{C.RESET}")
    print(f"  1. Buka x.com di Chrome/Firefox, pastikan sudah login")
    print(f"  2. Tekan F12 → tab 'Application' → 'Cookies' → 'https://x.com'")
    print(f"  3. Cari 'auth_token' dan 'ct0', salin nilainya\n")

    username   = input(f"{C.GREEN}Username Twitter (tanpa @): {C.RESET}").strip()
    auth_token = input(f"{C.GREEN}Nilai auth_token: {C.RESET}").strip()
    ct0        = input(f"{C.GREEN}Nilai ct0: {C.RESET}").strip()

    if not all([username, auth_token, ct0]):
        print(f"{C.RED}❌ Semua field wajib diisi!{C.RESET}")
        return False

    cookies = f"auth_token={auth_token}; ct0={ct0}"

    try:
        await api.pool.add_account(
            username,
            "dummy_pass",
            f"{username}@dummy.com",
            "dummy_email_pass",
            cookies=cookies,
        )
        print(f"{C.GREEN}✅ Akun dengan cookie berhasil ditambahkan!{C.RESET}")
        return True
    except Exception as e:
        print(f"{C.RED}❌ Error: {e}{C.RESET}")
        return False


# ──────────────────────────────────────────
# Fungsi utama scraping
# ──────────────────────────────────────────
async def get_target_info(api: API, username: str):
    """Ambil info akun target."""
    try:
        user = await api.user_by_login(username)
        if user:
            return {
                "id":              user.id,
                "name":            user.displayname,
                "username":        user.username,
                "followers_count": user.followersCount,
                "following_count": user.friendsCount,
            }
    except Exception as e:
        print(f"{C.RED}Error ambil info akun: {e}{C.RESET}")
    return None


async def get_followers(api: API, user_id: int, limit: int = 500):
    """Ambil daftar followers akun target."""
    followers = []
    count = 0
    print(f"{C.YELLOW}📥 Mengambil followers (maks {limit})...{C.RESET}")
    try:
        async for user in api.followers(user_id, limit=limit):
            followers.append({
                "id":        user.id,
                "username":  user.username,
                "name":      user.displayname,
                "followers": user.followersCount,
                "verified":  user.blue or user.verified,
                "url":       f"https://x.com/{user.username}",
            })
            count += 1
            if count % 50 == 0:
                print(f"   ✓ {count} followers terkumpul...")
            if count >= limit:
                break
    except Exception as e:
        print(f"{C.RED}Error ambil followers: {e}{C.RESET}")
    return followers


async def get_following_ids(api: API, user_id: int, limit: int = 1000):
    """Ambil set ID akun yang di-follow oleh target."""
    following_ids = set()
    count = 0
    page = 0
    print(f"{C.YELLOW}📋 Mengambil daftar following target (maks {limit})...{C.RESET}")
    try:
        async for user in api.following(user_id, limit=limit):
            following_ids.add(user.id)
            count += 1
            page += 1
            # Batasi maks 10 halaman (~200 akun per halaman)
            if page >= 1000 or count >= limit:
                break
    except Exception as e:
        print(f"{C.RED}Error ambil following: {e}{C.RESET}")
    print(f"   ✓ {count} following ditemukan")
    return following_ids


def filter_big_accounts(followers: list, min_followers: int = 50_000):
    """Filter hanya akun dengan followers >= threshold."""
    return [f for f in followers if f["followers"] >= min_followers]


def classify(big_followers: list, following_ids: set):
    """Pisahkan: difollow balik vs tidak."""
    followed_back     = []
    not_followed_back = []
    for acc in big_followers:
        if acc["id"] in following_ids:
            followed_back.append(acc)
        else:
            not_followed_back.append(acc)
    # Urutkan dari followers terbanyak
    not_followed_back.sort(key=lambda x: x["followers"], reverse=True)
    followed_back.sort(key=lambda x: x["followers"], reverse=True)
    return followed_back, not_followed_back


# ──────────────────────────────────────────
# Main
# ──────────────────────────────────────────
async def main():
    os.system("clear")
    print_banner()
    set_log_level("ERROR")  # Sembunyikan log debug

    api = API(DB_PATH)

    # ── Cek / setup akun ──
    accounts = await api.pool.accounts_info()
    active   = [a for a in accounts if a.get("active")]

    if not active:
        print(f"{C.YELLOW}Belum ada akun aktif. Pilih metode login:{C.RESET}")
        print(f"  {C.GREEN}1{C.RESET}. Login username & password")
        print(f"  {C.GREEN}2{C.RESET}. Login dengan cookie browser (lebih stabil)\n")

        try:
            choice = input(f"{C.GREEN}Pilih [1/2]: {C.RESET}").strip()
        except (ValueError, EOFError):
            choice = "1"

        if choice == "2":
            ok = await setup_account_cookie(api)
        else:
            ok = await setup_account(api)

        if not ok:
            print(f"\n{C.RED}❌ Tidak bisa lanjut tanpa akun aktif.{C.RESET}")
            return
    else:
        print(f"{C.GREEN}✅ Akun aktif: {len(active)} akun tersedia{C.RESET}\n")

    # ── Input target ──
    target = input(f"{C.GREEN}Username target (tanpa @): {C.RESET}").strip().lower()
    if not target:
        print(f"{C.RED}❌ Username tidak boleh kosong!{C.RESET}")
        return

    try:
        max_check = int(input(f"{C.GREEN}Maks followers diperiksa [{MAX_CHECK}]: {C.RESET}") or MAX_CHECK)
    except ValueError:
        max_check = MAX_CHECK
        print(f"{C.YELLOW}Input tidak valid, pakai default {MAX_CHECK}{C.RESET}")

    print(f"\n{C.BLUE}📌 Threshold  : ≥{MIN_FOLLOWERS:,} followers")
    print(f"🔢 Maks periksa: {max_check} followers")
    print(f"🚀 Memulai analisis...{C.RESET}\n")

    # ── Step 1: Info target ──
    print(f"{C.YELLOW}[1/4] Mengambil info @{target}...{C.RESET}")
    info = await get_target_info(api, target)
    if not info:
        print(f"{C.RED}❌ Akun @{target} tidak ditemukan!{C.RESET}")
        return
    print(f"{C.GREEN}✅ {info['name']} (@{target})")
    print(f"   📊 {info['followers_count']:,} followers | {info['following_count']:,} following{C.RESET}\n")

    # ── Step 2: Ambil followers ──
    print(f"{C.YELLOW}[2/4] Mengambil followers...{C.RESET}")
    followers = await get_followers(api, info["id"], max_check)
    if not followers:
        print(f"{C.RED}❌ Gagal mengambil followers!{C.RESET}")
        return
    print(f"{C.GREEN}✅ {len(followers)} followers berhasil diambil{C.RESET}\n")

    # ── Step 3: Filter akun besar ──
    print(f"{C.YELLOW}[3/4] Filter akun ≥{MIN_FOLLOWERS:,} followers...{C.RESET}")
    big = filter_big_accounts(followers, MIN_FOLLOWERS)
    print(f"{C.GREEN}✅ {len(big)} akun besar ditemukan{C.RESET}\n")

    if not big:
        print(f"{C.YELLOW}ℹ️  Tidak ada akun dengan ≥{MIN_FOLLOWERS:,} followers di antara {len(followers)} followers yang diperiksa.{C.RESET}")
        return

    # ── Step 4: Cek follow back ──
    print(f"{C.YELLOW}[4/4] Mengambil daftar following @{target}...{C.RESET}")
    following_ids = await get_following_ids(api, info["id"])

    fb, not_fb = classify(big, following_ids)

    # ── Tampilkan hasil ──
    print(f"\n{C.BLUE}{'═'*60}{C.RESET}")
    print(f"{C.GREEN}📊 HASIL ANALISIS — @{target}{C.RESET}")
    print(f"{C.BLUE}{'═'*60}{C.RESET}")
    print(f"   Followers diperiksa   : {len(followers)}")
    print(f"   Akun ≥50K ditemukan   : {len(big)}")
    print(f"{C.GREEN}   ✓ Difollow balik      : {len(fb)}{C.RESET}")
    print(f"{C.RED}   ✗ TIDAK difollow balik: {len(not_fb)}{C.RESET}")

    if not_fb:
        print(f"\n{C.RED}❌ AKUN BESAR YANG TIDAK DIFOLLOW BALIK:{C.RESET}")
        print("─" * 58)
        print(f"{'No':<4} {'Username':<22} {'Followers':>12}  {'V'}")
        print("─" * 58)
        for i, a in enumerate(not_fb[:30], 1):
            v = "✓" if a["verified"] else " "
            print(f"{i:<4} @{a['username']:<21} {a['followers']:>12,}  [{v}]")
        if len(not_fb) > 30:
            print(f"\n   ... dan {len(not_fb) - 30} akun lainnya (lihat file)")
    else:
        print(f"\n{C.GREEN}✅ Semua akun besar sudah difollow balik!{C.RESET}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
        print(f"\n\033[92m✅ Selesai!\033[0m")
    except KeyboardInterrupt:
        print(f"\n\033[93m⚠️  Dibatalkan oleh user\033[0m")
    except Exception as e:
        print(f"\033[91m❌ Error tidak terduga: {e}\033[0m")
    finally:
        input("\n\033[96mTekan Enter untuk keluar...\033[0m")
