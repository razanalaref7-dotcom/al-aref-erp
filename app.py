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
    [data-testid="stSidebar"] * { color: white !important; font-size: 19px !important; }
</style>
""", unsafe_allow_html=True)

def init_db():
    conn = sqlite3.connect("al_aref_erp.db")
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS cash_journal (id INTEGER PRIMARY KEY AUTOINCREMENT, tx_date TEXT, cash_in REAL, cash_out REAL, currency TEXT, rate REAL, usd_net REAL, account_name TEXT, notes TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS company_stock (item_code TEXT PRIMARY KEY, item_name TEXT, qty INTEGER, cost_price REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS consignment_stock (id INTEGER PRIMARY KEY AUTOINCREMENT, item_code TEXT, customer_name TEXT, qty INTEGER)")
    c.execute("CREATE TABLE IF NOT EXISTS sales_lines (id INTEGER PRIMARY KEY AUTOINCREMENT, customer_name TEXT, item_name TEXT, qty INTEGER, price REAL, total REAL, is_delivered INTEGER, promo TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS stage_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, order_no TEXT, product TEXT, stage_num INTEGER, worker TEXT, hours REAL, rate REAL, overhead REAL, total_cost REAL, status TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS shipping_archive (id INTEGER PRIMARY KEY AUTOINCREMENT, ship_date TEXT, inv_ref TEXT, customer TEXT, company TEXT, waybill TEXT, img_ok INTEGER)")
    conn.commit()
    conn.close()

init_db()

st.sidebar.markdown("## 🏢 العارف ERP\nللمحاسبة والمستودعات والتصنيع")
menu = st.sidebar.radio("اختر القسم:", [
    "🏠 لوحة التحكم الرئيسية",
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
    st.success("👋 أهلاً بك في منظومة العارف ERP السحابية — جميع الشاشات مربوطة بقاعدة بيانات واحدة.")

elif menu == "💰 الصندوق والعملات":
    c1, c2, c3 = st.columns(3)
    cash_in = c1.number_input("مقبوض (+)", min_value=0.0)
    cash_out = c2.number_input("مدفوع (-)", min_value=0.0)
    curr = c3.selectbox("العملة", ["USD ($)", "SYP (ل.س)"])
    rate = st.number_input("سعر الصرف", value=1.0 if curr == "USD ($)" else 13000.0)
    acc = st.text_input("الحساب المقابل (العميل / المورد / المصروف)")
    note = st.text_input("البيان")
    if st.button("✅ ترحيل الحركة للصندوق") and acc:
        usd_eq = (cash_in - cash_out) if curr == "USD ($)" else ((cash_in - cash_out) / rate)
        conn = sqlite3.connect("al_aref_erp.db")
        conn.execute("INSERT INTO cash_journal (tx_date, cash_in, cash_out, currency, rate, usd_net, account_name, notes) VALUES (?,?,?,?,?,?,?,?)", (datetime.now().strftime("%Y-%m-%d"), cash_in, cash_out, curr, rate, usd_eq, acc, note))
        conn.commit()
        conn.close()
        st.success("تم ترحيل الحركة وحساب المعادل بالدولار بنجاح!")
    conn = sqlite3.connect("al_aref_erp.db")
    df = pd.read_sql_query("SELECT id AS السند, tx_date AS التاريخ, cash_in AS مقبوض, cash_out AS مدفوع, currency AS العملة, ROUND(usd_net,2) AS المعادل_بالدولار, account_name AS الحساب FROM cash_journal ORDER BY id DESC", conn)
    conn.close()
    st.dataframe(df, use_container_width=True)

elif menu == "🧾 المبيعات والعروض والواتساب":
    cust = st.text_input("اسم الزبون", value="شركة الأمل للتجارة")
    phone = st.text_input("رقم واتساب الزبون", value="963900000000")
    prev_bal = st.number_input("الرصيد السابق المدوّر ($)", value=1000.0)
    c1, c2, c3 = st.columns(3)
    item = c1.text_input("اسم المادة")
    qty = c2.number_input("الكمية", min_value=1, value=5)
    price = c3.number_input("السعر ($)", min_value=0.0, value=120.0)
    deliv = st.checkbox("تم التسليم ✓ (ارفع الصح لإبقاء السطر محجوزاً بدون ترحيل الذمة)", value=True)
    if st.button("✅ حفظ السطر وتطبيق العروض") and item:
        tot = qty * price
        conn = sqlite3.connect("al_aref_erp.db")
        conn.execute("INSERT INTO sales_lines (customer_name, item_name, qty, price, total, is_delivered, promo) VALUES (?,?,?,?,?,?,?)", (cust, item, qty, price, tot, 1 if deliv else 0, "بيع عادي"))
        if tot >= 500:
            conn.execute("INSERT INTO sales_lines (customer_name, item_name, qty, price, total, is_delivered, promo) VALUES (?,?,?,?,?,?,?)", (cust, "هدية ترويجية مجانية", 1, 0.0, 0.0, 1 if deliv else 0, "🎁 هدية: عرض تشجيعي"))
        conn.commit()
        conn.close()
        st.success("تم حفظ السطر في الفاتورة!")
    conn = sqlite3.connect("al_aref_erp.db")
    df = pd.read_sql_query("SELECT item_name AS المادة, qty AS الكمية, price AS السعر, total AS الإجمالي, is_delivered AS مُسلّم, promo AS العرض FROM sales_lines WHERE customer_name=?", conn, params=(cust,))
    conn.close()
    if not df.empty:
        st.dataframe(df, use_container_width=True)
        deliv_sum = df[df["مُسلّم"] == 1]["الإجمالي"].sum()
        st.info(f"الرصيد السابق: {prev_bal}$ | المُسلّم: {deliv_sum}$ | **الرصيد النهائي المستحق: {prev_bal + deliv_sum}$**")
        with_prices = st.radio("نموذج إرسال الواتساب:", ["فاتورة كاملة بالأسعار", "إرسالية كميات فقط بدون أسعار"])
        msg = f"مرحباً {cust}، مرفق تفاصيل طلبكم من شركة العارف:\n"
        for _, r in df.iterrows():
            msg += f"- {r['المادة']} (الكمية: {r['الكمية']})" + (f" | {r['الإجمالي']}$" if with_prices == "فاتورة كاملة بالأسعار" else "") + "\n"
        st.markdown(f"[📲 اضغط هنا لإرسال الفاتورة عبر واتساب](https://wa.me{phone}?text={urllib.parse.quote(msg)})")

elif menu == "🚚 المشتريات وتوزيع المصاريف":
    c1, c2 = st.columns(2)
    p_code = c1.text_input("رمز المادة")
    p_name = c2.text_input("اسم المادة")
    c3, c4, c5 = st.columns(3)
    p_qty = c3.number_input("الكمية المشتراة", min_value=1, value=100)
    p_price = c4.number_input("سعر الشراء الأساسي ($)", value=10.0)
    p_exp = c5.number_input("مصاريف الشحن والجمرك ($)", value=200.0)
    if st.button("💾 حفظ الفاتورة وتوزيع المصاريف للمستودع") and p_code and p_name:
        net_unit = round(((p_qty * p_price) + p_exp) / p_qty, 2)
        conn = sqlite3.connect("al_aref_erp.db")
        cur = conn.cursor()
        ex = cur.execute("SELECT qty FROM company_stock WHERE item_code=?", (p_code,)).fetchone()
        if ex:
            cur.execute("UPDATE company_stock SET qty=qty+?, cost_price=? WHERE item_code=?", (p_qty, net_unit, p_code))
        else:
            cur.execute("INSERT INTO company_stock VALUES (?,?,?,?)", (p_code, p_name, p_qty, net_unit))
        conn.commit()
        conn.close()
        st.success(f"تم الإدخال للمستودع! التكلفة الصافية للقطعة بعد توزيع المصاريف: {net_unit} $")

elif menu == "📦 المستودعات وبضاعة الأمانة":
    act = st.selectbox("نوع الحركة", ["إدخال لمستودع الشركة (+)", "إرسال بضاعة أمانة لزبون"])
    c1, c2, c3 = st.columns(3)
    code = c1.text_input("رمز المادة")
    name = c2.text_input("اسم المادة")
    qty = c3.number_input("الكمية", min_value=1, value=10)
    cust_a = st.text_input("اسم زبون الأمانة (عند إرسال أمانة فقط)")
    if st.button("✅ تنفيذ الحركة المستودعية") and code:
        conn = sqlite3.connect("al_aref_erp.db")
        if act == "إدخال لمستودع الشركة (+)":
            conn.execute("INSERT OR REPLACE INTO company_stock VALUES (?,?,?,?)", (code, name, qty, 10.0))
        else:
            conn.execute("UPDATE company_stock SET qty=qty-? WHERE item_code=?", (qty, code))
            conn.execute("INSERT INTO consignment_stock (item_code, customer_name, qty) VALUES (?,?,?)", (code, cust_a, qty))
        conn.commit()
        conn.close()
        st.success("تم تحديث الأرصدة المستودعية!")
    inc_cons = st.checkbox("☑ تضمين بضاعة الأمانة في جدول الجرد الشامل")
    conn = sqlite3.connect("al_aref_erp.db")
    if not inc_cons:
        df = pd.read_sql_query("SELECT item_code AS الرمز, item_name AS المادة, qty AS رصيد_الشركة, cost_price AS التكلفة FROM company_stock", conn)
    else:
        df = pd.read_sql_query("SELECT c.item_code AS الرمز, c.item_name AS المادة, c.qty AS رصيد_الشركة, IFNULL(SUM(s.qty),0) AS بضاعة_الأمانة, (c.qty + IFNULL(SUM(s.qty),0)) AS الإجمالي_الكلي FROM company_stock c LEFT JOIN consignment_stock s ON c.item_code = s.item_code GROUP BY c.item_code", conn)
    conn.close()
    st.dataframe(df, use_container_width=True)

elif menu == "⚙️ التصنيع والعمال (1-10)":
    c1, c2, c3 = st.columns(3)
    ord_no = c1.text_input("رقم أمر الإنتاج", value="ORD-101")

    prod = c2.text_input("اسم المنتج")
    stg = c3.slider("رقم المرحلة (1-10)", 1, 10, 1)
    c4, c5, c6 = st.columns(3)
    wrk = c4.text_input("اسم العامل")
    hrs = c5.number_input("ساعات العمل", value=4.0)
    h_rate = c6.number_input("أجر الساعة ($)", value=2.0)
    ovh = st.number_input("مواد ومصاريف المرحلة ($)", value=100.0)
    st_stat = st.selectbox("حالة المرحلة", ["مكتملة (انتقلت للمرحلة التالية)", "متوقفة لنقص مواد (تحت التصنيع WIP)"])
    if st.button("✅ تسجيل المرحلة واحتساب الكلفة والراتب") and prod and wrk:
        tot_c = (hrs * h_rate) + ovh
        conn = sqlite3.connect("al_aref_erp.db")
        conn.execute("INSERT INTO stage_logs (order_no, product, stage_num, worker, hours, rate, overhead, total_cost, status) VALUES (?,?,?,?,?,?,?,?,?)", (ord_no, prod, stg, wrk, hrs, h_rate, ovh, tot_c, st_stat))
        conn.commit()
        conn.close()
        st.success("تم تسجيل المرحلة وتحديث راتب العامل!")
    conn = sqlite3.connect("al_aref_erp.db")
    st.subheader("👷 كشف رواتب العمال المتراكمة من جميع المراحل:")
    df_w = pd.read_sql_query("SELECT worker AS العامل, SUM(hours) AS إجمالي_الساعات, SUM(hours*rate) AS الراتب_المستحق FROM stage_logs GROUP BY worker", conn)
    st.dataframe(df_w, use_container_width=True)
    conn.close()

elif menu == "🛒 نقاط البيع للمولات (POS)":
    c1, c2 = st.columns(2)
    p_item = c1.text_input("اسم الصنف / الباركود")
    p_tot = c2.number_input("قيمة الفاتورة المطلوبة ($)", value=15.0)
    c3, c4, c5 = st.columns(3)
    ex_r = c3.number_input("سعر الصرف اليوم", value=13000.0)
    pay_u = c4.number_input("المدفوع دولار ($)", value=10.0)
    pay_s = c5.number_input("المدفوع ليرة (ل.س)", value=78000.0)
    if st.button("⚡ إنهاء الفاتورة وحساب الفراطة"):
        paid_eq = pay_u + (pay_s / ex_r)
        chg_u = round(paid_eq - p_tot, 2)
        if chg_u >= 0:
            st.success(f"الباقي للزبون (الفراطة): {chg_u} $ أو ما يعادل {int(chg_u * ex_r):,} ل.س")
        else:
            st.error(f"المبلغ المدفوع ناقص بمقدار: {abs(chg_u)} $")

elif menu == "🗂️ أرشيف إشعارات الشحن":
    c1, c2 = st.columns(2)
    inv_r = c1.text_input("رقم الفاتورة", value="INV-101")
    s_cust = c2.text_input("اسم الزبون")
    c3, c4 = st.columns(2)
    comp = c3.text_input("شركة النقل", value="شركة القدموس")
    wayb = c4.text_input("رقم بوليصة الشحن")
    img_ok = st.checkbox("تم تصوير وأرشفة وصل الشحن المختوم ✓", value=True)
    if st.button("💾 حفظ في الأرشيف") and wayb:
        conn = sqlite3.connect("al_aref_erp.db")
        conn.execute("INSERT INTO shipping_archive (ship_date, inv_ref, customer, company, waybill, img_ok) VALUES (?,?,?,?,?,?)", (datetime.now().strftime("%Y-%m-%d"), inv_r, s_cust, comp, wayb, 1 if img_ok else 0))
        conn.commit()
        conn.close()
        st.success("تمت أرشفة إشعار الشحن بنجاح!")
    conn = sqlite3.connect("al_aref_erp.db")
    df_s = pd.read_sql_query("SELECT ship_date AS التاريخ, inv_ref AS الفاتورة, customer AS الزبون, company AS شركة_الشحن, waybill AS البوليصة, img_ok AS صورة_مرفقة FROM shipping_archive ORDER BY id DESC", conn)
    conn.close()
    st.dataframe(df_s, use_container_width=True)
