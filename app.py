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
    c.execute("CREATE TABLE IF NOT EXISTS consignment_stock (id INTEGER PRIMARY KEY AUTOINCREMENT, item_code TEXT, customer_name TEXT, qty INTEGER)")
    c.execute("CREATE TABLE IF NOT EXISTS cash_journal (id INTEGER PRIMARY KEY AUTOINCREMENT, tx_date TEXT, cash_in REAL, cash_out REAL, currency TEXT, rate REAL, usd_net REAL, account_name TEXT, cost_center TEXT, notes TEXT)")
    try: c.execute("ALTER TABLE cash_journal ADD COLUMN cost_center TEXT DEFAULT 'عام'")
    except: pass
    c.execute("CREATE TABLE IF NOT EXISTS sales_lines (id INTEGER PRIMARY KEY AUTOINCREMENT, customer_name TEXT, item_name TEXT, qty INTEGER, price REAL, total REAL, is_delivered INTEGER, promo TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS stage_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, order_no TEXT, product TEXT, stage_num INTEGER, worker TEXT, hours REAL, rate REAL, overhead REAL, total_cost REAL, status TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS shipping_archive (id INTEGER PRIMARY KEY AUTOINCREMENT, ship_date TEXT, inv_ref TEXT, customer TEXT, company TEXT, waybill TEXT, img_ok INTEGER)")
    c.execute("CREATE TABLE IF NOT EXISTS transfers_log (id INTEGER PRIMARY KEY AUTOINCREMENT, tr_date TEXT, tr_type TEXT, from_loc TEXT, to_loc TEXT, item_or_curr TEXT, amount REAL, notes TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS item_movements (id INTEGER PRIMARY KEY AUTOINCREMENT, mov_date TEXT, item_code TEXT, item_name TEXT, mov_type TEXT, qty_in INTEGER, qty_out INTEGER, ref_note TEXT)")
    default_accs = [
        ("1", "الأصول والموجودات", "رئيسي", "ميزانية", "عام"),
        ("1101", "الصندوق الرئيسي دولار ($)", "1 - الأصول", "ميزانية", "الإدارة"),
        ("1102", "الصندوق الرئيسي ليرة سورية (ل.س)", "1 - الأصول", "ميزانية", "الإدارة"),
        ("1103", "العملاء والذمم المدينة", "1 - الأصول", "ميزانية", "المبيعات"),
        ("2101", "الموردون والذمم الدائنة", "2 - الخصوم", "ميزانية", "المشتريات"),
        ("3101", "مصاريف الكهرباء والوقود والآلات", "3 - المصاريف", "أرباح وخسائر", "خط الإنتاج"),
        ("3102", "رواتب وأجور العمال", "3 - المصاريف", "أرباح وخسائر", "خط الإنتاج"),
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
qty_only = st.sidebar.checkbox("📦 وضع ضبط الكميات فقط (إخفاء الأسعار)", value=False)
menu = st.sidebar.radio("اختر القسم:", [
    "🏠 لوحة التحكم الرئيسية",
    "🌳 شجرة الحسابات ومراكز الكلفة",
    "📂 شجرة المواد والتصنيفات",
    "📊 حركة مادة وجرد المخزون",
    "🔄 المناقلات (مستودعات وصناديق)",
    "💰 الصندوق والعملات",
    "🧾 المبيعات والعروض والواتساب",
    "🚚 المشتريات وتوزيع المصاريف",
    "📦 المستودعات وبضاعة الأمانة",
    "⚙️ التصنيع والعمال (1-10)",
    "🛒 نقاط البيع للمولات (POS)",
    "🗂️ أرشيف إشعارات الشحن",
    "💾 النسخ الاحتياطي والاستعادة"
])

st.markdown(f'<div class="main-header">{menu}</div>', unsafe_allow_html=True)

if menu == "🏠 لوحة التحكم الرئيسية":
    conn = sqlite3.connect("al_aref_erp.db")
    c = conn.cursor()
    total_items = c.execute("SELECT COUNT(*) FROM company_stock").fetchone()[0]
    total_qty = c.execute("SELECT IFNULL(SUM(qty),0) FROM company_stock").fetchone()[0]
    cons_qty = c.execute("SELECT IFNULL(SUM(qty),0) FROM consignment_stock").fetchone()[0]
    cash_bal = round(c.execute("SELECT IFNULL(SUM(usd_net),0) FROM cash_journal").fetchone()[0], 2)
    conn.close()
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📂 عدد الأصناف المعرّفة", f"{total_items} صنف")
    col2.metric("🏢 إجمالي القطع بالمستودع", f"{total_qty} قطعة")
    col3.metric("🤝 بضاعة أمانة بالخارج", f"{cons_qty} قطعة")
    if not qty_only:
        col4.metric("💰 رصيد الصندوق ($)", f"{cash_bal} $")
    st.success("👋 أهلاً بك في منظومة العارف ERP السحابية — تم تفعيل حركة المواد، المناقلات، وضع الكميات فقط، والنسخ الاحتياطي.")
elif menu == "🌳 شجرة الحسابات ومراكز الكلفة":
    st.subheader("➕ إضافة حساب فرعي جديد إلى الدليل المحاسبي")
    c1, c2, c3 = st.columns(3)
    acc_code = c1.text_input("رقم الحساب (مثال: 1104)")
    acc_name = c2.text_input("اسم الحساب (مثال: زبائن دمشق)")
    parent_grp = c3.selectbox("الحساب الرئيسي الأب", ["1 - الأصول", "2 - الخصوم", "3 - المصاريف", "4 - الإيرادات"])
    c4, c5 = st.columns(2)
    acc_type = c4.selectbox("الحساب الختامي", ["ميزانية", "أرباح وخسائر"])
    cost_c = c5.selectbox("مركز الكلفة الافتراضي", ["عام", "الإدارة", "المبيعات", "المشتريات", "خط الإنتاج", "فرع المول"])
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
    tab1, tab2, tab3 = st.tabs(["📦 تعريف بطاقة مادة جديدة", "✏️ تعديل أو حذف مادة", "🗂️ إدارة مجموعات وتصنيفات الشجرة"])
    with tab1:
        conn = sqlite3.connect("al_aref_erp.db")
        cats = [r[0] for r in conn.execute("SELECT cat_name FROM item_categories ORDER BY cat_code").fetchall()]
        conn.close()
        c1, c2, c3 = st.columns(3)
        i_code = c1.text_input("رمز المادة (الباركود)", placeholder="مثال: 03-001")
        i_name = c2.text_input("اسم المادة الكامل")
        i_cat = c3.selectbox("التصنيف في شجرة المواد", cats)
        c4, c5 = st.columns(2)
        i_unit = c4.selectbox("وحدة القياس", ["قطعة", "كغ", "متر", "طقم", "كرتونة"])
        i_qty = c5.number_input("الرصيد الافتتاحي", min_value=0, value=0)
        i_cost, i_sell = 0.0, 0.0
        if not qty_only:
            c6, c7 = st.columns(2)
            i_cost = c6.number_input("سعر التكلفة ($)", min_value=0.0, value=0.0)
            i_sell = c7.number_input("سعر المبيع ($)", min_value=0.0, value=0.0)
        if st.button("💾 حفظ المادة في الشجرة والمستودع") and i_code and i_name:
            conn = sqlite3.connect("al_aref_erp.db")
            conn.execute("INSERT OR REPLACE INTO company_stock VALUES (?,?,?,?,?,?,?)", (i_code, i_name, i_cat, i_unit, i_qty, i_cost, i_sell))
            if i_qty > 0:
                conn.execute("INSERT INTO item_movements (mov_date, item_code, item_name, mov_type, qty_in, qty_out, ref_note) VALUES (?,?,?,?,?,?,?)", (datetime.now().strftime("%Y-%m-%d"), i_code, i_name, "رصيد افتتاحي", i_qty, 0, "إدخال أول المدة"))
            conn.commit()
            conn.close()
            st.success(f"تم تعريف المادة ({i_name}) وربطها بتصنيف ({i_cat}) بنجاح!")

    with tab2:
        conn = sqlite3.connect("al_aref_erp.db")
        all_items = conn.execute("SELECT item_code, item_name, category, unit, qty, cost_price, sell_price FROM company_stock ORDER BY item_code").fetchall()
        cats = [r[0] for r in conn.execute("SELECT cat_name FROM item_categories ORDER BY cat_code").fetchall()]
        conn.close()
        if all_items:
            item_map = {f"{r[0]} - {r[1]}": r for r in all_items}
            sel_label = st.selectbox("اختر المادة المراد تعديلها أو حذفها:", list(item_map.keys()))
            cur_item = item_map[sel_label]
            ec1, ec2, ec3 = st.columns(3)
            new_code = ec1.text_input("تعديل الرمز (الباركود)", value=cur_item[0])
            new_name = ec2.text_input("تعديل اسم المادة", value=cur_item[1])
            cat_idx = cats.index(cur_item[2]) if cur_item[2] in cats else 0
            new_cat = ec3.selectbox("تعديل التصنيف", cats, index=cat_idx)
            ec4, ec5 = st.columns(2)
            units_list = ["قطعة", "كغ", "متر", "طقم", "كرتونة"]
            u_idx = units_list.index(cur_item[3]) if cur_item[3] in units_list else 0
            new_unit = ec4.selectbox("تعديل الوحدة", units_list, index=u_idx)
            new_qty = ec5.number_input("تعديل الرصيد", min_value=0, value=int(cur_item[4]))
            new_cost, new_sell = float(cur_item[5]), float(cur_item[6])
            if not qty_only:
                ec6, ec7 = st.columns(2)
                new_cost = ec6.number_input("تعديل التكلفة ($)", min_value=0.0, value=float(cur_item[5]))
                new_sell = ec7.number_input("تعديل سعر المبيع ($)", min_value=0.0, value=float(cur_item[6]))
            b1, b2 = st.columns(2)
            if b1.button("✅ حفظ التعديلات على المادة") and new_code and new_name:
                conn = sqlite3.connect("al_aref_erp.db")
                conn.execute("DELETE FROM company_stock WHERE item_code=?", (cur_item[0],))
                conn.execute("INSERT INTO company_stock VALUES (?,?,?,?,?,?,?)", (new_code, new_name, new_cat, new_unit, new_qty, new_cost, new_sell))
                conn.commit()
                conn.close()
                st.success(f"تم تحديث بيانات المادة ({new_code} - {new_name}) بنجاح!")
                st.rerun()
            if b2.button("🗑️ حذف هذه المادة نهائياً"):
                conn = sqlite3.connect("al_aref_erp.db")
                conn.execute("DELETE FROM company_stock WHERE item_code=?", (cur_item[0],))
                conn.commit()
                conn.close()
                st.warning(f"تم حذف المادة ({cur_item[1]}) من الدليل.")
                st.rerun()
        else:
            st.info("لا توجد مواد مسجلة للتعديل حالياً.")

    with tab3:
        c_a, c_b = st.columns(2)
        new_c_code = c_a.text_input("رمز المجموعة الجديدة (مثال: 05)")
        new_c_name = c_b.text_input("اسم المجموعة (مثال: الإكسسوارات)")
        if st.button("➕ إضافة مجموعة جديدة للشجرة") and new_c_code and new_c_name:
            conn = sqlite3.connect("al_aref_erp.db")
            conn.execute("INSERT OR REPLACE INTO item_categories VALUES (?,?)", (new_c_code, f"{new_c_code} - {new_c_name}"))
            conn.commit()
            conn.close()
            st.success("تمت إضافة المجموعة الجديدة لشجرة المواد!")

    st.subheader("🌳 دليل المواد المصنّف حسب الشجرة")
    conn = sqlite3.connect("al_aref_erp.db")
    q_cols = "category AS المجموعة, item_code AS الرمز, item_name AS اسم_المادة, unit AS الوحدة, qty AS الرصيد" if qty_only else "category AS المجموعة, item_code AS الرمز, item_name AS اسم_المادة, unit AS الوحدة, qty AS الرصيد, cost_price AS التكلفة, sell_price AS سعر_المبيع"
    df_items = pd.read_sql_query(f"SELECT {q_cols} FROM company_stock ORDER BY category, item_code", conn)
    conn.close()
    st.dataframe(df_items, use_container_width=True)
elif menu == "📊 حركة مادة وجرد المخزون":
    tab_mov, tab_inv = st.tabs(["🔍 بحث وحركة مادة تفصيلية", "📋 الجرد الشامل للمخزون"])
    with tab_mov:
        conn = sqlite3.connect("al_aref_erp.db")
        items_df = pd.read_sql_query("SELECT item_code, item_name, category, qty FROM company_stock ORDER BY item_code", conn)
        conn.close()
        search_q = st.text_input("🔎 ابحثي عن المادة بالاسم أو الرمز (الباركود):", placeholder="اكتبي مثلاً: غاز أو SS023")
        if not items_df.empty:
            filtered_df = items_df[items_df["item_name"].str.contains(search_q, case=False, na=False) | items_df["item_code"].str.contains(search_q, case=False, na=False)] if search_q else items_df
            opts = [f"{r['item_code']} - {r['item_name']}" for _, r in filtered_df.iterrows()]
            if opts:
                chosen = st.selectbox("اختاري المادة لعرض بطاقة حركتها وجردها:", opts)
                sel_code = chosen.split(" - ")[0]
                sel_name = chosen.split(" - ")[1]
                conn = sqlite3.connect("al_aref_erp.db")
                curr_stock = conn.execute("SELECT qty FROM company_stock WHERE item_code=?", (sel_code,)).fetchone()[0]
                cons_qty = conn.execute("SELECT IFNULL(SUM(qty),0) FROM consignment_stock WHERE item_code=?", (sel_code,)).fetchone()[0]
                df_m = pd.read_sql_query("SELECT mov_date AS التاريخ, mov_type AS نوع_الحركة, qty_in AS وارد, qty_out AS صادر, ref_note AS البيان_والمرجع FROM item_movements WHERE item_code=? OR item_name=? ORDER BY id ASC", conn, params=(sel_code, sel_name))
                conn.close()
                m1, m2, m3 = st.columns(3)
                m1.metric("🏢 الرصيد في مستودع الشركة", f"{curr_stock} قطعة")
                m2.metric("🤝 بضاعة أمانة لدى الزبائن", f"{cons_qty} قطعة")
                m3.metric("📦 إجمالي الملكية الكلي", f"{curr_stock + cons_qty} قطعة")
                st.subheader(f"📑 سجل الحركات التفصيلي للمادة ({chosen})")
                st.dataframe(df_m, use_container_width=True) if not df_m.empty else st.info("لا توجد حركات مسجلة لهذه المادة بعد.")
            else:
                st.warning("لا توجد مادة مطابقة لكلمة البحث.")
    with tab_inv:
        conn = sqlite3.connect("al_aref_erp.db")
        df_inv = pd.read_sql_query("SELECT c.category AS التصنيف, c.item_code AS الرمز, c.item_name AS اسم_المادة, c.unit AS الوحدة, c.qty AS رصيد_المستودع, IFNULL(SUM(s.qty),0) AS بضاعة_الأمانة, (c.qty + IFNULL(SUM(s.qty),0)) AS الإجمالي_الكمي FROM company_stock c LEFT JOIN consignment_stock s ON c.item_code = s.item_code GROUP BY c.item_code ORDER BY c.category, c.item_code", conn)
        conn.close()
        if not df_inv.empty:
            st.metric("📦 إجمالي عدد القطع في الشركة والأمانات", f"{int(df_inv['الإجمالي_الكمي'].sum())} قطعة")
            st.dataframe(df_inv, use_container_width=True)

elif menu == "🔄 المناقلات (مستودعات وصناديق)":
    tab_st, tab_cs = st.tabs(["📦 مناقلة بضاعة بين المستودعات", "💵 مناقلة مالية بين الصناديق"])
    with tab_st:
        conn = sqlite3.connect("al_aref_erp.db")
        items_df = pd.read_sql_query("SELECT item_code, item_name, qty FROM company_stock", conn)
        conn.close()
        item_opts = [f"{r['item_code']} - {r['item_name']} (المتوفر: {r['qty']})" for _, r in items_df.iterrows()]
        c1, c2, c3 = st.columns(3)
        sel_item = c1.selectbox("اختر المادة المراد نقلها", item_opts if item_opts else ["لا توجد مواد"])
        from_w = c2.selectbox("من مستودع", ["المستودع الرئيسي", "فرع المول", "مستودع خط الإنتاج"])
        to_w = c3.selectbox("إلى مستودع", ["فرع المول", "مستودع خط الإنتاج", "المستودع الرئيسي"])
        tr_qty = st.number_input("الكمية المنقولة", min_value=1, value=1)
        tr_note = st.text_input("ملاحظات سند المناقلة المستودعية")
        if st.button("✅ تنفيذ واعتماد المناقلة المستودعية") and item_opts:
            icode = sel_item.split(" - ")[0]
            iname = sel_item.split(" - ")[1].split(" (")[0]
            conn = sqlite3.connect("al_aref_erp.db")
            conn.execute("INSERT INTO transfers_log (tr_date, tr_type, from_loc, to_loc, item_or_curr, amount, notes) VALUES (?,?,?,?,?,?,?)", (datetime.now().strftime("%Y-%m-%d"), "مناقلة مستودعية", from_w, to_w, f"{icode} - {iname}", tr_qty, tr_note))
            conn.execute("INSERT INTO item_movements (mov_date, item_code, item_name, mov_type, qty_in, qty_out, ref_note) VALUES (?,?,?,?,?,?,?)", (datetime.now().strftime("%Y-%m-%d"), icode, iname, f"مناقلة ({from_w} ⬅️ {to_w})", tr_qty, tr_qty, tr_note))
            conn.commit()
            conn.close()
            st.success(f"تم تسجيل سند مناقلة ({tr_qty}) من ({iname}) من {from_w} إلى {to_w} بنجاح!")
    with tab_cs:
        c1, c2, c3 = st.columns(3)
        from_c = c1.selectbox("من صندوق", ["الصندوق الرئيسي دولار ($)", "الصندوق الرئيسي ليرة (ل.س)", "صندوق فرع المول"])
        to_c = c2.selectbox("إلى صندوق / عهدة", ["صندوق فرع المول", "عهدة المشتريات", "الصندوق الرئيسي دولار ($)"])
        tr_curr = c3.selectbox("العملة المنقولة", ["USD ($)", "SYP (ل.س)"])
        tr_amt = st.number_input("المبلغ المحوّل", min_value=1.0, value=100.0)
        c_note = st.text_input("بيان التحويل المالي")
        if st.button("💸 تنفيذ المناقلة المالية") and from_c != to_c:
            conn = sqlite3.connect("al_aref_erp.db")
            conn.execute("INSERT INTO transfers_log (tr_date, tr_type, from_loc, to_loc, item_or_curr, amount, notes) VALUES (?,?,?,?,?,?,?)", (datetime.now().strftime("%Y-%m-%d"), "مناقلة مالية", from_c, to_c, tr_curr, tr_amt, c_note))
            conn.commit()
            conn.close()
            st.success("تم تحويل المبلغ بنجاح!")
    st.subheader("📑 سجل المناقلات المعتمدة")
    conn = sqlite3.connect("al_aref_erp.db")
    df_tr = pd.read_sql_query("SELECT id AS رقم_السند, tr_date AS التاريخ, tr_type AS النوع, from_loc AS من, to_loc AS إلى, item_or_curr AS البيان_والمادة, amount AS الكمية_أو_المبلغ, notes AS ملاحظات FROM transfers_log ORDER BY id DESC", conn)
    conn.close()
    st.dataframe(df_tr, use_container_width=True)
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
    cc = c6.selectbox("مركز الكلفة", ["عام", "الإدارة", "المبيعات", "المشتريات", "خط الإنتاج"])
    note = st.text_input("البيان")
    if st.button("✅ ترحيل الحركة للصندوق"):
        usd_eq = (cash_in - cash_out) if curr == "USD ($)" else ((cash_in - cash_out) / rate)
        conn = sqlite3.connect("al_aref_erp.db")
        conn.execute("INSERT INTO cash_journal (tx_date, cash_in, cash_out, currency, rate, usd_net, account_name, cost_center, notes) VALUES (?,?,?,?,?,?,?,?,?)", (datetime.now().strftime("%Y-%m-%d"), cash_in, cash_out, curr, rate, usd_eq, acc, cc, note))
        conn.commit()
        conn.close()
        st.success("تم ترحيل الحركة للصندوق!")
    conn = sqlite3.connect("al_aref_erp.db")
    df = pd.read_sql_query("SELECT id AS السند, tx_date AS التاريخ, cash_in AS مقبوض, cash_out AS مدفوع, currency AS العملة, ROUND(usd_net,2) AS المعادل_بالدولار, account_name AS الحساب, cost_center AS مركز_الكلفة FROM cash_journal ORDER BY id DESC", conn)
    conn.close()
    st.dataframe(df, use_container_width=True)

elif menu == "🧾 المبيعات والعروض والواتساب":
    cust = st.text_input("اسم الزبون", value="شركة الأمل للتجارة")
    phone = st.text_input("رقم واتساب الزبون", value="963900000000")
    prev_bal = 0.0 if qty_only else st.number_input("الرصيد السابق المدوّر ($)", value=0.0)
    c1, c2, c3 = st.columns(3)
    item = c1.text_input("اسم المادة")
    qty = c2.number_input("الكمية", min_value=1, value=1)
    price = 0.0 if qty_only else c3.number_input("السعر ($)", min_value=0.0, value=0.0)
    deliv = st.checkbox("تم التسليم ✓ (يخصم الكمية من المستودع ويسجلها في حركة المادة)", value=True)
    if st.button("✅ حفظ السطر في الفاتورة") and item:
        tot = qty * price
        conn = sqlite3.connect("al_aref_erp.db")
        conn.execute("INSERT INTO sales_lines (customer_name, item_name, qty, price, total, is_delivered, promo) VALUES (?,?,?,?,?,?,?)", (cust, item, qty, price, tot, 1 if deliv else 0, "بيع / تسليم"))
        if deliv:
            conn.execute("UPDATE company_stock SET qty=qty-? WHERE item_name=?", (qty, item))
            conn.execute("INSERT INTO item_movements (mov_date, item_code, item_name, mov_type, qty_in, qty_out, ref_note) VALUES (?,?,?,?,?,?,?)", (datetime.now().strftime("%Y-%m-%d"), "-", item, "مبيعات / تسليم (إخراج)", 0, qty, f"للزبون: {cust}"))
        conn.commit()
        conn.close()
        st.success("تم حفظ السطر وتحديث رصيد وحركة المادة!")
    conn = sqlite3.connect("al_aref_erp.db")
    df = pd.read_sql_query("SELECT item_name AS المادة, qty AS الكمية, price AS السعر, total AS الإجمالي, is_delivered AS مُسلّم FROM sales_lines WHERE customer_name=?", conn, params=(cust,))
    conn.close()
    if not df.empty:
        st.dataframe(df, use_container_width=True)
        msg = f"مرحباً {cust}، مرفق تفاصيل إرسالية الكميات من شركة العارف:\n"
        for _, r in df.iterrows():
            msg += f"- {r['المادة']} (الكمية: {r['الكمية']})\n"
        st.markdown(f"[📲 اضغط هنا لإرسال الإرسالية عبر واتساب](https://wa.me{phone}?text={urllib.parse.quote(msg)})")

elif menu == "🚚 المشتريات وتوزيع المصاريف":
    c1, c2 = st.columns(2)
    p_code = c1.text_input("رمز المادة")
    p_name = c2.text_input("اسم المادة")
    c3, c4, c5 = st.columns(3)
    p_qty = c3.number_input("الكمية المشتراة", min_value=1, value=10)
    p_price = 0.0 if qty_only else c4.number_input("سعر الشراء الأساسي ($)", value=0.0)
    p_exp = 0.0 if qty_only else c5.number_input("مصاريف الشحن والجمرك ($)", value=0.0)
    if st.button("💾 حفظ الإدخال للمستودع") and p_code and p_name:
        net_unit = round(((p_qty * p_price) + p_exp) / p_qty, 2) if p_qty > 0 else 0.0
        conn = sqlite3.connect("al_aref_erp.db")
        cur = conn.cursor()
        ex = cur.execute("SELECT qty FROM company_stock WHERE item_code=?", (p_code,)).fetchone()
        if ex:
            cur.execute("UPDATE company_stock SET qty=qty+?, cost_price=? WHERE item_code=?", (p_qty, net_unit, p_code))
        else:
            cur.execute("INSERT INTO company_stock VALUES (?,?,?,?,?,?,?)", (p_code, p_name, "01 - المواد الأولية والخامات", "قطعة", p_qty, net_unit, net_unit * 1.2))
        cur.execute("INSERT INTO item_movements (mov_date, item_code, item_name, mov_type, qty_in, qty_out, ref_note) VALUES (?,?,?,?,?,?,?)", (datetime.now().strftime("%Y-%m-%d"), p_code, p_name, "مشتريات / توريد (إدخال)", p_qty, 0, "سند إدخال مشتريات"))
        conn.commit()
        conn.close()
        st.success(f"تم الإدخال للمستودع وتسجيل الحركة ({p_qty} قطعة)!")
elif menu == "📦 المستودعات وبضاعة الأمانة":
    act = st.selectbox("نوع الحركة", ["إدخال لمستودع الشركة (+)", "إرسال بضاعة أمانة لزبون"])
    c1, c2, c3 = st.columns(3)
    code = c1.text_input("رمز المادة")
    name = c2.text_input("اسم المادة")
    qty = c3.number_input("الكمية", min_value=1, value=10)
    cust_a = st.text_input("اسم زبون الأمانة")
    if st.button("✅ تنفيذ الحركة المستودعية") and code:
        conn = sqlite3.connect("al_aref_erp.db")
        if act == "إدخال لمستودع الشركة (+)":
            ex = conn.execute("SELECT qty FROM company_stock WHERE item_code=?", (code,)).fetchone()
            if ex: conn.execute("UPDATE company_stock SET qty=qty+? WHERE item_code=?", (qty, code))
            else: conn.execute("INSERT INTO company_stock VALUES (?,?,?,?,?,?,?)", (code, name, "03 - المنتجات الجاهزة للبيع", "قطعة", qty, 0.0, 0.0))
            conn.execute("INSERT INTO item_movements (mov_date, item_code, item_name, mov_type, qty_in, qty_out, ref_note) VALUES (?,?,?,?,?,?,?)", (datetime.now().strftime("%Y-%m-%d"), code, name, "إدخال مستودعي", qty, 0, "إدخال مباشر"))
        else:
            conn.execute("UPDATE company_stock SET qty=qty-? WHERE item_code=?", (qty, code))
            conn.execute("INSERT INTO consignment_stock (item_code, customer_name, qty) VALUES (?,?,?)", (code, cust_a, qty))
            conn.execute("INSERT INTO item_movements (mov_date, item_code, item_name, mov_type, qty_in, qty_out, ref_note) VALUES (?,?,?,?,?,?,?)", (datetime.now().strftime("%Y-%m-%d"), code, name, "إرسال بضاعة أمانة", 0, qty, f"أمانة لدى: {cust_a}"))
        conn.commit()
        conn.close()
        st.success("تم تحديث الأرصدة وحركة المادة!")
    conn = sqlite3.connect("al_aref_erp.db")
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
    ovh = st.number_input("مواد ومصاريف المرحلة ($)", value=0.0)
    st_stat = st.selectbox("حالة المرحلة", ["مكتملة (انتقلت للمرحلة التالية)", "متوقفة لنقص مواد (تحت التصنيع WIP)"])
    if st.button("✅ تسجيل المرحلة واحتساب الكلفة والراتب") and prod and wrk:
        tot_c = (hrs * h_rate) + ovh
        conn = sqlite3.connect("al_aref_erp.db")
        conn.execute("INSERT INTO stage_logs (order_no, product, stage_num, worker, hours, rate, overhead, total_cost, status) VALUES (?,?,?,?,?,?,?,?,?)", (ord_no, prod, stg, wrk, hrs, h_rate, ovh, tot_c, st_stat))
        conn.commit()
        conn.close()
        st.success("تم تسجيل المرحلة وتحديث راتب العامل!")
    conn = sqlite3.connect("al_aref_erp.db")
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
        st.success(f"الباقي للزبون: {chg_u} $ أو {int(chg_u * ex_r):,} ل.س") if chg_u >= 0 else st.error(f"المبلغ ناقص: {abs(chg_u)} $")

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

elif menu == "💾 النسخ الاحتياطي والاستعادة":
    st.subheader("📥 تحميل نسخة احتياطية كاملة إلى جهازك")
    with open("al_aref_erp.db", "rb") as f:
        st.download_button(label="⬇️ تحميل ملف قاعدة البيانات الآن", data=f, file_name="al_aref_backup.db")
    uploaded_db = st.file_uploader("📤 استعادة نسخة احتياطية (.db):", type=["db"])
    if uploaded_db is not None and st.button("⚠️ استعادة البيانات"):
        with open("al_aref_erp.db", "wb") as f: f.write(uploaded_db.getbuffer())
        st.success("تمت الاستعادة بنجاح!")
