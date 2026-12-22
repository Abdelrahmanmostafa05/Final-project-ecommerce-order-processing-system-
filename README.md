# E-Commerce Order Processing System (TechNest)

An online electronics store on a MySQL database. Customers search products, use a cart and pay with an optional promo
code. Admins manage products, stock, supplier orders and promo codes, and see reports.

## Team

| Name | ID |
|---|---|
| Abdelrahman Mostafa | 2304035 |
| Ziad Mohamed Fathy | 2304031 |
| Youssef Bassem Zaki | 2304049 |
| Khaled Etaf Elsayed | 2304042 |

## Files

| File | Content |
|---|---|
| `report.pdf` | Features, ER diagram, schema, normalization, constraints, transaction, screens |
| `database_DDL.sql` | Tables, constraints, view, checkout procedure, triggers |
| `database_DML.sql` | Sample data |
| `website/` | The website: Python (Flask) + HTML pages; product pictures in `website/static/products/` |

## How to run

You need **MySQL 8.0.16+** and **Python 3.10+**. Run the commands from this folder.

**1. Create the database** (enter your MySQL root password each time):

```powershell
& 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe' -u root -p -e "source database_DDL.sql"
```

```powershell
& 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe' -u root -p -e "source database_DML.sql"
```

**2. Start the website:**

```powershell
cd website
copy .env.example .env
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Before `python app.py`, open `website\.env` and put your MySQL root password in `DB_PASSWORD`. Then open
<http://localhost:3000>.

**From another device on the same Wi-Fi** (no publishing needed):

1. In `website\.env` set `HOST=0.0.0.0`, then restart the website.
2. Once, in PowerShell **as administrator**, mark the Wi-Fi as private and open port 3000 on private networks only:
   ```powershell
   Set-NetConnectionProfile -InterfaceAlias 'Wi-Fi' -NetworkCategory Private
   New-NetFirewallRule -DisplayName 'TechNest website' -Direction Inbound -Protocol TCP -LocalPort 3000 -Action Allow -Profile Private
   ```
3. Find this computer's address with `ipconfig` (the `IPv4 Address` under Wi-Fi), and on the other device open
   `http://<that address>:3000`. The database stays on this computer; only the website is shared.

## Demo accounts

| Role | Email | Password |
|---|---|---|
| Admin | `bodymshawky2005@gmail.com` | `Body_2005#` |
| Customer | `ahmed.hassan@gmail.com` (has items in the cart) | `Customer@123` |
| Customer | `sara.ali@gmail.com`, `omar.khaled@yahoo.com`, … | `Customer@123` |

Test card: `4242 4242 4242 4242`, expiry `12/30`, any 3-digit CVV.

Promo codes: `SAVE500` and `WELCOME10` work. These are refused: `FLASH20` (used up), `SUMMER15` (expired),
`NEWYEAR25` (not started), `OLDCODE5` (disabled).
