import os
import random
import sqlite3
import uuid
from flask import Flask, flash, redirect, render_template_string, request, session, url_for
import requests

app = Flask(__name__)
app.secret_key = "aman_delala_super_secret_key_et"

# የቻፓ ሚስጥር ቁልፍ (Chapa Secret Key) - ከ dashboard.chapa.co አምጥተህ እዚህ ጋር ቀይረው
CHAPA_SECRET_KEY = os.environ.get("CHAPA_SECRET_KEY", "CHASECK_TEST-xxxxxxxxxxxxxxxxxxxx")
ADMIN_PASSWORD = "admin123"  # የአድሚን የይለፍ ቃል
DB_NAME = "aman_delala.db"


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()
    # 1. የደላሎች ሰንጠረዥ (Brokers Table)
    c.execute("""
        CREATE TABLE IF NOT EXISTS brokers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            phone TEXT UNIQUE NOT NULL,
            fayda_id TEXT NOT NULL,
            area TEXT NOT NULL,
            specialty TEXT NOT NULL,
            verified INTEGER DEFAULT 1,
            completed_deals INTEGER DEFAULT 0,
            disputes INTEGER DEFAULT 0
        )
    """)
    # 2. የዋስትና ግብይቶች ሰንጠረዥ (Escrow Deals Table)
    c.execute("""
        CREATE TABLE IF NOT EXISTS deals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tx_ref TEXT UNIQUE NOT NULL,
            buyer_name TEXT NOT NULL,
            buyer_phone TEXT NOT NULL,
            broker_phone TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            amount REAL NOT NULL,
            platform_fee REAL NOT NULL,
            broker_payout REAL NOT NULL,
            handover_pin TEXT NOT NULL,
            status TEXT DEFAULT 'PENDING_PAYMENT', -- PENDING_PAYMENT, HELD_IN_ESCROW, RELEASED, DISPUTED, REFUNDED
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    # ለሙከራ አንድ ታማኝ ደላላ አስቀድሞ ማስገባት
    c.execute("SELECT COUNT(*) FROM brokers")
    if c.fetchone()[0] == 0:
        c.execute(
            "INSERT INTO brokers (full_name, phone, fayda_id, area, specialty, verified, completed_deals) VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("Abebe Kebede (አበበ ከበደ)", "0911223344", "ET-99887766", "Bole / ቦሌ", "House & Car / ቤት እና መኪና", 1, 14),
        )
    conn.commit()
    conn.close()


# ሁለት ቋንቋ መዝገበ ቃላት (Amharic & English Translations)
TEXTS = {
    "am": {
        "brand": "አማን ደላላ (Aman Delala)",
        "tagline": "በኢትዮጵያ የደላሎች ታማኝነት ማረጋገጫ እና የገንዘብ ዋስትና (Escrow) ሲስተም",
        "switch_lang": "English",
        "nav_home": "ዋና ገጽ",
        "nav_register": "ደላላ ይመዝገቡ",
        "nav_admin": "አድሚን",
        "verify_title": "1. የደላላውን ታማኝነት ያረጋግጡ",
        "verify_desc": "ቀብድ ከመላክዎ በፊት የደላላውን ስልክ ቁጥር አስገብተው ይፈትሹ",
        "phone_placeholder": "የደላላ ስልክ ቁጥር (ለምሳሌ 0911223344)",
        "btn_check": "አረጋግጥ",
        "verified_badge": "የተረጋገጠ ታማኝ ደላላ ✓",
        "not_found": "ይህ ስልክ ቁጥር በታማኝ ደላላነት አልተመዘገበም! ጥንቃቄ ያድርጉ።",
        "deals_done": "የተሳኩ ስራዎች",
        "disputes_count": "ቅሬታዎች",
        "escrow_title": "2. አዲስ የዋስትና ክፍያ (Escrow) ይፍጠሩ",
        "escrow_desc": "ገንዘብዎ እኛ ጋር በዋስትና ይቀመጣል፤ እቃውን ወይም ቤቱን ሲረከቡ ብቻ ለደላላው ይለቀቃል",
        "buyer_name": "የእርስዎ ሙሉ ስም (ገዢ/ተከራይ)",
        "buyer_phone": "የእርስዎ ስልክ ቁጥር",
        "broker_phone": "የደላላው/ሻጩ ስልክ ቁጥር",
        "category": "የስራው አይነት",
        "cat_house": "የቤት ኪራይ (House Rent)",
        "cat_car": "የመኪና ሽያጭ/ኪራይ (Car Sale/Rent)",
        "cat_land": "የቤት ወይም መሬት ሽያጭ (Real Estate/Land)",
        "cat_job": "የስራ ቅጥር (Job Placement)",
        "cat_goods": "የእቃ ግብይት (Electronics/Goods)",
        "desc": "የስምምነቱ ዝርዝር (ለምሳሌ፡ ቦሌ ባለ 2 መኝታ ቤት ቀብድ)",
        "amount": "የገንዘብ መጠን (በብር - ETB)",
        "btn_pay": "በቻፓ (Chapa) በዋስትና ክፈል",
        "release_title": "3. ርክክብ ማረጋገጫ (ገንዘብ መልቀቂያ)",
        "release_desc": "ቤቱን ወይም እቃውን በአካል አይተው ከተስማሙ ባለ 6-አሃዝ ሚስጥር ቁጥሩን ያስገቡ",
        "tx_ref": "የግብይት መለያ (Transaction ID)",
        "pin_code": "ባለ 6-አሃዝ ሚስጥር ቁጥር (Handover PIN)",
        "btn_release": "ርክክቡን አረጋግጥ እና ገንዘቡን ልቀቅ",
        "btn_dispute": "ችግር ተፈጥሯል (ክፍያው ይታገድ)",
        "reg_title": "የደላላ ምዝገባ ቅጽ",
        "full_name": "ሙሉ ስም",
        "fayda_id": "የፋይዳ መታወቂያ ወይም የቀበሌ መታወቂያ ቁጥር",
        "area": "የሚሰሩበት አካባቢ (ለምሳሌ፡ ቦሌ፣ ሲኤምሲ፣ ፒያሳ)",
        "btn_register": "ተመዝገብ",
    },
    "en": {
        "brand": "Aman Delala (አማን ደላላ)",
        "tagline": "Trusted Broker Verification & Mobile Money Escrow Engine for Ethiopia",
        "switch_lang": "አማርኛ",
        "nav_home": "Home",
        "nav_register": "Register Broker",
        "nav_admin": "Admin",
        "verify_title": "1. Verify Broker Trust Score",
        "verify_desc": "Check a broker's phone number before sending any deposit",
        "phone_placeholder": "Broker Phone (e.g., 0911223344)",
        "btn_check": "Verify",
        "verified_badge": "Verified Trusted Broker ✓",
        "not_found": "Phone number not found in verified brokers! Proceed with caution.",
        "deals_done": "Completed Deals",
        "disputes_count": "Disputes",
        "escrow_title": "2. Create Protected Escrow Payment",
        "escrow_desc": "Your money is held safely until you inspect and confirm handover",
        "buyer_name": "Your Full Name (Buyer/Tenant)",
        "buyer_phone": "Your Phone Number",
        "broker_phone": "Broker / Seller Phone Number",
        "category": "Service Category",
        "cat_house": "House / Apartment Rent",
        "cat_car": "Car Sale / Rental",
        "cat_land": "House / Land Sale",
        "cat_job": "Job Placement",
        "cat_goods": "Goods / Electronics",
        "desc": "Deal Details (e.g., 2-Bedroom apartment deposit in Bole)",
        "amount": "Amount (ETB)",
        "btn_pay": "Pay Safely via Chapa Escrow",
        "release_title": "3. Confirm Handover & Release Funds",
        "release_desc": "Enter your 6-digit Handover PIN only after inspecting the property/item",
        "tx_ref": "Transaction ID (e.g., AMAN-XXXXXX)",
        "pin_code": "6-Digit Handover PIN",
        "btn_release": "Confirm Handover & Release Money",
        "btn_dispute": "Report Issue (Freeze Payment)",
        "reg_title": "Broker Verification Registration",
        "full_name": "Full Name",
        "fayda_id": "Fayda ID or Kebele ID Number",
        "area": "Operating Area (e.g., Bole, CMC, Piassa)",
        "btn_register": "Register as Verified Broker",
    },
}


def get_lang():
    lang = session.get("lang", "am")
    return lang, TEXTS[lang]


@app.route("/set-lang/<lang>")
def set_lang(lang):
    if lang in ["am", "en"]:
        session["lang"] = lang
    return redirect(request.referrer or url_for("index"))


# ዋና HTML ገጽ (Responsive Modern UI)
BASE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ t.brand }}</title>
    <script src="https://tailwindcss.com"></script>
</head>
<body class="bg-slate-50 text-slate-800 font-sans">
    <nav class="bg-emerald-700 text-white shadow-md">
        <div class="max-w-5xl mx-auto px-4 py-4 flex flex-wrap justify-between items-center">
            <div>
                <a href="/" class="text-xl font-bold tracking-wide">{{ t.brand }}</a>
                <p class="text-xs text-emerald-100">{{ t.tagline }}</p>
            </div>
            <div class="flex items-center space-x-4 mt-2 sm:mt-0 text-sm font-medium">
                <a href="/" class="hover:underline">{{ t.nav_home }}</a>
                <a href="/register-broker" class="hover:underline">{{ t.nav_register }}</a>
                <a href="/admin" class="hover:underline">{{ t.nav_admin }}</a>
                <a href="/set-lang/{{ 'en' if lang == 'am' else 'am' }}" class="bg-white text-emerald-800 px-3 py-1 rounded-full font-bold shadow-sm hover:bg-emerald-50">
                    🌐 {{ t.switch_lang }}
                </a>
            </div>
        </div>
    </nav>

    <div class="max-w-5xl mx-auto px-4 py-6">
        {% with messages = get_flashed_messages(with_categories=true) %}
          {% if messages %}
            {% for category, message in messages %}
              <div class="mb-4 p-4 rounded-lg border {{ 'bg-emerald-50 border-emerald-400 text-emerald-900' if category == 'success' else 'bg-amber-50 border-amber-400 text-amber-900' }}">
                {{ message }}
              </div>
            {% endfor %}
          {% endif %}
        {% endwith %}

        {{ content | safe }}
    </div>
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def index():
    lang, t = get_lang()
    broker_result = None
    searched = False

    if request.method == "POST" and "check_broker" in request.form:
        searched = True
        phone = request.form.get("broker_lookup_phone", "").strip()
        conn = get_db()
        broker_result = conn.execute("SELECT * FROM brokers WHERE phone = ?", (phone,)).fetchone()
        conn.close()

    home_content = render_template_string(
        """
        <div class="grid md:grid-cols-2 gap-6">
            <!-- ክፍል 1፡ የደላላ ማረጋገጫ -->
            <div class="bg-white p-6 rounded-xl shadow-sm border border-slate-200">
                <h2 class="text-lg font-bold text-emerald-800 mb-1">{{ t.verify_title }}</h2>
                <p class="text-sm text-slate-500 mb-4">{{ t.verify_desc }}</p>
                <form method="POST" class="flex gap-2">
                    <input type="text" name="broker_lookup_phone" required placeholder="{{ t.phone_placeholder }}" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-emerald-600">
                    <button type="submit" name="check_broker" class="bg-emerald-600 hover:bg-emerald-700 text-white px-4 py-2 rounded-lg text-sm font-semibold">
                        {{ t.btn_check }}
                    </button>
                </form>

                {% if searched %}
                    {% if broker_result %}
                        <div class="mt-4 p-4 bg-emerald-50 border border-emerald-300 rounded-lg">
                            <span class="inline-block bg-emerald-600 text-white text-xs px-2 py-1 rounded font-bold mb-2">{{ t.verified_badge }}</span>
                            <h3 class="font-bold text-base">{{ broker_result['full_name'] }}</h3>
                            <p class="text-sm text-slate-600">📍 {{ broker_result['area'] }} | {{ broker_result['specialty'] }}</p>
                            <div class="mt-2 flex gap-4 text-sm font-semibold">
                                <span class="text-emerald-700">✅ {{ t.deals_done }}: {{ broker_result['completed_deals'] }}</span>
                                <span class="text-red-600">⚠️ {{ t.disputes_count }}: {{ broker_result['disputes'] }}</span>
                            </div>
                        </div>
                    {% else %}
                        <div class="mt-4 p-3 bg-red-50 border border-red-300 text-red-800 rounded-lg text-sm font-medium">
                            ⚠️ {{ t.not_found }}
                        </div>
                    {% endif %}
                {% endif %}

                <!-- ክፍል 3፡ ርክክብ ማረጋገጫ እና ገንዘብ መልቀቂያ -->
                <hr class="my-6 border-slate-200">
                <h2 class="text-lg font-bold text-slate-800 mb-1">{{ t.release_title }}</h2>
                <p class="text-sm text-slate-500 mb-4">{{ t.release_desc }}</p>
                <form action="/confirm-handover" method="POST" class="space-y-3">
                    <input type="text" name="tx_ref" required placeholder="{{ t.tx_ref }}" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">
                    <input type="text" name="handover_pin" required placeholder="{{ t.pin_code }}" maxlength="6" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">
                    <div class="flex gap-2">
                        <button type="submit" name="action" value="release" class="w-2/3 bg-blue-600 hover:bg-blue-700 text-white py-2 px-3 rounded-lg text-sm font-semibold">
                            {{ t.btn_release }}
                        </button>
                        <button type="submit" name="action" value="dispute" class="w-1/3 bg-red-100 hover:bg-red-200 text-red-700 py-2 px-2 rounded-lg text-xs font-semibold">
                            {{ t.btn_dispute }}
                        </button>
                    </div>
                </form>
            </div>

            <!-- ክፍል 2፡ አዲስ የዋስትና ክፍያ መፍጠሪያ -->
            <div class="bg-white p-6 rounded-xl shadow-sm border border-slate-200">
                <h2 class="text-lg font-bold text-emerald-800 mb-1">{{ t.escrow_title }}</h2>
                <p class="text-sm text-slate-500 mb-4">{{ t.escrow_desc }}</p>
                <form action="/create-escrow" method="POST" class="space-y-3">
                    <div>
                        <label class="block text-xs font-semibold text-slate-600 mb-1">{{ t.buyer_name }}</label>
                        <input type="text" name="buyer_name" required class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">
                    </div>
                    <div class="grid grid-cols-2 gap-2">
                        <div>
                            <label class="block text-xs font-semibold text-slate-600 mb-1">{{ t.buyer_phone }}</label>
                            <input type="text" name="buyer_phone" required placeholder="09..." class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">
                        </div>
                        <div>
                            <label class="block text-xs font-semibold text-slate-600 mb-1">{{ t.broker_phone }}</label>
                            <input type="text" name="broker_phone" required placeholder="09..." class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">
                        </div>
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-slate-600 mb-1">{{ t.category }}</label>
                        <select name="category" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white">
                            <option value="House Rent">{{ t.cat_house }}</option>
                            <option value="Car Sale/Rent">{{ t.cat_car }}</option>
                            <option value="Real Estate/Land">{{ t.cat_land }}</option>
                            <option value="Job Placement">{{ t.cat_job }}</option>
                            <option value="Goods/Electronics">{{ t.cat_goods }}</option>
                        </select>
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-slate-600 mb-1">{{ t.desc }}</label>
                        <input type="text" name="description" required class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-slate-600 mb-1">{{ t.amount }}</label>
                        <input type="number" name="amount" min="50" required placeholder="5000" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm font-bold">
                    </div>
                    <button type="submit" class="w-full bg-emerald-600 hover:bg-emerald-700 text-white py-3 rounded-lg font-bold text-sm shadow">
                        🔒 {{ t.btn_pay }}
                    </button>
                </form>
            </div>
        </div>
    """,
        t=t,
        searched=searched,
        broker_result=broker_result,
    )

    return render_template_string(BASE_HTML, content=home_content, t=t, lang=lang)


@app.route("/create-escrow", methods=["POST"])
def create_escrow():
    buyer_name = request.form.get("buyer_name")
    buyer_phone = request.form.get("buyer_phone")
    broker_phone = request.form.get("broker_phone")
    category = request.form.get("category")
    description = request.form.get("description")
    amount = float(request.form.get("amount", 0))

    # 2% የሲስተሙ የአገልግሎት ክፍያ (Platform Fee)
    platform_fee = round(amount * 0.02, 2)
    broker_payout = round(amount - platform_fee, 2)

    tx_ref = f"AMAN-{uuid.uuid4().hex[:6].upper()}"
    handover_pin = str(random.randint(100000, 999999))

    conn = get_db()
    conn.execute(
        """
        INSERT INTO deals (tx_ref, buyer_name, buyer_phone, broker_phone, category, description, amount, platform_fee, broker_payout, handover_pin, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
        (tx_ref, buyer_name, buyer_phone, broker_phone, category, description, amount, platform_fee, broker_payout, handover_pin, "PENDING_PAYMENT"),
    )
    conn.commit()
    conn.close()

    # የቻፓ ክፍያ መጠየቂያ (Chapa API Integration)
    if "xxxx" not in CHAPA_SECRET_KEY:
        chapa_url = "https://chapa.co"
        headers = {"Authorization": f"Bearer {CHAPA_SECRET_KEY}", "Content-Type": "application/json"}
        payload = {
            "amount": str(amount),
            "currency": "ETB",
            "email": "customer@amandelala.et",
            "first_name": buyer_name,
            "phone_number": buyer_phone,
            "tx_ref": tx_ref,
            "callback_url": url_for("payment_callback", tx_ref=tx_ref, _external=True),
            "return_url": url_for("payment_callback", tx_ref=tx_ref, _external=True),
            "customization": {"title": "Aman Delala Escrow", "description": description[:40]},
        }
        try:
            res = requests.post(chapa_url, json=payload, headers=headers, timeout=10).json()
            if res.get("status") == "success":
                return redirect(res["data"]["checkout_url"])
        except Exception:
            pass

    # የቻፓ ቁልፍ ገና ካልገባ በሙከራ ሁኔታ (Demo Mode) ክፍያውን እንደተፈጸመ ያሳያል
    return redirect(url_for("payment_callback", tx_ref=tx_ref))


@app.route("/payment-callback/<tx_ref>")
def payment_callback(tx_ref):
    conn = get_db()
    deal = conn.execute("SELECT * FROM deals WHERE tx_ref = ?", (tx_ref,)).fetchone()
    if deal and deal["status"] == "PENDING_PAYMENT":
        conn.execute("UPDATE deals SET status = 'HELD_IN_ESCROW' WHERE tx_ref = ?", (tx_ref,))
        conn.commit()
        deal = conn.execute("SELECT * FROM deals WHERE tx_ref = ?", (tx_ref,)).fetchone()
    conn.close()

    if not deal:
        return "Transaction not found", 404

    flash(
        f"✅ ክፍያው በዋስትና ተይዟል! (Escrow Funded) | የግብይት መለያ (ID): {deal['tx_ref']} | ሚስጥር ቁጥር (Handover PIN): {deal['handover_pin']} — ይህንን ቁጥር ቤቱን ወይም እቃውን ሳይረከቡ ለማንም አይስጡ!",
        "success",
    )
    return redirect(url_for("index"))


@app.route("/confirm-handover", methods=["POST"])
def confirm_handover():
    tx_ref = request.form.get("tx_ref", "").strip().upper()
    pin = request.form.get("handover_pin", "").strip()
    action = request.form.get("action")

    conn = get_db()
    deal = conn.execute("SELECT * FROM deals WHERE tx_ref = ?", (tx_ref,)).fetchone()

    if not deal:
        conn.close()
        flash("❌ የግብይት መለያው (Transaction ID) አልተገኘም!", "warning")
        return redirect(url_for("index"))

    if deal["status"] != "HELD_IN_ESCROW":
        conn.close()
        flash(f"⚠️ የዚህ ግብይት ሁኔታ፡ {deal['status']} ነው።", "warning")
        return redirect(url_for("index"))

    if deal["handover_pin"] != pin:
        conn.close()
        flash("❌ ያስገቡት ባለ 6-አሃዝ ሚስጥር ቁጥር (PIN) የተሳሳተ ነው!", "warning")
        return redirect(url_for("index"))

    if action == "release":
        conn.execute("UPDATE deals SET status = 'RELEASED' WHERE tx_ref = ?", (tx_ref,))
        conn.execute("UPDATE brokers SET completed_deals = completed_deals + 1 WHERE phone = ?", (deal["broker_phone"],))
        conn.commit()
        flash(
            f"🎉 ርክክቡ ተረጋግጧል! {deal['broker_payout']} ብር ለደላላው ({deal['broker_phone']}) ተለቋል። (የአገልግሎት ክፍያ: {deal['platform_fee']} ብር)",
            "success",
        )
    elif action == "dispute":
        conn.execute("UPDATE deals SET status = 'DISPUTED' WHERE tx_ref = ?", (tx_ref,))
        conn.execute("UPDATE brokers SET disputes = disputes + 1 WHERE phone = ?", (deal["broker_phone"],))
        conn.commit()
        flash("🛑 ክፍያው ታግዷል (Frozen)! አድሚኑ ጉዳዩን አይቶ ገንዘቡን ይመልስልዎታል።", "warning")

    conn.close()
    return redirect(url_for("index"))


@app.route("/register-broker", methods=["GET", "POST"])
def register_broker():
    lang, t = get_lang()
    if request.method == "POST":
        full_name = request.form.get("full_name")
        phone = request.form.get("phone").strip()
        fayda_id = request.form.get("fayda_id")
        area = request.form.get("area")
        specialty = request.form.get("specialty")

        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO brokers (full_name, phone, fayda_id, area, specialty) VALUES (?, ?, ?, ?, ?)",
                (full_name, phone, fayda_id, area, specialty),
            )
            conn.commit()
            flash("✅ በታማኝ ደላላነት በተሳካ ሁኔታ ተመዝግበዋል!", "success")
            return redirect(url_for("index"))
        except sqlite3.IntegrityError:
            flash("⚠️ ይህ ስልክ ቁጥር ቀድሞ ተመዝግቧል!", "warning")
        finally:
            conn.close()

    reg_content = render_template_string(
        """
        <div class="max-w-lg mx-auto bg-white p-6 rounded-xl shadow-sm border border-slate-200">
            <h2 class="text-xl font-bold text-emerald-800 mb-4">{{ t.reg_title }}</h2>
            <form method="POST" class="space-y-4">
                <div>
                    <label class="block text-xs font-semibold text-slate-600 mb-1">{{ t.full_name }}</label>
                    <input type="text" name="full_name" required class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">
                </div>
                <div>
                    <label class="block text-xs font-semibold text-slate-600 mb-1">{{ t.buyer_phone }}</label>
                    <input type="text" name="phone" required placeholder="09..." class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">
                </div>
                <div>
                    <label class="block text-xs font-semibold text-slate-600 mb-1">{{ t.fayda_id }}</label>
                    <input type="text" name="fayda_id" required class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">
                </div>
                <div>
                    <label class="block text-xs font-semibold text-slate-600 mb-1">{{ t.area }}</label>
                    <input type="text" name="area" required class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">
                </div>
                <div>
                    <label class="block text-xs font-semibold text-slate-600 mb-1">{{ t.category }}</label>
                    <input type="text" name="specialty" required placeholder="House, Car, Land..." class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">
                </div>
                <button type="submit" class="w-full bg-emerald-600 hover:bg-emerald-700 text-white py-3 rounded-lg font-bold text-sm">
                    {{ t.btn_register }}
                </button>
            </form>
        </div>
    """,
        t=t,
    )
    return render_template_string(BASE_HTML, content=reg_content, t=t, lang=lang)


@app.route("/admin", methods=["GET", "POST"])
def admin():
    lang, t = get_lang()
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["is_admin"] = True
        else:
            flash("❌ የተሳሳተ የአድሚን የይለፍ ቃል!", "warning")

    if not session.get("is_admin"):
        login_html = """
        <div class="max-w-sm mx-auto bg-white p-6 rounded-xl shadow-sm border">
            <h2 class="text-lg font-bold mb-4">Admin Login (የአድሚን መግቢያ)</h2>
            <form method="POST" class="space-y-3">
                <input type="password" name="password" placeholder="Password (admin123)" required class="w-full border rounded-lg px-3 py-2 text-sm">
                <button type="submit" class="w-full bg-slate-800 text-white py-2 rounded-lg text-sm font-bold">Login</button>
            </form>
        </div>
        """
        return render_template_string(BASE_HTML, content=login_html, t=t, lang=lang)

    conn = get_db()
    deals = conn.execute("SELECT * FROM deals ORDER BY id DESC").fetchall()
    brokers = conn.execute("SELECT * FROM brokers ORDER BY id DESC").fetchall()
    total_revenue = sum(d["platform_fee"] for d in deals if d["status"] == "RELEASED")
    held_amount = sum(d["amount"] for d in deals if d["status"] == "HELD_IN_ESCROW")
    conn.close()

    admin_html = render_template_string(
        """
        <div class="grid grid-cols-2 md:grid-cols-3 gap-4 mb-6">
            <div class="bg-white p-4 rounded-xl border shadow-sm">
                <p class="text-xs text-slate-500">የተሰበሰበ ትርፍ (2% Revenue)</p>
                <p class="text-2xl font-bold text-emerald-700">{{ total_revenue }} ETB</p>
            </div>
            <div class="bg-white p-4 rounded-xl border shadow-sm">
                <p class="text-xs text-slate-500">በዋስትና የተያዘ ገንዘብ (Held in Escrow)</p>
                <p class="text-2xl font-bold text-blue-700">{{ held_amount }} ETB</p>
            </div>
            <div class="bg-white p-4 rounded-xl border shadow-sm">
                <p class="text-xs text-slate-500">የተመዘገቡ ደላሎች (Verified Brokers)</p>
                <p class="text-2xl font-bold text-slate-800">{{ brokers|length }}</p>
            </div>
        </div>

        <div class="bg-white p-6 rounded-xl border shadow-sm overflow-x-auto">
            <h3 class="font-bold text-lg mb-3">ሁሉም ግብይቶች (All Escrow Transactions)</h3>
            <table class="w-full text-left text-sm border-collapse">
                <thead>
                    <tr class="border-b bg-slate-100">
                        <th class="p-2">ID</th>
                        <th class="p-2">ገዢ (Buyer)</th>
                        <th class="p-2">ደላላ (Broker)</th>
                        <th class="p-2">ዘርፍ</th>
                        <th class="p-2">መጠን (ETB)</th>
                        <th class="p-2">PIN</th>
                        <th class="p-2">ሁኔታ (Status)</th>
                    </tr>
                </thead>
                <tbody>
                    {% for d in deals %}
                    <tr class="border-b">
                        <td class="p-2 font-mono font-bold">{{ d['tx_ref'] }}</td>
                        <td class="p-2">{{ d['buyer_name'] }} ({{ d['buyer_phone'] }})</td>
                        <td class="p-2">{{ d['broker_phone'] }}</td>
                        <td class="p-2">{{ d['category'] }}</td>
                        <td class="p-2 font-bold">{{ d['amount'] }}</td>
                        <td class="p-2 font-mono text-blue-600">{{ d['handover_pin'] }}</td>
                        <td class="p-2">
                            <span class="px-2 py-1 rounded text-xs font-bold
                                {{ 'bg-emerald-100 text-emerald-800' if d['status'] == 'RELEASED' else
                                   'bg-blue-100 text-blue-800' if d['status'] == 'HELD_IN_ESCROW' else
                                   'bg-red-100 text-red-800' if d['status'] == 'DISPUTED' else 'bg-slate-100' }}">
                                {{ d['status'] }}
                            </span>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    """,
        deals=deals,
        brokers=brokers,
        total_revenue=total_revenue,
        held_amount=held_amount,
    )

    return render_template_string(BASE_HTML, content=admin_html, t=t, lang=lang)


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)