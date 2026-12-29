import streamlit as st
import sqlite3
import pandas as pd
import urllib.parse
from datetime import datetime

st.set_page_config(page_title="العارف ERP", page_icon="🏢", layout="wide")

st.markdown("""
<style>
    html, body, [class*="css"] { direction: rtl; text-align: right; font-size: 19px !important; }
    .stButton>button { background-color: #10B981 !important; color: white !important; font-size: 20px !important; font-weight: bold !important; padding: 10px 25px !important; border-radius: 8px !important; width: 100%; }
    .main-header { background-color: #0F172A; color: white; padding: 18px; border-radius: 10px; font-size: 26px; font-weight: bold; border-bottom: 4px solid #10B981; margin-bottom: 20px; }
    [data-testid="stSidebar"] { background-color: #0F172A; }
    [data-testid="stSidebar"] * { color: white !important; font-size: 18px !important; }
</style>
""", unsafe_allow_html=True)

def init_db():
    conn = sqlite3.connect("al_aref_erp.db")
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS chart_of_accounts (acc_code TEXT PRIMARY KEY, acc_name TEXT, parent_group TEXT, acc_type TEXT, cost_center TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS item_categories (cat_code TEXT PRIMARY KEY, cat_name TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS company_stock (item_code TEXT PRIMARY KEY, item_name TEXT, category TEXT, unit TEXT, qty INTEGER, cost_price REAL, sell_price REAL)")
        for col_def in ["category TEXT DEFAULT '01 - المواد الأولية والخامات'", "unit TEXT DEFAULT 'قطعة'", "sell_price REAL DEFAULT 0.0"]:
        try: c.execute(f"ALTER TABLE company_stock ADD COLUMN {col_def}")
        except: pass
    try: c.execute("ALTER TABLE cash_journal ADD COLUMN cost_center TEXT DEFAULT 'عام'")
    except: pass

    c.execute("CREATE TABLE IF NOT EXISTS consignment_stock (id INTEGER PRIMARY KEY AUTOINCREMENT, item_code TEXT, customer_name TEXT, qty INTEGER)")
    c.execute("CREATE TABLE IF NOT EXISTS cash_journal (id INTEGER PRIMARY KEY AUTOINCREMENT, tx_date TEXT, cash_in REAL, cash_out REAL, currency TEXT, rate REAL, usd_net REAL, account_name TEXT, cost_center TEXT, notes TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS sales_lines (id INTEGER PRIMARY KEY AUTOINCREMENT, customer_name TEXT, item_name TEXT, qty INTEGER, price REAL, total REAL, is_delivered INTEGER, promo TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS stage_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, order_no TEXT, product TEXT, stage_num INTEGER, worker TEXT, hours REAL, rate REAL, overhead REAL, total_cost REAL, status TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS shipping_archive (id INTEGER PRIMARY KEY AUTOINCREMENT, ship_date TEXT, inv_ref TEXT, customer TEXT, company TEXT, waybill TEXT, img_ok INTEGER)")
    
    # بيانات تأسيسية لشجرة الحسابات وشجرة المواد
    default_accs = [
        ("1", "الأصول والموجودات", "رئيسي", "ميزانية", "عام"),
        ("11", "الأصول المتداولة (الصناديق والزبائن)", "1 - الأصول", "ميزانية", "عام"),
        ("1101", "الصندوق الرئيسي دولار ($)", "11 - الأصول المتداولة", "ميزانية", "الإدارة"),
        ("1102", "الصندوق الرئيسي ليرة سورية (ل.س)", "11 - الأصول المتداولة", "ميزانية", "الإدارة"),
        ("1103", "العملاء والذمم المدينة", "11 - الأصول المتداولة", "ميزانية", "المبيعات"),
        ("2", "الخصوم والمطاليب", "رئيسي", "ميزانية", "عام"),
        ("2101", "الموردون والذمم الدائنة", "2 - الخصوم", "ميزانية", "المشتريات"),
        ("3", "المصاريف والتكاليف", "رئيسي", "أرباح وخسائر", "عام"),
        ("3101", "مصاريف الكهرباء والوقود والآلات", "3 - المصاريف", "أرباح وخسائر", "خط الإنتاج"),
        ("3102", "رواتب وأجور العمال", "3 - المصاريف", "أرباح وخسائر", "خط الإنتاج"),
        ("4", "الإيرادات والمبيعات", "رئيسي", "أرباح وخسائر", "عام"),
        ("4101", "إيرادات المبيعات العامة", "4 - الإيرادات", "أرباح وخسائر", "المبيعات")
    ]
    c.executemany("INSERT OR IGNORE INTO chart_of_accounts VALUES (?,?,?,?,?)", default_accs)
    
    default_cats = [
        ("01", "01 - المواد الأولية والخامات"),
        ("02", "02 - المواد نصف المصنّعة (تحت التشغيل)"),
        ("03", "03 - المنتجات الجاهزة للبيع"),
        ("04", "04 - قطع التبديل ومستلزمات الصيانة")
    ]
    c.executemany("INSERT OR IGNORE INTO item_categories VALUES (?,?)", default_cats)
    conn.commit()
    conn.close()

init_db()

st.sidebar.markdown("## 🏢 العارف ERP\nللمحاسبة والمستودعات والتصنيع")
menu = st.sidebar.radio("اختر القسم:", [
    "🏠 لوحة التحكم الرئيسية",
    "🌳 شجرة الحسابات ومراكز الكلفة",
    "📂 شجرة المواد والتصنيفات",
    "💰 الصندوق والعملات",
    "🧾 المبيعات والعروض والواتساب",
    "🚚 المشتريات وتوزيع المصاريف",
    "📦 المستودعات وبضاعة الأمانة",
    "⚙️ التصنيع والعمال (1-10)",
    "🛒 نقاط البيع للمولات (POS)",
    "🗂️ أرشيف إشعارات الشحن"
])

st.markdown(f'<div class="main-header">{menu}</div>', unsafe_allow_html=True)

if menu == "🏠 لوحة التحكم الرئيسية":
    conn = sqlite3.connect("al_aref_erp.db")
    c = conn.cursor()
    cash_bal = round(c.execute("SELECT IFNULL(SUM(usd_net),0) FROM cash_journal").fetchone()[0], 2)
    sales_tot = round(c.execute("SELECT IFNULL(SUM(total),0) FROM sales_lines WHERE is_delivered=1").fetchone()[0], 2)
    pending = c.execute("SELECT COUNT(*) FROM sales_lines WHERE is_delivered=0").fetchone()[0]
    wip = round(c.execute("SELECT IFNULL(SUM(total_cost),0) FROM stage_logs WHERE status LIKE '%متوقفة%'").fetchone()[0], 2)
    conn.close()
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("💰 رصيد الصندوق ($)", f"{cash_bal} $")
    col2.metric("🧾 المبيعات المُسلّمة ($)", f"{sales_tot} $")
    col3.metric("⏳ طلبات بانتظار التسليم", f"{pending} طلب")
    col4.metric("⚙️ مواد تحت التصنيع (WIP)", f"{wip} $")
    st.success("👋 أهلاً بك في منظومة العارف ERP السحابية — تم تفعيل شجرة الحسابات وشجرة المواد بنجاح.")

elif menu == "🌳 شجرة الحسابات ومراكز الكلفة":
    st.subheader("➕ إضافة حساب فرعي جديد إلى الدليل المحاسبي")
    c1, c2, c3 = st.columns(3)
    acc_code = c1.text_input("رقم الحساب (مثال: 1104)")
    acc_name = c2.text_input("اسم الحساب (مثال: زبائن دمشق)")
    parent_grp = c3.selectbox("الحساب الرئيسي الأب", ["1 - الأصول", "11 - الأصول المتداولة", "2 - الخصوم", "3 - المصاريف", "4 - الإيرادات"])
    c4, c5 = st.columns(2)
    acc_type = c4.selectbox("الحساب الختامي", ["ميزانية", "أرباح وخسائر"])
    cost_c = c5.selectbox("مركز الكلفة الافتراضي (اختياري)", ["عام", "الإدارة", "المبيعات", "المشتريات", "خط الإنتاج", "فرع المول"])
    if st.button("💾 حفظ الحساب في الشجرة") and acc_code and acc_name:
        conn = sqlite3.connect("al_aref_erp.db")
        conn.execute("INSERT OR REPLACE INTO chart_of_accounts VALUES (?,?,?,?,?)", (acc_code, acc_name, parent_grp, acc_type, cost_c))
        conn.commit()
        conn.close()
        st.success(f"تمت إضافة الحساب ({acc_code} - {acc_name}) إلى شجرة الحسابات!")
    
    st.subheader("📑 الدليل المحاسبي الكامل (شجرة الحسابات)")
    conn = sqlite3.connect("al_aref_erp.db")
    df_acc = pd.read_sql_query("SELECT acc_code AS رمز_الحساب, acc_name AS اسم_الحساب, parent_group AS المجموعة_الرئيسية, acc_type AS القائمة_الختامية, cost_center AS مركز_الكلفة FROM chart_of_accounts ORDER BY acc_code", conn)
    conn.close()
    st.dataframe(df_acc, use_container_width=True)

elif menu == "📂 شجرة المواد والتصنيفات":
    tab1, tab2 = st.tabs(["📦 تعريف بطاقة مادة جديدة", "🗂️ إدارة مجموعات وتصنيفات الشجرة"])
    with tab1:
        conn = sqlite3.connect("al_aref_erp.db")
        cats = [r[0] for r in conn.execute("SELECT cat_name FROM item_categories ORDER BY cat_code").fetchall()]
        conn.close()
        
        c1, c2, c3 = st.columns(3)
        i_code = c1.text_input("رمز المادة (الباركود)", placeholder="مثال: 03-001")
        i_name = c2.text_input("اسم المادة الكامل")
        i_cat = c3.selectbox("التصنيف في شجرة المواد", cats)
        
        c4, c5, c6, c7 = st.columns(4)
        i_unit = c4.selectbox("وحدة القياس", ["قطعة", "كغ", "متر", "طقم", "كرتونة"])
        i_qty = c5.number_input("الرصيد الافتتاحي", min_value=0, value=0)
        i_cost = c6.number_input("سعر التكلفة ($)", min_value=0.0, value=0.0)
        i_sell = c7.number_input("سعر المبيع ($)", min_value=0.0, value=0.0)
        
        if st.button("💾 حفظ المادة في الشجرة والمستودع") and i_code and i_name:
            conn = sqlite3.connect("al_aref_erp.db")
            conn.execute("INSERT OR REPLACE INTO company_stock VALUES (?,?,?,?,?,?,?)", (i_code, i_name, i_cat, i_unit, i_qty, i_cost, i_sell))
            conn.commit()
            conn.close()
            st.success(f"تم تعريف المادة ({i_name}) وربطها بتصنيف ({i_cat}) بنجاح!")
            
    with tab2:
        c_a, c_b = st.columns(2)
        new_c_code = c_a.text_input("رمز المجموعة الجديدة (مثال: 05)")
        new_c_name = c_b.text_input("اسم المجموعة (مثال: 05 - الإكسسوارات)")
        if st.button("➕ إضافة مجموعة جديدة للشجرة") and new_c_code and new_c_name:
            conn = sqlite3.connect("al_aref_erp.db")
            conn.execute("INSERT OR REPLACE INTO item_categories VALUES (?,?)", (new_c_code, f"{new_c_code} - {new_c_name}"))
            conn.commit()
            conn.close()
            st.success("تمت إضافة المجموعة الجديدة لشجرة المواد!")

    st.subheader("🌳 دليل المواد المصنّف حسب الشجرة")
    conn = sqlite3.connect("al_aref_erp.db")
    df_items = pd.read_sql_query("SELECT category AS المجموعة, item_code AS الرمز, item_name AS اسم_المادة, unit AS الوحدة, qty AS الرصيد, cost_price AS التكلفة, sell_price AS سعر_المبيع FROM company_stock ORDER BY category, item_code", conn)
    conn.close()
    st.dataframe(df_items, use_container_width=True)

elif menu == "💰 الصندوق والعملات":
    conn = sqlite3.connect("al_aref_erp.db")
    acc_list = [f"{r[0]} - {r[1]}" for r in conn.execute("SELECT acc_code, acc_name FROM chart_of_accounts WHERE LENGTH(acc_code) >= 4 ORDER BY acc_code").fetchall()]
    conn.close()
    
    c1, c2, c3 = st.columns(3)
    cash_in = c1.number_input("مقبوض (+)", min_value=0.0)
    cash_out = c2.number_input("مدفوع (-)", min_value=0.0)
    curr = c3.selectbox("العملة", ["USD ($)", "SYP (ل.س)"])
    c4, c5, c6 = st.columns(3)
    rate = c4.number_input("سعر الصرف", value=1.0 if curr == "USD ($)" else 13000.0)
    acc = c5.selectbox("الحساب المقابل (من الشجرة)", acc_list if acc_list else ["1103 - العملاء"])
 
