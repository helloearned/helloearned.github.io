#!/usr/bin/env python3
"""EarnEd Arena – model ilościowy dla top 100 altcoinów.

Uruchamiany przez GitHub Actions o 00:00, 08:00 i 16:00 (czas polski).
Tylko publiczne dane rynkowe. Wynik: arena/data.json + arena/history.json.
"""
import json, math, os, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import numpy as np

OUT_DIR = os.environ.get("ARENA_DIR", "arena")
DATA_FILE = os.path.join(OUT_DIR, "data.json")
HIST_FILE = os.path.join(OUT_DIR, "history.json")
TZ = ZoneInfo("Europe/Warsaw")
WORKER = "https://earned-bot.hello-earned.workers.dev"
STEP_H = 4               # aktualizacja co 4h, zaraz po zamknięciu świecy 4h (UTC)
HORIZON_H = 24          # prognoza na 24 godziny
BARS_H = 4              # świece 4h
H_BARS = HORIZON_H // BARS_H
TOP_N = 100
UA = {"User-Agent": "EarnEd-Arena/1.0"}

STABLE = {"USDT", "USDC", "DAI", "FDUSD", "TUSD", "USDE", "USDS", "PYUSD", "USD1", "BUSD", "USDD",
          "FRAX", "EURC", "EURT", "USDP", "GUSD", "LUSD", "CRVUSD", "GHO", "USDB", "USDX", "USDY",
          "RLUSD", "USDF", "USDTB", "BFUSD", "USD0", "SUSDE", "SUSDS", "SDAI", "USDG", "USDO", "AUSD",
          "XAUT", "PAXG", "BUIDL", "USYC", "OUSG", "USTB", "FDIT", "SYRUPUSDC", "USDA", "DOLA", "EUSD"}
SKIP = {"BTC", "WBTC", "WETH", "STETH", "WSTETH", "WEETH", "CBBTC", "RETH", "WBETH", "BTCB", "LBTC",
        "SOLVBTC", "METH", "EZETH", "JITOSOL", "MSOL", "BNSOL", "CBETH", "RSETH", "OSETH", "TBTC",
        "WBT", "BSC-USD", "CLBTC", "LSETH", "SAVAX", "STHYPE", "KHYPE", "JUPSOL", "SWETH", "PUFETH",
        "UNIBTC", "PUMPBTC", "ENZOBTC", "FBTC", "XSOLVBTC", "BBTC", "WHYPE", "WBNB", "WAVAX", "WMATIC",
        "WTRX", "WSOL", "STKAAVE", "EETH", "LEO", "OKB", "CRO", "GT", "KCS", "BGB", "HTX", "MX", "WHITEBTC"}
SKIP_WORDS = ("wrapped", "staked", "bridged", "liquid staking", "restaked", "tokenized", "usd ", " usd")


def log(*a):
    print(*a, flush=True)


def get(url, tries=3, timeout=20):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except Exception as e:  # noqa
            last = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"{url} -> {last}")


# ---------------------------------------------------------------- dane
NAMES = {"ETH": "Ethereum", "XRP": "XRP", "BNB": "BNB", "SOL": "Solana", "DOGE": "Dogecoin", "ADA": "Cardano",
         "TRX": "TRON", "LINK": "Chainlink", "AVAX": "Avalanche", "SUI": "Sui", "XLM": "Stellar", "TON": "Toncoin",
         "HBAR": "Hedera", "SHIB": "Shiba Inu", "DOT": "Polkadot", "LTC": "Litecoin", "BCH": "Bitcoin Cash",
         "UNI": "Uniswap", "PEPE": "Pepe", "NEAR": "NEAR", "APT": "Aptos", "AAVE": "Aave", "ICP": "Internet Computer",
         "ETC": "Ethereum Classic", "POL": "Polygon", "RENDER": "Render", "FET": "Artificial Superintelligence",
         "ARB": "Arbitrum", "OP": "Optimism", "ATOM": "Cosmos", "FIL": "Filecoin", "INJ": "Injective", "TIA": "Celestia",
         "SEI": "Sei", "WLD": "Worldcoin", "ENA": "Ethena", "ONDO": "Ondo", "TAO": "Bittensor", "HYPE": "Hyperliquid",
         "JUP": "Jupiter", "BONK": "Bonk", "WIF": "dogwifhat", "FLOKI": "Floki", "TRUMP": "Official Trump",
         "ALGO": "Algorand", "VET": "VeChain", "XMR": "Monero", "STX": "Stacks", "IMX": "Immutable", "GRT": "The Graph",
         "LDO": "Lido DAO", "CRV": "Curve", "MKR": "Maker", "SAND": "The Sandbox", "MANA": "Decentraland",
         "AXS": "Axie Infinity", "GALA": "Gala", "PENDLE": "Pendle", "JTO": "Jito", "PYTH": "Pyth Network",
         "ZEC": "Zcash", "DASH": "Dash", "EGLD": "MultiversX", "THETA": "Theta", "KAS": "Kaspa", "VIRTUAL": "Virtuals",
         "S": "Sonic", "PENGU": "Pudgy Penguins", "EIGEN": "EigenLayer", "STRK": "Starknet", "ZK": "ZKsync",
         "BERA": "Berachain", "KAITO": "Kaito", "RAY": "Raydium", "CAKE": "PancakeSwap", "XTZ": "Tezos", "EOS": "EOS",
         "IOTA": "IOTA", "NEO": "NEO", "QNT": "Quant", "RUNE": "THORChain", "CFX": "Conflux", "ORDI": "ORDI",
         "1000SATS": "SATS", "NOT": "Notcoin", "PNUT": "Peanut", "MOVE": "Movement", "ME": "Magic Eden",
         "ENS": "ENS", "COMP": "Compound", "SNX": "Synthetix", "DYDX": "dYdX", "GMX": "GMX", "APE": "ApeCoin",
         "CHZ": "Chiliz", "FLOW": "Flow", "MINA": "Mina", "KAVA": "Kava", "ROSE": "Oasis", "ZRO": "LayerZero",
         "W": "Wormhole", "ETHFI": "ether.fi", "AR": "Arweave", "AERO": "Aerodrome", "MORPHO": "Morpho",
         "PUMP": "Pump.fun", "WLFI": "World Liberty Financial", "XPL": "Plasma", "ASTER": "Aster", "LINEA": "Linea"}
BAD_SUFFIX = ("UP", "DOWN", "BULL", "BEAR")
STOCKS = {"MSTR", "CRCL", "NVDA", "MU", "QQQ", "GOOGL", "GOOG", "SOXL", "SOXS", "KORU", "EWY", "SKHY", "SNDK", "SNXX",
          "TSLA", "AAPL", "AMZN", "META", "MSFT", "COIN", "HOOD", "SPY", "PLTR", "AMD", "NFLX", "SPCX", "TQQQ", "SQQQ",
          "AVGO", "ORCL", "INTC", "TSM", "BABA", "GME", "AMC", "IBIT", "GLD", "SLV", "UVXY", "ARKK", "SMCI", "RDDT"}


def top_coins():
    """Top altcoiny wg obrotu 24h na Binance (publiczne dane), bez stablecoinów i tokenów opakowanych."""
    info = get("https://data-api.binance.vision/api/v3/exchangeInfo?permissions=SPOT")
    trading = {s["symbol"] for s in info.get("symbols", []) if s.get("status") == "TRADING"
               and s.get("quoteAsset") == "USDT"}
    rows = get("https://data-api.binance.vision/api/v3/ticker/24hr")
    coins = []
    for r in rows:
        sym = r["symbol"]
        if sym not in trading or not sym.endswith("USDT"):
            continue
        base = sym[:-4]
        if base in STABLE or base in SKIP or base.endswith(BAD_SUFFIX) or "USD" in base or "EUR" in base:
            continue
        if base.endswith("B") and (base[:-1] in STOCKS or base in STOCKS):
            continue
        qv = float(r.get("quoteVolume") or 0)
        if qv <= 0:
            continue
        coins.append({"sym": base, "name": NAMES.get(base, base), "vol24": qv})
    coins.sort(key=lambda c: -c["vol24"])
    for i, c in enumerate(coins, 1):
        c["rank"] = i
    return coins[:160]


def k_binance(sym, limit=1000):
    rows = get(f"https://data-api.binance.vision/api/v3/klines?symbol={sym}USDT&interval=4h&limit={limit}")
    return [(int(r[0]) // 1000, float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[7])) for r in rows]


def k_okx(sym, limit=300):
    d = get(f"https://www.okx.com/api/v5/market/candles?instId={sym}-USDT&bar=4H&limit={limit}")
    rows = d.get("data") or []
    out = [(int(r[0]) // 1000, float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[7])) for r in rows]
    return sorted(out)


def k_kucoin(sym, limit=1000):
    end = int(time.time())
    start = end - limit * 4 * 3600
    d = get(f"https://api.kucoin.com/api/v1/market/candles?type=4hour&symbol={sym}-USDT&startAt={start}&endAt={end}")
    rows = d.get("data") or []
    out = [(int(r[0]), float(r[1]), float(r[3]), float(r[4]), float(r[2]), float(r[6])) for r in rows]
    return sorted(out)


def k_gate(sym, limit=1000):
    rows = get(f"https://api.gateio.ws/api/v4/spot/candlesticks?currency_pair={sym}_USDT&interval=4h&limit={limit}")
    out = [(int(r[0]), float(r[5]), float(r[3]), float(r[4]), float(r[2]), float(r[1])) for r in rows]
    return sorted(out)


SOURCES = [("binance", k_binance), ("okx", k_okx), ("kucoin", k_kucoin), ("gate", k_gate)]
SRC_OK = {}


def candles(sym):
    for name, fn in SOURCES:
        if SRC_OK.get(name) is False:
            continue
        try:
            c = fn(sym)
            if len(c) >= 150:
                SRC_OK.setdefault(name, True)
                return name, c
        except Exception as e:  # noqa
            msg = str(e)
            if any(x in msg for x in ("451", "403", "Forbidden", "restricted")):
                SRC_OK[name] = False
                log(f"  źródło {name} niedostępne: {msg[:120]}")
    return None, None


# ---------------------------------------------------------------- wskaźniki
def ema(x, n):
    a = 2 / (n + 1)
    out = np.empty_like(x)
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up = np.where(d > 0, d, 0.0)
    dn = np.where(d < 0, -d, 0.0)
    au = ema(up, 2 * n - 1)
    ad = ema(dn, 2 * n - 1)
    rs = au / np.maximum(ad, 1e-12)
    return 100 - 100 / (1 + rs)


def roll(x, n, fn):
    out = np.full_like(x, np.nan)
    for i in range(n - 1, len(x)):
        out[i] = fn(x[i - n + 1:i + 1])
    return out


FEATS = ["trend20", "ema_spread", "slope50", "rsi", "mom24", "mom7d", "vol_flow", "range_pos", "btc24", "rel7d"]
LABELS = {
    "trend20": ("cena powyżej średniej 20 świec", "cena poniżej średniej 20 świec"),
    "ema_spread": ("krótki trend nad średnioterminowym", "krótki trend pod średnioterminowym"),
    "slope50": ("średnia 50 rośnie", "średnia 50 spada"),
    "rsi": ("RSI wskazuje przewagę kupujących", "RSI wskazuje przewagę sprzedających"),
    "mom24": ("dodatnie momentum 24h", "ujemne momentum 24h"),
    "mom7d": ("silny tydzień", "słaby tydzień"),
    "vol_flow": ("wolumen wspiera wzrosty", "wolumen wspiera spadki"),
    "range_pos": ("cena w górnej części zakresu", "cena w dolnej części zakresu"),
    "btc24": ("BTC wspiera rynek", "BTC ciąży rynkowi"),
    "rel7d": ("silniejszy od BTC w tym tygodniu", "słabszy od BTC w tym tygodniu"),
}


def features(c, btc_close_aligned):
    o, h, l, cl, qv = (c[:, i] for i in (1, 2, 3, 4, 5))
    n = len(cl)
    lr = np.diff(np.log(cl), prepend=np.log(cl[0]))
    vol = roll(lr, 42, np.std)
    vol = np.where(np.isnan(vol) | (vol <= 0), np.nanmedian(vol[vol > 0]) if np.any(vol > 0) else 0.02, vol)
    e20, e50 = ema(cl, 20), ema(cl, 50)
    F = np.zeros((n, len(FEATS)))
    F[:, 0] = np.log(cl / e20) / vol
    F[:, 1] = np.log(e20 / e50) / vol
    sl = np.zeros(n); sl[6:] = np.log(e50[6:] / e50[:-6])
    F[:, 2] = sl / vol
    F[:, 3] = (rsi(cl) - 50) / 25
    m24 = np.zeros(n); m24[H_BARS:] = np.log(cl[H_BARS:] / cl[:-H_BARS])
    F[:, 4] = m24 / (vol * math.sqrt(H_BARS))
    m7 = np.zeros(n); m7[42:] = np.log(cl[42:] / cl[:-42])
    F[:, 5] = m7 / (vol * math.sqrt(42))
    v6 = roll(qv, 6, np.mean); v60 = roll(qv, 60, np.mean)
    vr = np.log(np.maximum(v6, 1e-9) / np.maximum(v60, 1e-9))
    F[:, 6] = np.nan_to_num(vr) * np.sign(m24)
    hi20 = roll(h, 20, np.max); lo20 = roll(l, 20, np.min)
    F[:, 7] = np.nan_to_num((cl - lo20) / np.maximum(hi20 - lo20, 1e-12)) - 0.5
    b = btc_close_aligned
    b24 = np.zeros(n); b7 = np.zeros(n)
    ok = ~np.isnan(b)
    bb = np.where(ok, b, np.nan)
    b24[H_BARS:] = np.log(bb[H_BARS:] / bb[:-H_BARS])
    b7[42:] = np.log(bb[42:] / bb[:-42])
    F[:, 8] = np.nan_to_num(b24) / 0.02
    F[:, 9] = (m7 - np.nan_to_num(b7)) / (vol * math.sqrt(42))
    F = np.clip(np.nan_to_num(F), -4, 4)
    return F


# ---------------------------------------------------------------- model
def fit_logit(X, y, l2=2.0, iters=600, lr=0.5):
    mu = X.mean(0); sd = X.std(0) + 1e-9
    Z = (X - mu) / sd
    w = np.zeros(Z.shape[1]); b = 0.0
    m = len(y)
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(Z @ w + b)))
        g = Z.T @ (p - y) / m + l2 * w / m
        gb = np.mean(p - y)
        w -= lr * g; b -= lr * gb
    return {"mu": mu, "sd": sd, "w": w, "b": b}


def predict(model, X):
    Z = (X - model["mu"]) / model["sd"]
    return 1 / (1 + np.exp(-(Z @ model["w"] + model["b"]))), Z * model["w"]


# ---------------------------------------------------------------- historia
def load_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:  # noqa
        return default


def price_at(c, ts):
    """Cena zamknięcia świecy, której koniec jest najbliżej ts (po)."""
    ends = c[:, 0] + BARS_H * 3600
    idx = np.searchsorted(ends, ts)
    if idx >= len(c):
        return None
    return float(c[idx, 4])


def oidc_token():
    u = os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL")
    t = os.environ.get("ACTIONS_ID_TOKEN_REQUEST_TOKEN")
    if not u or not t:
        return None
    req = urllib.request.Request(u + "&audience=earned-arena", headers={"Authorization": "bearer " + t})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())["value"]


def worker_call(tok, path, body=None):
    req = urllib.request.Request(WORKER + path, data=body, method="POST" if body is not None else "GET",
                                 headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json", **UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode()


def main():
    now = datetime.now(timezone.utc)
    force = os.environ.get("FORCE") == "1"
    if now.hour % STEP_H > 1 and not force:
        log(f"Pomijam: {now:%H:%M} UTC to nie jest godzina aktualizacji")
        return
    os.makedirs(OUT_DIR, exist_ok=True)
    tok = oidc_token()
    if tok:
        hist = json.loads(worker_call(tok, "/arena/history"))
        if not hist:
            hist = load_json(HIST_FILE, [])
    else:
        hist = load_json(HIST_FILE, [])
    slot = now.replace(hour=now.hour - now.hour % STEP_H, minute=0, second=0, microsecond=0)
    slot_key = slot.astimezone(TZ).isoformat()
    if not force and any(e.get("t") == slot_key for e in hist):
        log("Ten slot jest już zrobiony")
        return

    log("Pobieram listę top altów…")
    coins = top_coins()
    log(f"  kandydatów: {len(coins)}")

    src, btc = candles("BTC")
    if btc is None:
        raise SystemExit("Brak danych BTC – przerywam")
    btc = np.array(btc, dtype=float)
    log(f"  BTC z {src}: {len(btc)} świec")
    btc_map = {int(t): cl for t, cl in zip(btc[:, 0], btc[:, 4])}

    data = []
    for cn in coins:
        if len(data) >= TOP_N:
            break
        s, c = candles(cn["sym"])
        if c is None:
            continue
        c = np.array(c, dtype=float)
        if np.any(c[:, 4] <= 0):
            continue
        lrr = np.diff(np.log(c[-540:, 4]))
        if np.std(lrr) < 0.003:
            log(f"  pomijam {cn['sym']}: stablecoin / brak zmienności")
            continue
        wd = ((c[-len(lrr):, 0] // 86400).astype(int) + 3) % 7
        we, wk = np.abs(lrr)[wd >= 5], np.abs(lrr)[wd < 5]
        if len(we) and wk.mean() > 0 and we.mean() / wk.mean() < 0.4:
            log(f"  pomijam {cn['sym']}: wygląda na tokenizowaną akcję")
            continue
        b = np.array([btc_map.get(int(t), np.nan) for t in c[:, 0]])
        F = features(c, b)
        data.append({**cn, "src": s, "c": c, "F": F})
        time.sleep(0.15)
    log(f"  coinów z danymi: {len(data)}  źródła: {SRC_OK}")
    if len(data) < 20:
        raise SystemExit("Za mało danych – przerywam bez nadpisywania")

    # --- trening (walk-forward: ostatnie 15% jako test poza próbą)
    WARM = 60
    Xtr, ytr, Xte, yte = [], [], [], []
    for d in data:
        c, F = d["c"], d["F"]
        n = len(c)
        last_train = n - 1 - H_BARS  # ostatnia świeca z znanym wynikiem (ostatnia świeca jest w trakcie)
        split = WARM + int((last_train - WARM) * 0.85)
        for t in range(WARM, last_train):
            y = 1.0 if c[t + H_BARS, 4] > c[t, 4] else 0.0
            (Xtr if t < split else Xte).append(F[t]); (ytr if t < split else yte).append(y)
    Xtr, ytr, Xte, yte = map(np.array, (Xtr, ytr, Xte, yte))
    m_bt = fit_logit(Xtr, ytr)
    pte, _ = predict(m_bt, Xte)
    bt_acc = float(np.mean((pte >= 0.5) == (yte == 1)))
    strong = np.abs(pte - 0.5) >= 0.07
    bt_acc_strong = float(np.mean((pte[strong] >= 0.5) == (yte[strong] == 1))) if strong.sum() > 50 else None
    model = fit_logit(np.vstack([Xtr, Xte]), np.concatenate([ytr, yte]))
    log(f"  test poza próbą: {bt_acc:.3f} (n={len(yte)}), silne: {bt_acc_strong}")

    # --- rozliczenie starych prognoz
    by_sym = {d["sym"]: d for d in data}
    now_ts = now.timestamp()
    for e in hist:
        if e.get("ok") is not None:
            continue
        age_h = (now_ts - e["ts"]) / 3600
        if age_h < HORIZON_H - 0.5:
            continue
        d = by_sym.get(e["s"])
        exitp = None
        if d is not None:
            if age_h <= HORIZON_H + 6:
                exitp = float(d["c"][-1, 4])
            else:
                exitp = price_at(d["c"], e["ts"] + HORIZON_H * 3600)
        if exitp is None:
            if age_h > 72:
                e["ok"] = "na"
            continue
        e["exit"] = exitp
        e["ret"] = round((exitp / e["px"] - 1) * 100, 3)
        e["ok"] = bool((exitp > e["px"]) == (e["d"] == "L"))

    # --- nowe prognozy (bez duplikatów przy ręcznym ponowieniu tego samego slotu)
    hist = [e for e in hist if e.get("t") != slot_key]
    out_coins = []
    for d in data:
        c, F = d["c"], d["F"]
        cur = c[-1, 0] + BARS_H * 3600 > now.timestamp()   # ostatnia świeca jeszcze trwa
        x = F[-2:-1] if cur else F[-1:]
        p, contrib = predict(model, x)
        p = float(p[0]); contrib = contrib[0]
        dirn = "L" if p >= 0.5 else "S"
        conf = abs(p - 0.5)
        strength = "silny" if conf >= 0.07 else ("umiarkowany" if conf >= 0.03 else "słaby")
        order = np.argsort(-np.abs(contrib))
        reasons = []
        for k in order:
            if len(reasons) >= 3:
                break
            v = contrib[k]
            if (v > 0) != (dirn == "L") or abs(v) < 0.02:
                continue
            z = (x[0, k] - model["mu"][k]) / model["sd"][k]
            txt = LABELS[FEATS[k]][0 if z > 0 else 1]
            if model["w"][k] < 0:
                txt += " – statystycznie często kończy się korektą" if z > 0 else " – statystycznie często kończy się odbiciem"
            reasons.append(txt)
        price = float(c[-1, 4])
        lows, highs = c[-19:-1, 3], c[-19:-1, 2]
        level = float(lows.min()) if dirn == "L" else float(highs.max())
        lr = np.diff(np.log(c[-43:, 4]))
        atr_pct = float(np.std(lr) * math.sqrt(H_BARS) * 100)
        ch24 = float((price / c[-1 - H_BARS, 4] - 1) * 100)
        ch7 = float((price / c[-1 - 42, 4] - 1) * 100)
        spark = [float(v) for v in c[-43:, 4]]
        hist.append({"ts": int(now_ts), "t": slot_key, "s": d["sym"], "p": round(p, 4), "d": dirn, "px": price})
        out_coins.append({"sym": d["sym"], "name": d["name"], "rank": d["rank"], "vol24": round(d["vol24"]),
                          "price": price, "ch24": round(ch24, 2), "ch7": round(ch7, 2),
                          "pl": round(p * 100, 1), "d": dirn, "str": strength, "level": level,
                          "range": round(atr_pct, 2), "why": reasons, "spark": spark, "src": d["src"]})

    # --- przycinanie historii (35 dni)
    cutoff = now_ts - 35 * 86400
    hist = [e for e in hist if e["ts"] >= cutoff]

    # --- statystyki
    def acc(rows):
        r = [e for e in rows if isinstance(e.get("ok"), bool)]
        if not r:
            return {"n": 0, "hits": 0, "acc": None}
        h = sum(1 for e in r if e["ok"])
        return {"n": len(r), "hits": h, "acc": round(100 * h / len(r), 1)}

    week = now_ts - 7 * 86400
    month = now_ts - 30 * 86400
    resolved = [e for e in hist if isinstance(e.get("ok"), bool)]
    stats = {"week": acc([e for e in resolved if e["ts"] >= week]),
             "month": acc([e for e in resolved if e["ts"] >= month]),
             "all": acc(resolved),
             "strong_week": acc([e for e in resolved if e["ts"] >= week and abs(e["p"] - 0.5) >= 0.07]),
             "backtest": round(bt_acc * 100, 1),
             "backtest_strong": round(bt_acc_strong * 100, 1) if bt_acc_strong else None,
             "backtest_n": int(len(yte)), "train_n": int(len(ytr) + len(yte))}
    days = {}
    for e in resolved:
        if e["ts"] < month:
            continue
        k = datetime.fromtimestamp(e["ts"], TZ).strftime("%Y-%m-%d")
        days.setdefault(k, []).append(e)
    stats["daily"] = [{"day": k, **acc(v)} for k, v in sorted(days.items())]

    for oc in out_coins:
        rows = [e for e in hist if e["s"] == oc["sym"] and e["ts"] >= week and e["t"] != slot_key]
        oc["week"] = acc(rows)
        oc["hist"] = [{"t": e["t"], "d": e["d"], "p": e["p"], "px": e["px"], "exit": e.get("exit"),
                       "ret": e.get("ret"), "ok": e.get("ok")} for e in sorted(rows, key=lambda r: -r["ts"])]

    nxt_dt = (slot + timedelta(hours=STEP_H)).astimezone(TZ)
    out = {"updated": now.isoformat(), "slot": slot_key, "next": nxt_dt.isoformat(), "step_h": STEP_H,
           "horizon_h": HORIZON_H, "stats": stats, "coins": out_coins,
           "longs": sum(1 for c in out_coins if c["d"] == "L"), "shorts": sum(1 for c in out_coins if c["d"] == "S")}
    data_txt = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    hist_txt = json.dumps(hist, separators=(",", ":"))
    with open(DATA_FILE, "w") as f:
        f.write(data_txt)
    with open(HIST_FILE, "w") as f:
        f.write(hist_txt)
    if tok:
        tok = oidc_token()
        worker_call(tok, "/arena/put?k=history", hist_txt.encode())
        worker_call(tok, "/arena/put?k=data", data_txt.encode())
        log("Wysłano do Workera (dane prywatne)")
    log(f"Gotowe: {len(out_coins)} coinów, long {out['longs']} / short {out['shorts']}, statystyki: {stats['week']}")


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""EarnEd Arena – model ilościowy dla top 100 altcoinów.

Uruchamiany przez GitHub Actions o 00:00, 08:00 i 16:00 (czas polski).
Tylko publiczne dane rynkowe. Wynik: arena/data.json + arena/history.json.
"""
import json, math, os, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import numpy as np

OUT_DIR = os.environ.get("ARENA_DIR", "arena")
DATA_FILE = os.path.join(OUT_DIR, "data.json")
HIST_FILE = os.path.join(OUT_DIR, "history.json")
TZ = ZoneInfo("Europe/Warsaw")
RUN_HOURS = {0, 8, 16}
HORIZON_H = 24          # prognoza na 24 godziny
BARS_H = 4              # świece 4h
H_BARS = HORIZON_H // BARS_H
TOP_N = 100
UA = {"User-Agent": "EarnEd-Arena/1.0"}

STABLE = {"USDT", "USDC", "DAI", "FDUSD", "TUSD", "USDE", "USDS", "PYUSD", "USD1", "BUSD", "USDD",
          "FRAX", "EURC", "EURT", "USDP", "GUSD", "LUSD", "CRVUSD", "GHO", "USDB", "USDX", "USDY",
          "RLUSD", "USDF", "USDTB", "BFUSD", "USD0", "SUSDE", "SUSDS", "SDAI", "USDG", "USDO", "AUSD",
          "XAUT", "PAXG", "BUIDL", "USYC", "OUSG", "USTB", "FDIT", "SYRUPUSDC", "USDA", "DOLA", "EUSD"}
SKIP = {"BTC", "WBTC", "WETH", "STETH", "WSTETH", "WEETH", "CBBTC", "RETH", "WBETH", "BTCB", "LBTC",
        "SOLVBTC", "METH", "EZETH", "JITOSOL", "MSOL", "BNSOL", "CBETH", "RSETH", "OSETH", "TBTC",
        "WBT", "BSC-USD", "CLBTC", "LSETH", "SAVAX", "STHYPE", "KHYPE", "JUPSOL", "SWETH", "PUFETH",
        "UNIBTC", "PUMPBTC", "ENZOBTC", "FBTC", "XSOLVBTC", "BBTC", "WHYPE", "WBNB", "WAVAX", "WMATIC",
        "WTRX", "WSOL", "STKAAVE", "EETH", "LEO", "OKB", "CRO", "GT", "KCS", "BGB", "HTX", "MX", "WHITEBTC"}
SKIP_WORDS = ("wrapped", "staked", "bridged", "liquid staking", "restaked", "tokenized", "usd ", " usd")


def log(*a):
    print(*a, flush=True)


def get(url, tries=3, timeout=20):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except Exception as e:  # noqa
            last = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"{url} -> {last}")


# ---------------------------------------------------------------- dane
NAMES = {"ETH": "Ethereum", "XRP": "XRP", "BNB": "BNB", "SOL": "Solana", "DOGE": "Dogecoin", "ADA": "Cardano",
         "TRX": "TRON", "LINK": "Chainlink", "AVAX": "Avalanche", "SUI": "Sui", "XLM": "Stellar", "TON": "Toncoin",
         "HBAR": "Hedera", "SHIB": "Shiba Inu", "DOT": "Polkadot", "LTC": "Litecoin", "BCH": "Bitcoin Cash",
         "UNI": "Uniswap", "PEPE": "Pepe", "NEAR": "NEAR", "APT": "Aptos", "AAVE": "Aave", "ICP": "Internet Computer",
         "ETC": "Ethereum Classic", "POL": "Polygon", "RENDER": "Render", "FET": "Artificial Superintelligence",
         "ARB": "Arbitrum", "OP": "Optimism", "ATOM": "Cosmos", "FIL": "Filecoin", "INJ": "Injective", "TIA": "Celestia",
         "SEI": "Sei", "WLD": "Worldcoin", "ENA": "Ethena", "ONDO": "Ondo", "TAO": "Bittensor", "HYPE": "Hyperliquid",
         "JUP": "Jupiter", "BONK": "Bonk", "WIF": "dogwifhat", "FLOKI": "Floki", "TRUMP": "Official Trump",
         "ALGO": "Algorand", "VET": "VeChain", "XMR": "Monero", "STX": "Stacks", "IMX": "Immutable", "GRT": "The Graph",
         "LDO": "Lido DAO", "CRV": "Curve", "MKR": "Maker", "SAND": "The Sandbox", "MANA": "Decentraland",
         "AXS": "Axie Infinity", "GALA": "Gala", "PENDLE": "Pendle", "JTO": "Jito", "PYTH": "Pyth Network",
         "ZEC": "Zcash", "DASH": "Dash", "EGLD": "MultiversX", "THETA": "Theta", "KAS": "Kaspa", "VIRTUAL": "Virtuals",
         "S": "Sonic", "PENGU": "Pudgy Penguins", "EIGEN": "EigenLayer", "STRK": "Starknet", "ZK": "ZKsync",
         "BERA": "Berachain", "KAITO": "Kaito", "RAY": "Raydium", "CAKE": "PancakeSwap", "XTZ": "Tezos", "EOS": "EOS",
         "IOTA": "IOTA", "NEO": "NEO", "QNT": "Quant", "RUNE": "THORChain", "CFX": "Conflux", "ORDI": "ORDI",
         "1000SATS": "SATS", "NOT": "Notcoin", "PNUT": "Peanut", "MOVE": "Movement", "ME": "Magic Eden",
         "ENS": "ENS", "COMP": "Compound", "SNX": "Synthetix", "DYDX": "dYdX", "GMX": "GMX", "APE": "ApeCoin",
         "CHZ": "Chiliz", "FLOW": "Flow", "MINA": "Mina", "KAVA": "Kava", "ROSE": "Oasis", "ZRO": "LayerZero",
         "W": "Wormhole", "ETHFI": "ether.fi", "AR": "Arweave", "AERO": "Aerodrome", "MORPHO": "Morpho",
         "PUMP": "Pump.fun", "WLFI": "World Liberty Financial", "XPL": "Plasma", "ASTER": "Aster", "LINEA": "Linea"}
BAD_SUFFIX = ("UP", "DOWN", "BULL", "BEAR")
STOCKS = {"MSTR", "CRCL", "NVDA", "MU", "QQQ", "GOOGL", "GOOG", "SOXL", "SOXS", "KORU", "EWY", "SKHY", "SNDK", "SNXX",
          "TSLA", "AAPL", "AMZN", "META", "MSFT", "COIN", "HOOD", "SPY", "PLTR", "AMD", "NFLX", "SPCX", "TQQQ", "SQQQ",
          "AVGO", "ORCL", "INTC", "TSM", "BABA", "GME", "AMC", "IBIT", "GLD", "SLV", "UVXY", "ARKK", "SMCI", "RDDT"}


def top_coins():
    """Top altcoiny wg obrotu 24h na Binance (publiczne dane), bez stablecoinów i tokenów opakowanych."""
    info = get("https://data-api.binance.vision/api/v3/exchangeInfo?permissions=SPOT")
    trading = {s["symbol"] for s in info.get("symbols", []) if s.get("status") == "TRADING"
               and s.get("quoteAsset") == "USDT"}
    rows = get("https://data-api.binance.vision/api/v3/ticker/24hr")
    coins = []
    for r in rows:
        sym = r["symbol"]
        if sym not in trading or not sym.endswith("USDT"):
            continue
        base = sym[:-4]
        if base in STABLE or base in SKIP or base.endswith(BAD_SUFFIX) or "USD" in base or "EUR" in base:
            continue
        if base.endswith("B") and (base[:-1] in STOCKS or base in STOCKS):
            continue
        qv = float(r.get("quoteVolume") or 0)
        if qv <= 0:
            continue
        coins.append({"sym": base, "name": NAMES.get(base, base), "vol24": qv})
    coins.sort(key=lambda c: -c["vol24"])
    for i, c in enumerate(coins, 1):
        c["rank"] = i
    return coins[:160]


def k_binance(sym, limit=1000):
    rows = get(f"https://data-api.binance.vision/api/v3/klines?symbol={sym}USDT&interval=4h&limit={limit}")
    return [(int(r[0]) // 1000, float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[7])) for r in rows]


def k_okx(sym, limit=300):
    d = get(f"https://www.okx.com/api/v5/market/candles?instId={sym}-USDT&bar=4H&limit={limit}")
    rows = d.get("data") or []
    out = [(int(r[0]) // 1000, float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[7])) for r in rows]
    return sorted(out)


def k_kucoin(sym, limit=1000):
    end = int(time.time())
    start = end - limit * 4 * 3600
    d = get(f"https://api.kucoin.com/api/v1/market/candles?type=4hour&symbol={sym}-USDT&startAt={start}&endAt={end}")
    rows = d.get("data") or []
    out = [(int(r[0]), float(r[1]), float(r[3]), float(r[4]), float(r[2]), float(r[6])) for r in rows]
    return sorted(out)


def k_gate(sym, limit=1000):
    rows = get(f"https://api.gateio.ws/api/v4/spot/candlesticks?currency_pair={sym}_USDT&interval=4h&limit={limit}")
    out = [(int(r[0]), float(r[5]), float(r[3]), float(r[4]), float(r[2]), float(r[1])) for r in rows]
    return sorted(out)


SOURCES = [("binance", k_binance), ("okx", k_okx), ("kucoin", k_kucoin), ("gate", k_gate)]
SRC_OK = {}


def candles(sym):
    for name, fn in SOURCES:
        if SRC_OK.get(name) is False:
            continue
        try:
            c = fn(sym)
            if len(c) >= 150:
                SRC_OK.setdefault(name, True)
                return name, c
        except Exception as e:  # noqa
            msg = str(e)
            if any(x in msg for x in ("451", "403", "Forbidden", "restricted")):
                SRC_OK[name] = False
                log(f"  źródło {name} niedostępne: {msg[:120]}")
    return None, None


# ---------------------------------------------------------------- wskaźniki
def ema(x, n):
    a = 2 / (n + 1)
    out = np.empty_like(x)
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up = np.where(d > 0, d, 0.0)
    dn = np.where(d < 0, -d, 0.0)
    au = ema(up, 2 * n - 1)
    ad = ema(dn, 2 * n - 1)
    rs = au / np.maximum(ad, 1e-12)
    return 100 - 100 / (1 + rs)


def roll(x, n, fn):
    out = np.full_like(x, np.nan)
    for i in range(n - 1, len(x)):
        out[i] = fn(x[i - n + 1:i + 1])
    return out


FEATS = ["trend20", "ema_spread", "slope50", "rsi", "mom24", "mom7d", "vol_flow", "range_pos", "btc24", "rel7d"]
LABELS = {
    "trend20": ("cena powyżej średniej 20 świec", "cena poniżej średniej 20 świec"),
    "ema_spread": ("krótki trend nad średnioterminowym", "krótki trend pod średnioterminowym"),
    "slope50": ("średnia 50 rośnie", "średnia 50 spada"),
    "rsi": ("RSI wskazuje przewagę kupujących", "RSI wskazuje przewagę sprzedających"),
    "mom24": ("dodatnie momentum 24h", "ujemne momentum 24h"),
    "mom7d": ("silny tydzień", "słaby tydzień"),
    "vol_flow": ("wolumen wspiera wzrosty", "wolumen wspiera spadki"),
    "range_pos": ("cena w górnej części zakresu", "cena w dolnej części zakresu"),
    "btc24": ("BTC wspiera rynek", "BTC ciąży rynkowi"),
    "rel7d": ("silniejszy od BTC w tym tygodniu", "słabszy od BTC w tym tygodniu"),
}


def features(c, btc_close_aligned):
    o, h, l, cl, qv = (c[:, i] for i in (1, 2, 3, 4, 5))
    n = len(cl)
    lr = np.diff(np.log(cl), prepend=np.log(cl[0]))
    vol = roll(lr, 42, np.std)
    vol = np.where(np.isnan(vol) | (vol <= 0), np.nanmedian(vol[vol > 0]) if np.any(vol > 0) else 0.02, vol)
    e20, e50 = ema(cl, 20), ema(cl, 50)
    F = np.zeros((n, len(FEATS)))
    F[:, 0] = np.log(cl / e20) / vol
    F[:, 1] = np.log(e20 / e50) / vol
    sl = np.zeros(n); sl[6:] = np.log(e50[6:] / e50[:-6])
    F[:, 2] = sl / vol
    F[:, 3] = (rsi(cl) - 50) / 25
    m24 = np.zeros(n); m24[H_BARS:] = np.log(cl[H_BARS:] / cl[:-H_BARS])
    F[:, 4] = m24 / (vol * math.sqrt(H_BARS))
    m7 = np.zeros(n); m7[42:] = np.log(cl[42:] / cl[:-42])
    F[:, 5] = m7 / (vol * math.sqrt(42))
    v6 = roll(qv, 6, np.mean); v60 = roll(qv, 60, np.mean)
    vr = np.log(np.maximum(v6, 1e-9) / np.maximum(v60, 1e-9))
    F[:, 6] = np.nan_to_num(vr) * np.sign(m24)
    hi20 = roll(h, 20, np.max); lo20 = roll(l, 20, np.min)
    F[:, 7] = np.nan_to_num((cl - lo20) / np.maximum(hi20 - lo20, 1e-12)) - 0.5
    b = btc_close_aligned
    b24 = np.zeros(n); b7 = np.zeros(n)
    ok = ~np.isnan(b)
    bb = np.where(ok, b, np.nan)
    b24[H_BARS:] = np.log(bb[H_BARS:] / bb[:-H_BARS])
    b7[42:] = np.log(bb[42:] / bb[:-42])
    F[:, 8] = np.nan_to_num(b24) / 0.02
    F[:, 9] = (m7 - np.nan_to_num(b7)) / (vol * math.sqrt(42))
    F = np.clip(np.nan_to_num(F), -4, 4)
    return F


# ---------------------------------------------------------------- model
def fit_logit(X, y, l2=2.0, iters=600, lr=0.5):
    mu = X.mean(0); sd = X.std(0) + 1e-9
    Z = (X - mu) / sd
    w = np.zeros(Z.shape[1]); b = 0.0
    m = len(y)
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(Z @ w + b)))
        g = Z.T @ (p - y) / m + l2 * w / m
        gb = np.mean(p - y)
        w -= lr * g; b -= lr * gb
    return {"mu": mu, "sd": sd, "w": w, "b": b}


def predict(model, X):
    Z = (X - model["mu"]) / model["sd"]
    return 1 / (1 + np.exp(-(Z @ model["w"] + model["b"]))), Z * model["w"]


# ---------------------------------------------------------------- historia
def load_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:  # noqa
        return default


def price_at(c, ts):
    """Cena zamknięcia świecy, której koniec jest najbliżej ts (po)."""
    ends = c[:, 0] + BARS_H * 3600
    idx = np.searchsorted(ends, ts)
    if idx >= len(c):
        return None
    return float(c[idx, 4])


def main():
    now = datetime.now(timezone.utc)
    local = now.astimezone(TZ)
    force = os.environ.get("FORCE") == "1"
    if local.hour in RUN_HOURS:
        base_h = local.hour
    elif (local.hour - 1) % 24 in RUN_HOURS:
        base_h = (local.hour - 1) % 24   # opóźniony start GitHub Actions
    elif force:
        base_h = max([h for h in RUN_HOURS if h <= local.hour] or [0])
    else:
        log(f"Pomijam: {local:%H:%M} czasu polskiego nie jest godziną aktualizacji")
        return
    os.makedirs(OUT_DIR, exist_ok=True)
    hist = load_json(HIST_FILE, [])
    prev = load_json(DATA_FILE, {})
    slot = local.replace(hour=base_h, minute=0, second=0, microsecond=0)
    slot_key = slot.isoformat()
    if not force and prev.get("slot") == slot_key:
        log("Ten slot jest już zrobiony")
        return

    log("Pobieram listę top altów…")
    coins = top_coins()
    log(f"  kandydatów: {len(coins)}")

    src, btc = candles("BTC")
    if btc is None:
        raise SystemExit("Brak danych BTC – przerywam")
    btc = np.array(btc, dtype=float)
    log(f"  BTC z {src}: {len(btc)} świec")
    btc_map = {int(t): cl for t, cl in zip(btc[:, 0], btc[:, 4])}

    data = []
    for cn in coins:
        if len(data) >= TOP_N:
            break
        s, c = candles(cn["sym"])
        if c is None:
            continue
        c = np.array(c, dtype=float)
        if np.any(c[:, 4] <= 0):
            continue
        lrr = np.diff(np.log(c[-540:, 4]))
        if np.std(lrr) < 0.003:
            log(f"  pomijam {cn['sym']}: stablecoin / brak zmienności")
            continue
        wd = ((c[-len(lrr):, 0] // 86400).astype(int) + 3) % 7
        we, wk = np.abs(lrr)[wd >= 5], np.abs(lrr)[wd < 5]
        if len(we) and wk.mean() > 0 and we.mean() / wk.mean() < 0.4:
            log(f"  pomijam {cn['sym']}: wygląda na tokenizowaną akcję")
            continue
        b = np.array([btc_map.get(int(t), np.nan) for t in c[:, 0]])
        F = features(c, b)
        data.append({**cn, "src": s, "c": c, "F": F})
        time.sleep(0.15)
    log(f"  coinów z danymi: {len(data)}  źródła: {SRC_OK}")
    if len(data) < 20:
        raise SystemExit("Za mało danych – przerywam bez nadpisywania")

    # --- trening (walk-forward: ostatnie 15% jako test poza próbą)
    WARM = 60
    Xtr, ytr, Xte, yte = [], [], [], []
    for d in data:
        c, F = d["c"], d["F"]
        n = len(c)
        last_train = n - 1 - H_BARS  # ostatnia świeca z znanym wynikiem (ostatnia świeca jest w trakcie)
        split = WARM + int((last_train - WARM) * 0.85)
        for t in range(WARM, last_train):
            y = 1.0 if c[t + H_BARS, 4] > c[t, 4] else 0.0
            (Xtr if t < split else Xte).append(F[t]); (ytr if t < split else yte).append(y)
    Xtr, ytr, Xte, yte = map(np.array, (Xtr, ytr, Xte, yte))
    m_bt = fit_logit(Xtr, ytr)
    pte, _ = predict(m_bt, Xte)
    bt_acc = float(np.mean((pte >= 0.5) == (yte == 1)))
    strong = np.abs(pte - 0.5) >= 0.07
    bt_acc_strong = float(np.mean((pte[strong] >= 0.5) == (yte[strong] == 1))) if strong.sum() > 50 else None
    model = fit_logit(np.vstack([Xtr, Xte]), np.concatenate([ytr, yte]))
    log(f"  test poza próbą: {bt_acc:.3f} (n={len(yte)}), silne: {bt_acc_strong}")

    # --- rozliczenie starych prognoz
    by_sym = {d["sym"]: d for d in data}
    now_ts = now.timestamp()
    for e in hist:
        if e.get("ok") is not None:
            continue
        age_h = (now_ts - e["ts"]) / 3600
        if age_h < HORIZON_H - 0.5:
            continue
        d = by_sym.get(e["s"])
        exitp = None
        if d is not None:
            if age_h <= HORIZON_H + 6:
                exitp = float(d["c"][-1, 4])
            else:
                exitp = price_at(d["c"], e["ts"] + HORIZON_H * 3600)
        if exitp is None:
            if age_h > 72:
                e["ok"] = "na"
            continue
        e["exit"] = exitp
        e["ret"] = round((exitp / e["px"] - 1) * 100, 3)
        e["ok"] = bool((exitp > e["px"]) == (e["d"] == "L"))

    # --- nowe prognozy (bez duplikatów przy ręcznym ponowieniu tego samego slotu)
    hist = [e for e in hist if e.get("t") != slot_key]
    out_coins = []
    for d in data:
        c, F = d["c"], d["F"]
        x = F[-1:]
        p, contrib = predict(model, x)
        p = float(p[0]); contrib = contrib[0]
        dirn = "L" if p >= 0.5 else "S"
        conf = abs(p - 0.5)
        strength = "silny" if conf >= 0.07 else ("umiarkowany" if conf >= 0.03 else "słaby")
        order = np.argsort(-np.abs(contrib))
        reasons = []
        for k in order:
            if len(reasons) >= 3:
                break
            v = contrib[k]
            if (v > 0) != (dirn == "L") or abs(v) < 0.02:
                continue
            z = (x[0, k] - model["mu"][k]) / model["sd"][k]
            txt = LABELS[FEATS[k]][0 if z > 0 else 1]
            if model["w"][k] < 0:
                txt += " – statystycznie często kończy się korektą" if z > 0 else " – statystycznie często kończy się odbiciem"
            reasons.append(txt)
        price = float(c[-1, 4])
        lows, highs = c[-19:-1, 3], c[-19:-1, 2]
        level = float(lows.min()) if dirn == "L" else float(highs.max())
        lr = np.diff(np.log(c[-43:, 4]))
        atr_pct = float(np.std(lr) * math.sqrt(H_BARS) * 100)
        ch24 = float((price / c[-1 - H_BARS, 4] - 1) * 100)
        ch7 = float((price / c[-1 - 42, 4] - 1) * 100)
        spark = [float(v) for v in c[-43:, 4]]
        hist.append({"ts": int(now_ts), "t": slot_key, "s": d["sym"], "p": round(p, 4), "d": dirn, "px": price})
        out_coins.append({"sym": d["sym"], "name": d["name"], "rank": d["rank"], "vol24": round(d["vol24"]),
                          "price": price, "ch24": round(ch24, 2), "ch7": round(ch7, 2),
                          "pl": round(p * 100, 1), "d": dirn, "str": strength, "level": level,
                          "range": round(atr_pct, 2), "why": reasons, "spark": spark, "src": d["src"]})

    # --- przycinanie historii (60 dni)
    cutoff = now_ts - 60 * 86400
    hist = [e for e in hist if e["ts"] >= cutoff]

    # --- statystyki
    def acc(rows):
        r = [e for e in rows if isinstance(e.get("ok"), bool)]
        if not r:
            return {"n": 0, "hits": 0, "acc": None}
        h = sum(1 for e in r if e["ok"])
        return {"n": len(r), "hits": h, "acc": round(100 * h / len(r), 1)}

    week = now_ts - 7 * 86400
    month = now_ts - 30 * 86400
    resolved = [e for e in hist if isinstance(e.get("ok"), bool)]
    stats = {"week": acc([e for e in resolved if e["ts"] >= week]),
             "month": acc([e for e in resolved if e["ts"] >= month]),
             "all": acc(resolved),
             "strong_week": acc([e for e in resolved if e["ts"] >= week and abs(e["p"] - 0.5) >= 0.07]),
             "backtest": round(bt_acc * 100, 1),
             "backtest_strong": round(bt_acc_strong * 100, 1) if bt_acc_strong else None,
             "backtest_n": int(len(yte)), "train_n": int(len(ytr) + len(yte))}
    days = {}
    for e in resolved:
        if e["ts"] < month:
            continue
        k = datetime.fromtimestamp(e["ts"], TZ).strftime("%Y-%m-%d")
        days.setdefault(k, []).append(e)
    stats["daily"] = [{"day": k, **acc(v)} for k, v in sorted(days.items())]

    for oc in out_coins:
        rows = [e for e in hist if e["s"] == oc["sym"] and e["ts"] >= week and e["t"] != slot_key]
        oc["week"] = acc(rows)
        oc["hist"] = [{"t": e["t"], "d": e["d"], "p": e["p"], "px": e["px"], "exit": e.get("exit"),
                       "ret": e.get("ret"), "ok": e.get("ok")} for e in sorted(rows, key=lambda r: -r["ts"])]

    nxt = min((h for h in sorted(RUN_HOURS) if h > base_h), default=None)
    nxt_dt = (slot.replace(hour=nxt) if nxt is not None else (slot + timedelta(days=1)).replace(hour=0))
    out = {"updated": now.isoformat(), "slot": slot_key, "next": nxt_dt.isoformat(),
           "horizon_h": HORIZON_H, "stats": stats, "coins": out_coins,
           "longs": sum(1 for c in out_coins if c["d"] == "L"), "shorts": sum(1 for c in out_coins if c["d"] == "S")}
    with open(DATA_FILE, "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    with open(HIST_FILE, "w") as f:
        json.dump(hist, f, separators=(",", ":"))
    log(f"Gotowe: {len(out_coins)} coinów, long {out['longs']} / short {out['shorts']}, statystyki: {stats['week']}")


if __name__ == "__main__":
    main()
