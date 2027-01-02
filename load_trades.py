"""
load_trades.py
--------------
Turns a trade history file into a list of daily net P/L values.

Reads:
  - MT5 history report as saved by the platform (.xlsx or .html) or turned into CSV
  - MT4 account history report (.htm / .html) or turned into CSV
  - any CSV with a profit column: comma, semicolon or tab, 1,234.56 or 1.234,56

What it does with it:
  - Profit is taken after commission, swap and fees when those columns exist.
  - Deposits, withdrawals and cancelled orders are not trades. The first deposits
    are used as the account's starting balance.
  - Only the date, type and money columns are read. Names and account numbers in
    the file are never looked at, and the file is not saved.
  - If the file cannot be read, it says so instead of guessing. If the report states a
    total that is not ours, it stops.
"""

from __future__ import annotations
import csv
import io
import re
from collections import defaultdict
from datetime import datetime
from html.parser import HTMLParser

import bets

PROFIT = ["net profit", "net p&l", "net p/l", "net pnl", "netprofit", "net_profit",
          "profit", "p/l", "p&l", "pnl", "pl", "realized pnl", "realized p&l",
          "realised pnl", "profit/loss", "profit & loss", "gain", "result", "net"]
CLOSE = ["close time", "close_time", "closetime", "close date", "closing time", "exit time",
         "exit date", "closed", "closed at", "date closed", "time", "date", "datetime",
         "trade date", "day", "open time", "entry time"]
COSTS = ["commission", "commissions", "swap", "fee", "fees", "taxes"]
TYPE = ["type", "side", "direction", "action"]
NOT_TRADES = {"balance", "credit", "deposit", "withdrawal", "correction", "bonus", "charge",
              "commission", "interest", "dividend", "buy limit", "sell limit", "buy stop",
              "sell stop", "buy stop limit", "sell stop limit"}
OPEN = ["open time", "opening time", "entry time", "entry date", "open date", "opened"]
SYMBOL = ["symbol", "item", "instrument", "pair", "market"]
SIZE = ["volume", "size", "lots", "lot", "qty", "quantity"]
PRICE = ["open price", "entry price", "price"]
MAX_BYTES = 25_000_000


class TradeParseError(Exception):
    """Raised when a file cannot be parsed. Message is user-safe."""


UNREADABLE = ("We could not read this file. Upload the history report from MT4 or MT5 "
              "(XLSX or HTML), or a CSV with one row per trade.")


# ------------------------------------------------------------------ file -> rows
class _Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows, self._row, self._cell, self._span, self._hidden = [], None, None, 1, False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self._close_row()
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._close_cell()
            self._cell = []
            a = dict(attrs)
            # MT5 writes a hidden comment cell into every trade row. Counting it would
            # move the money columns: a price would be read as the profit.
            self._hidden = ("hidden" in (a.get("class") or "").lower().split() or "hidden" in a
                            or "display:none" in (a.get("style") or "").replace(" ", "").lower())
            try:
                self._span = max(1, min(40, int(a.get("colspan") or 1)))
            except ValueError:
                self._span = 1

    def handle_endtag(self, tag):
        if tag in ("td", "th"):
            self._close_cell()
        elif tag in ("tr", "table"):
            self._close_row()

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)

    def _close_cell(self):
        if self._cell is not None:
            # keep the text in the last spanned column, where MT5 puts money values
            if not self._hidden:
                self._row += [""] * (self._span - 1) + ["".join(self._cell).strip()]
            self._cell = None

    def _close_row(self):
        self._close_cell()
        if self._row:
            self.rows.append(self._row)
        self._row = None


def _decode(data: bytes) -> str:
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")
    if data[1:2] == b"\x00":
        return data.decode("utf-16-le", errors="replace")
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1")


def _rows(data: bytes) -> list[list[str]]:
    if data[:2] == b"PK":
        try:
            from openpyxl import load_workbook
            ws = load_workbook(io.BytesIO(data), read_only=True, data_only=True).worksheets[0]
            out = []
            for r in ws.iter_rows(values_only=True):
                out.append([c.isoformat(sep=" ") if isinstance(c, datetime)
                            else "" if c is None else str(c) for c in r])
            return out
        except Exception:
            raise TradeParseError(UNREADABLE)
    text = _decode(data)
    head = text[:4000].lower()
    if "<html" in head or "<table" in head or "<!doctype" in head:
        p = _Tables()
        p.feed(text)
        p.close()
        return p.rows
    lines = [ln for ln in text.splitlines() if ln.strip()][:60]
    if not lines:
        raise TradeParseError("This file is empty.")
    sep = max(",;\t|", key=lambda s: sorted(ln.count(s) for ln in lines)[len(lines) // 2]
              + 0.01 * max(ln.count(s) for ln in lines))
    return [r for r in csv.reader(io.StringIO(text), delimiter=sep)]


# -------------------------------------------------------------------- cell values
def _norm(cell: str) -> str:
    return re.sub(r"\s+", " ", str(cell).replace("\xa0", " ")).strip().strip(":").lower()


def _find(header: list[str], names: list[str]) -> int | None:
    for n in names:
        hits = [i for i, h in enumerate(header) if h == n]
        if hits:
            return hits[-1]          # MT reports repeat "Time": the last one is the close
    for n in ("profit", "p&l", "pnl", "p/l") if names is PROFIT else ():
        for i, h in enumerate(header):   # "Profit (USD)", "Realized PnL $"
            if n in h and "take" not in h and "factor" not in h:
                return i
    return None


def _decimal_comma(cells: list[str]) -> bool:
    comma = sum(bool(re.search(r",\d{1,2}$", c)) for c in cells)
    point = sum(bool(re.search(r"\.\d{1,2}$", c)) for c in cells)
    return comma > point


def _number(cell: str, comma: bool) -> float | None:
    s = re.sub(r"[\s\xa0'’$€£]", "", str(cell)).replace("−", "-")
    if s.startswith("(") and s.endswith(")"):
        s = "-" + s[1:-1]
    s = s.replace(".", "").replace(",", ".") if comma else s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None


def _day(cell: str, day_first: bool):
    s = str(cell).strip().replace("T", " ")
    m = re.match(r"(\d{4})[./-](\d{1,2})[./-](\d{1,2})", s)
    if m:
        y, a, b = map(int, m.groups())
    else:
        m = re.match(r"(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})", s)
        if m:
            p, q, y = map(int, m.groups())
            y += 2000 if y < 100 else 0
            a, b = (q, p) if day_first else (p, q)
        else:
            for fmt in ("%b %d, %Y", "%d %b %Y", "%B %d, %Y"):
                try:
                    return datetime.strptime(" ".join(s.split()[:3]), fmt).date()
                except ValueError:
                    continue
            return None
    try:
        return datetime(y, a, b).date()
    except ValueError:
        return None


def _moment(cell: str, day_first: bool):
    day = _day(cell, day_first)
    m = re.search(r"\b(\d{1,2}):(\d{2})(?::(\d{2}))?", str(cell))
    if day is None or not m or int(m.group(1)) > 23:
        return None
    return datetime(day.year, day.month, day.day, int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))


def _first(header: list[str], names: list[str], only_if_repeated: str = "") -> int | None:
    """The opening side of a trade: where a report repeats "Time" and "Price", the first one."""
    for n in names:
        if n in header:
            return header.index(n)
    return header.index(only_if_repeated) if only_if_repeated and header.count(only_if_repeated) == 2 else None


# ------------------------------------------------------------------------ parsing
def _mt5_positions(norm):
    """MT5 writes its report in the platform's language, but the Positions table always
    has the same shape: ... Type, Volume, Price, S / L, T / P, Time, Price, Commission,
    Swap, Profit. Give those columns the English names the reader knows."""
    if "s / l" not in norm or "t / p" not in norm or _find(norm, PROFIT) is not None:
        return norm
    sl, tp = norm.index("s / l"), norm.index("t / p")
    after = [i for i in range(tp + 1, len(norm)) if norm[i]]
    if tp != sl + 1 or sl < 3 or len(after) != 5:        # Orders and Open Positions differ
        return norm
    out = list(norm)
    out[sl - 3] = "type"
    if sl == 6:                                          # Time, Position, Symbol, Type, Volume, Price
        out[0], out[2], out[4], out[5] = "time", "symbol", "volume", "price"
    for i, name in zip(after, ("time", "price", "commission", "swap", "profit")):
        out[i] = name
    return out


def _tables(rows):
    """Yield (header, body) for every table in the file that has a profit column."""
    current = None
    for raw in rows:
        norm = _mt5_positions([_norm(c) for c in raw])
        filled = [c for c in norm if c]
        is_header = (_find(norm, PROFIT) is not None and len(filled) >= 1
                     and not any(re.fullmatch(r"[-(]?\d[\d\s.,]*\)?", c) for c in filled))
        if is_header:
            if current:
                yield current
            current = (norm, [])
        elif current is not None:
            if len(filled) <= 1 and len(current[0]) > 2:     # section title or gap
                if current[1]:
                    yield current
                    current = None
                continue
            current[1].append([str(c) for c in raw])
    if current:
        yield current


def _read_table(header, body):
    pc, dc, tc = _find(header, PROFIT), _find(header, CLOSE), _find(header, TYPE)
    net = header[pc].startswith("net")
    costs = [] if net else [i for i, h in enumerate(header) if h in COSTS]

    def cell(r, i):
        return r[i].strip() if i is not None and i < len(r) else ""

    comma = _decimal_comma([cell(r, pc) for r in body])
    first = [re.match(r"(\d{1,2})[./-](\d{1,2})[./-]\d{2,4}", cell(r, dc)) for r in body]
    day_first = any(m and int(m.group(1)) > 12 for m in first)
    unclear = (any(first) and not day_first
               and not any(m and int(m.group(2)) > 12 for m in first))

    # A cost column with only positive numbers lists what was paid.
    sign = {}
    for i in costs:
        v = [_number(cell(r, i), comma) or 0.0 for r in body]
        sign[i] = -1.0 if any(x > 0 for x in v) and not any(x < 0 for x in v) \
            and header[i] != "swap" else 1.0

    at = {"open": _first(header, OPEN, "time"), "symbol": _first(header, SYMBOL),
          "size": _first(header, SIZE), "price": _first(header, PRICE)}

    def leg(r):
        """When, what and how big, if the file says all of it. Only used to see trades that
        were open together, never for the money."""
        if None in at.values() or dc is None or tc is None or at["open"] == dc:
            return None
        a, b = _moment(cell(r, at["open"]), day_first), _moment(cell(r, dc), day_first)
        side = {"b": "buy", "l": "buy", "s": "sell"}.get(_norm(cell(r, tc))[:1])
        size, price = (_number(cell(r, at[k]), comma) for k in ("size", "price"))
        if not (a and b and side and size and price and cell(r, at["symbol"])) or b < a or size < 0:
            return None
        return a, b, cell(r, at["symbol"]).upper(), side, size, price

    way = header.index("direction") if "direction" in header and "deal" in header else None
    trades, deposits, taken, legs, opening = [], [], [], [], 0.0
    for r in body:
        x = _number(cell(r, pc), comma)
        if x is None:
            continue
        kind = _norm(cell(r, tc)) if tc is not None else ""
        day = _day(cell(r, dc), day_first) if dc is not None else None
        if kind in NOT_TRADES:
            # MT4 and signal pages date a deposit in the opening column and leave the closing one empty.
            day = day or (_day(cell(r, at["open"]), day_first) if at["open"] is not None else None)
            if kind in ("balance", "deposit") and x > 0:
                deposits.append((day, x))
            elif kind == "withdrawal" or kind == "balance" and x < 0:
                taken.append((day, abs(x)))
            continue
        cost = sum(sign[i] * (_number(cell(r, i), comma) or 0.0) for i in costs)
        if way is not None and _norm(cell(r, way)) == "in":
            opening += cost               # paid when the trade was opened: it belongs to its close
            continue
        cost, opening = cost + opening, 0.0
        trades.append((day, x + cost, cost))
        legs.append(leg(r))
    return {"trades": trades, "legs": legs, "deposits": deposits, "taken": taken, "dated": dc is not None,
            "unclear": unclear, "deals": "deal" in header,
            "entry": sum(1 for r in body if _norm(cell(r, tc)) in ("in",)) if tc is not None else 0}


def _check_total(rows, trades):
    """MT4 and MT5 reports state their own total. If ours is not the same, say so and
    stop: a wrong history would give a wrong report that looks right."""
    for raw in rows:
        cells = [c for c in map(str, raw) if c.strip()]
        for name, value in zip(cells, cells[1:]):
            if _norm(name) not in ("total net profit", "beneficio neto"):
                continue
            stated = _number(value, False)
            if stated is None:
                return
            ours, costs = sum(t[1] for t in trades), sum(abs(t[2]) for t in trades)
            size = sum(abs(t[1]) for t in trades)
            if abs(ours - stated) > 1 + costs + 0.005 * size:
                raise TradeParseError(
                    f"This report says its total is {stated:,.2f}, but we read {ours:,.2f}. We "
                    "stopped here instead of giving you a wrong result. Please try the XLSX "
                    "version of the report, or write to support@candorrealitycheck.com.")
            return


def load_trades_csv(file_or_bytes) -> tuple[list[float], dict]:
    """Returns (daily_pnls, meta). Raises TradeParseError with a friendly message."""
    daily, meta, _ = load_trade_list(file_or_bytes)
    return daily, meta


def load_trade_list(file_or_bytes) -> tuple[list[float], dict, list]:
    """load_history without the bets."""
    return load_history(file_or_bytes)[:3]


def load_history(file_or_bytes) -> tuple[list[float], dict, list, dict | None]:
    """
    Returns (daily_pnls, meta, trades, bets). Raises TradeParseError with a friendly message.
    trades = [(day or None, profit after costs, costs)], costs being commission, swap and fees.
    bets = bets.group(...), or None if the file does not say when and at what price trades opened.
    meta = {n_trades, n_days, calendar_days, profitable_days, source_hint, start_balance, warnings, bets,
            added_later, taken_out: money moved after the start, None if the file lists no such rows,
            costs, last_day, worst_day: (day, amount), weeks: (ended lower, all)}
    """
    data = file_or_bytes if isinstance(file_or_bytes, (bytes, bytearray)) \
        else file_or_bytes.read()
    if isinstance(data, str):
        data = data.encode("utf-8")
    if len(data) > MAX_BYTES:
        raise TradeParseError("This file is larger than 25 MB. Export a shorter period.")

    try:
        rows = _rows(bytes(data))
    except TradeParseError:
        raise
    except Exception:
        raise TradeParseError(UNREADABLE)
    found = [(_read_table(h, b), h) for h, b in _tables(rows)]
    if not found:
        raise TradeParseError(
            "We could not find a profit column in this file. It needs one row per trade "
            "with a column called Profit or P/L.")

    # An MT5 report holds the same trades twice (Positions and Deals): use Positions.
    usable = [(t, h) for t, h in found if t["trades"]]
    if not usable:
        raise TradeParseError("We found a profit column but no closed trades under it.")
    table, header = min(usable, key=lambda th: (th[0]["deals"], -len(th[0]["trades"])))
    deposits = [d for t, _ in found for d in t["deposits"]]
    taken = [d for t, _ in found for d in t["taken"]]

    trades, legs = table["trades"], table["legs"]
    warnings: list[str] = []
    is_mt = any("s / l" in h or "deal" in h or "ticket" in h or "position" in h
                for _, h in found)

    dated = [t for t in trades if t[0] is not None]
    by_day: dict = {}
    if table["dated"] and len(dated) >= max(2, 0.5 * len(trades)):
        if len(dated) < len(trades):
            warnings.append(f"{len(trades) - len(dated)} row(s) without a readable date were left out.")
        trades, legs = dated, [g for g, t in zip(legs, trades) if t[0] is not None]
        by_day = defaultdict(float)
        for day, x, _ in trades:
            by_day[day] += x
        daily = [by_day[d] for d in sorted(by_day)]
        if table["unclear"]:
            warnings.append("The dates could be month/day or day/month. We read them as "
                            "month/day. Dates like 2026-01-31 avoid the question.")
        hint = "MT4/MT5 or dated CSV"
    else:
        daily = [x for _, x, _ in trades]
        warnings.append("No readable dates, so each trade was treated as its own day. "
                        "Add a close time column for a better result.")
        hint = "MT4/MT5 report" if is_mt else "generic CSV"

    _check_total(rows, trades)
    costs = sum(c for _, _, c in trades)
    if abs(costs) >= 0.005:
        warnings.append(f"Commission, swap and fees are included ({costs:+,.2f} in total).")
    if len(daily) < 10:
        warnings.append("Fewer than 10 trading days, so the result will be rough.")

    start, later = None, 0.0
    if deposits:
        t0 = min((d for d, *_ in trades if d is not None), default=None)
        early = [x for d, x in deposits if t0 is None or d is None or d <= t0]
        start = sum(early) or None
        later = sum(x for _, x in deposits) - sum(early)

    weeks: dict = defaultdict(float)
    for day, x in by_day.items():
        weeks[day.isocalendar()[:2]] += x
    worst = min(by_day, key=by_day.get) if by_day else None

    # Trading days for each day on the calendar. A break longer than a month counts as a month:
    # it says nothing about how often this trader trades once an attempt has started.
    on = sorted(by_day)
    span = 1 + sum(min((b - a).days, 30) for a, b in zip(on, on[1:]))

    joined = bets.group(legs, [t[1] for t in trades])
    return [float(x) for x in daily], {
        "n_trades": len(trades),
        "n_days": len(daily),
        "calendar_days": (max(by_day) - min(by_day)).days + 1 if by_day else None,
        "pace": len(on) / span if len(on) > 1 else None,
        "profitable_days": sum(1 for p in daily if p > 0),
        "source_hint": hint,
        "start_balance": start,
        "warnings": warnings,
        "bets": bets.summary(joined),
        "added_later": later if deposits or taken else None,
        "taken_out": sum(x for _, x in taken) if deposits or taken else None,
        "costs": float(costs),
        "last_day": max(by_day) if by_day else None,
        "worst_day": (worst, by_day[worst]) if worst and by_day[worst] < 0 else None,
        "weeks": (sum(1 for x in weeks.values() if x < 0), len(weeks)) if weeks else None,
    }, [(d, float(x), float(c)) for d, x, c in trades], joined
