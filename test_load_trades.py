"""Trade history files in the shapes people really export."""
import io
import pytest
from load_trades import load_trades_csv, TradeParseError


def daily(text, enc="utf-8"):
    return load_trades_csv(text.encode(enc))


def test_plain_csv_by_day():
    d, m = daily("Time,Symbol,Type,Volume,Profit\n2026.01.05 08:00:00,XAUUSD,sell,0.1,100\n"
                 "2026.01.05 09:00:00,XAUUSD,buy,0.1,-40\n2026.01.06 09:00:00,EURUSD,buy,0.1,10\n")
    assert d == [60, 10] and m["n_trades"] == 3 and m["warnings"][-1].startswith("Fewer")


def test_semicolon_and_decimal_comma():
    d, _ = daily("Close Time;Symbol;Profit\n05.01.2026 14:00;DAX;12,50\n06.01.2026 15:00;DAX;-1.234,00\n"
                 "16.01.2026 15:00;DAX;7,25\n")
    assert d == [12.5, -1234.0, 7.25]


def test_costs_are_included_and_net_is_not_charged_twice():
    d, m = daily("Close Time,Commission,Swap,Profit\n2026-01-05,-3,-1,100\n2026-01-06,-3,0,-50\n")
    assert d == [96, -53] and any("Commission" in w for w in m["warnings"])
    d, _ = daily("Close Time,Commission,Net Profit\n2026-01-05,-3,97\n2026-01-06,-3,-53\n")
    assert d == [97, -53]


def test_positive_commission_is_a_cost():
    d, _ = daily("Date,Commission,Profit\n2026-01-05,3,100\n2026-01-06,3,-50\n")
    assert d == [97, -53]


def test_take_profit_is_not_profit():
    with pytest.raises(TradeParseError):
        daily("Date,Take Profit,Symbol\n2026-01-05,1.2,EURUSD\n")


MT5 = """Trade History Report,,,,,,,,,,,,
Name:,,,Some One,,,,,,,,,
Account:,,,123456 (USD),,,,,,,,,
Positions,,,,,,,,,,,,
Time,Position,Symbol,Type,Volume,Price,S / L,T / P,Time,Price,Commission,Swap,Profit
2026.01.05 08:00:00,1,EURUSD,buy,1,1.1,,,2026.01.05 10:00:00,1.2,-5.00,0.00,1 200.50
2026.01.05 11:00:00,2,EURUSD,sell,1,1.1,,,2026.01.07 10:00:00,1.2,-5.00,-2.00,-300.00
Orders,,,,,,,,,,,,
Open Time,Order,Symbol,Type,Volume,Price,S / L,T / P,Time,State,,,
2026.01.05 08:00:00,1,EURUSD,buy,1 / 1,market,,,2026.01.05 08:00:00,filled,,,
Deals,,,,,,,,,,,,
Time,Deal,Symbol,Type,Direction,Volume,Price,Order,Commission,Fee,Swap,Profit,Balance
2026.01.01 00:00:00,1,,balance,,,,,0.00,0.00,0.00,25 000.00,25 000.00
2026.01.05 08:00:00,2,EURUSD,buy,in,1,1.1,1,-5.00,0.00,0.00,0.00,24 995.00
2026.01.05 10:00:00,3,EURUSD,sell,out,1,1.2,2,0.00,0.00,0.00,1 200.50,26 195.50
"""


def test_mt5_report_as_csv_uses_positions_and_finds_the_deposit():
    d, m = daily(MT5)
    assert d == [1195.5, -307.0] and m["n_trades"] == 2 and m["start_balance"] == 25000


def test_mt5_report_as_html_and_xlsx():
    rows = [r.split(",") for r in MT5.strip().splitlines()]
    page = "<html><body><table>" + "".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table></body></html>"
    d, m = load_trades_csv(page.encode("utf-16"))
    assert d == [1195.5, -307.0] and m["start_balance"] == 25000
    from openpyxl import Workbook
    wb = Workbook()
    for r in rows:
        wb.active.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    d, m = load_trades_csv(buf.getvalue())
    assert d == [1195.5, -307.0] and m["start_balance"] == 25000


def test_mt5_html_colspans():
    page = ("<html><table><tr><th>Time</th><th>Position</th><th>Type</th><th>Time</th><th>Commission</th>"
            "<th>Swap</th><th colspan=2>Profit</th></tr>"
            "<tr><td>2026.01.05 08:00:00</td><td>1</td><td>buy</td><td>2026.01.05 10:00:00</td><td>0</td>"
            "<td>0</td><td colspan=2>50.00</td></tr>"
            "<tr><td>2026.01.06 08:00:00</td><td>2</td><td>buy</td><td>2026.01.06 10:00:00</td><td>0</td>"
            "<td>0</td><td colspan=2>-20.00</td></tr></table></html>")
    assert load_trades_csv(page.encode())[0] == [50, -20]


MT4 = """<html><table>
<tr><td colspan=10><b>Closed Transactions:</b></td></tr>
<tr><td>Ticket</td><td>Open Time</td><td>Type</td><td>Size</td><td>Item</td><td>Price</td><td>S / L</td><td>T / P</td><td>Close Time</td><td>Price</td><td>Commission</td><td>Taxes</td><td>Swap</td><td>Profit</td></tr>
<tr><td>1</td><td>2026.01.01 00:00:00</td><td>balance</td><td colspan=10>Deposit</td><td>10 000.00</td></tr>
<tr><td>2</td><td>2026.01.05 08:00:00</td><td>buy</td><td>1</td><td>eurusd</td><td>1</td><td>0</td><td>0</td><td>2026.01.05 12:00:00</td><td>1</td><td>-7.00</td><td>0.00</td><td>0.00</td><td>207.00</td></tr>
<tr><td>3</td><td>2026.01.06 08:00:00</td><td>buy limit</td><td>1</td><td>eurusd</td><td>1</td><td>0</td><td>0</td><td>2026.01.06 12:00:00</td><td>1</td><td colspan=4>cancelled</td></tr>
<tr><td>4</td><td>2026.01.07 08:00:00</td><td>sell</td><td>1</td><td>eurusd</td><td>1</td><td>0</td><td>0</td><td>2026.01.07 12:00:00</td><td>1</td><td>-7.00</td><td>0.00</td><td>0.00</td><td>-93.00</td></tr>
</table></html>"""


def test_mt4_statement():
    d, m = load_trades_csv(MT4.encode())
    assert d == [200, -100] and m["n_trades"] == 2 and m["start_balance"] == 10000


def test_bad_files_say_so():
    for bad in ("", "hello", "a,b\n1,2\n", "Profit\n"):
        with pytest.raises(TradeParseError):
            daily(bad)
    with pytest.raises(TradeParseError):
        load_trades_csv(b"PK\x03\x04 not really a workbook")
