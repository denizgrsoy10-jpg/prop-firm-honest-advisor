# Opening payments with Creem

The code is ready. Until three values are set on the server nothing changes: the full report
opens free of charge and no payment button is shown.

The API key belongs in the server's settings only. Never in this repository.

## 1. Two products
| Product | Price | Delivery, New license key, Limit activations |
|---|---|---|
| Full Report | $9, one-time | **1** |
| 3-Report Bundle | $19, one-time | **3** |

The limit is the number of reports a buyer can open. Left empty, one payment would open any
number. No expiry date. "Let apps check keys without an API key" stays off.

## 2. Server settings
```
CREEM_API_KEY         secret, from Settings, API Keys
CREEM_PRODUCT_FULL    prod_...
CREEM_PRODUCT_BUNDLE  prod_...
PAYMENT_MODE          live
```
To try it, use the test key and `CREEM_TEST=1`. No real money moves. Remove `CREEM_TEST` before
the first sale.

## 3. What to try in test mode
1. After paying, does the buyer land in the app, and does it say "Payment received"?
2. Does the report open with "Open my full report" once the file is uploaded?
3. Does a second, different file stay locked with the same key?
4. Does the bundle open three reports and keep the fourth locked?

## Good to know
- To see a report again, the buyer keeps the link of the page it opened on and uploads the same
  file. If the link is lost, raise that key's limit by one in the dashboard.
- After a refund, switch off the key of that order in the dashboard.
