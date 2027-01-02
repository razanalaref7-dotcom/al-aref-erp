import streamlit as st
import pandas as pd
from datetime import date
from db import run_query, execute_query

st.set_page_config(page_title="العارف ERP المتكامل", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
    .stApp { direction: rtl; text-align: right; }
    .stSidebar { direction: rtl; text-align: right; }
    div[data-testid="stMetricValue"] { direction: ltr; text-align: right; }
    .stDataFrame { direction: rtl; }
    h1, h2, h3, h4, p, label, .stMarkdown { text-align: right !important; }
</style>
""", unsafe_allow_html=True)

st.sidebar.title("🏢 العارف ERP المتكامل")
menu = st.sidebar.radio("القائمة الرئيسية", [
    "📊 لوحة التحكم والمؤشرات",
    "🌳 شجرة الحسابات",
    "💱 العملات وأسعار الصرف",
    "📦 شجرة المواد والمستودعات",
    "🧾 الفواتير (أسلوب الأمين)",
    "📝 سندات القيد اليومية",
    "🏭 التصنيع (BOM)",
    "📑 التقارير والحسابات الختامية"
])

if menu == "📊 لوحة التحكم والمؤشرات":
    st.title("📊 لوحة التحكم الرئيسية - العارف ERP")
    col1, col2, col3, col4 = st.columns(4)
    acc_count = run_query("SELECT COUNT(*) as c FROM accounts")['c'][0]
    item_count = run_query("SELECT COUNT(*) as c FROM items")['c'][0]
    inv_count = run_query("SELECT COUNT(*) as c FROM invoices")['c'][0]
    entry_count = run_query("SELECT COUNT(*) as c FROM journal_entries")['c'][0]
    col1.metric("عدد الحسابات", acc_count)
    col2.metric("عدد المواد", item_count)
    col3.metric("عدد الفواتير", inv_count)
    col4.metric("سندات القيد", entry_count)
    st.divider()
    st.subheader("آخر الفواتير المسجلة")
    recent_inv = run_query("""
        SELECT i.invoice_type AS "النوع", i.invoice_number AS "الرقم", i.invoice_date AS "التاريخ",
               a.name AS "الحساب", i.payment_method AS "الدفع", i.total_amount AS "الإجمالي", c.code AS "العملة"
        FROM invoices i
        LEFT JOIN accounts a ON i.party_account_id = a.id
        LEFT JOIN currencies c ON i.currency_id = c.id
        ORDER BY i.id DESC LIMIT 10
    """)
    st.dataframe(recent_inv, use_container_width=True)

elif menu == "🌳 شجرة الحسابات":
    st.title("🌳 شجرة الحسابات المستقلة")
    tab1, tab2 = st.tabs(["عرض الشجرة", "إضافة حساب جديد"])
    with tab1:
        df_acc = run_query("""
            SELECT a.code AS "الرمز", a.name AS "اسم الحساب", p.name AS "الحساب الأب",
                   a.account_type AS "النوع", a.final_account AS "الحساب الختامي",
                   a.nature AS "الطبيعة", a.balance AS "الرصيد"
            FROM accounts a
            LEFT JOIN accounts p ON a.parent_id = p.id
            ORDER BY a.code
        """)
        st.dataframe(df_acc, use_container_width=True, height=500)
    with tab2:
        parents = run_query("SELECT id, code, name, final_account, nature FROM accounts WHERE account_type = 'رئيسي' ORDER BY code")
        parent_options = {f"{row['code']} - {row['name']}": row for _, row in parents.iterrows()}
        with st.form("add_account_form"):
            selected_parent = st.selectbox("الحساب الأب (الرئيسي)", list(parent_options.keys()))
            code = st.text_input("رمز الحساب الجديد (مثال: 11302)")
            name = st.text_input("اسم الحساب")
            acc_type = st.selectbox("نوع الحساب", ["فرعي", "رئيسي"])
            p_row = parent_options[selected_parent]
            final_acc = st.selectbox("الحساب الختامي", ["ميزانية", "متاجرة", "أرباح وخسائر"], index=["ميزانية", "متاجرة", "أرباح وخسائر"].index(p_row['final_account']))
            nature = st.selectbox("طبيعة الحساب", ["مدين", "دائن"], index=["مدين", "دائن"].index(p_row['nature']))
            if st.form_submit_button("حفظ الحساب"):
                if code and name:
                    try:
                        execute_query("""
                            INSERT INTO accounts (code, name, parent_id, account_type, final_account, nature)
                            VALUES (:code, :name, :pid, :atype, :facc, :nat)
                        """, {"code": code, "name": name, "pid": int(p_row['id']), "atype": acc_type, "facc": final_acc, "nat": nature})
                        st.success("تم إضافة الحساب بنجاح!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"خطأ: {e}")

elif menu == "💱 العملات وأسعار الصرف":
    st.title("💱 إدارة العملات وأسعار الصرف")
    df_curr = run_query('SELECT id, code AS "الرمز", name AS "الاسم", symbol AS "الرمز المختصر", exchange_rate AS "سعر الصرف", is_base AS "أساسية" FROM currencies ORDER BY id')
    st.dataframe(df_curr, use_container_width=True)
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("إضافة عملة جديدة")
        with st.form("add_curr"):
            c_code = st.text_input("رمز العملة (مثال: EUR, SAR)")
            c_name = st.text_input("اسم العملة")
            c_sym = st.text_input("الرمز المختصر")
            c_rate = st.number_input("سعر الصرف مقابل العملة الأساسية", min_value=0.000001, value=1.0, format="%.4f")
            if st.form_submit_button("إضافة العملة"):
                execute_query("INSERT INTO currencies (code, name, symbol, exchange_rate) VALUES (:c, :n, :s, :r)", {"c": c_code.upper(), "n": c_name, "s": c_sym, "r": c_rate})
                st.success("تمت الإضافة!")
                st.rerun()
    with col2:
        st.subheader("تحديث سعر صرف")
        non_base = run_query("SELECT id, code, name, exchange_rate FROM currencies WHERE is_base = FALSE")
        if not non_base.empty:
            with st.form("upd_rate"):
                sel_c = st.selectbox("اختر العملة", non_base['code'].tolist())
                curr_val = float(non_base[non_base['code'] == sel_c]['exchange_rate'].values[0])
                new_rate = st.number_input("سعر الصرف الجديد", min_value=0.000001, value=curr_val, format="%.4f")
                if st.form_submit_button("تحديث السعر"):
                    execute_query("UPDATE currencies SET exchange_rate = :r, updated_at = CURRENT_TIMESTAMP WHERE code = :c", {"r": new_rate, "c": sel_c})
                    st.success("تم تحديث سعر الصرف!")
                    st.rerun()

elif menu == "📦 شجرة المواد والمستودعات":
    st.title("📦 شجرة المواد والمخزون")
    t1, t2, t3, t4 = st.tabs(["قائمة المواد والجرد", "إضافة مادة جديدة", "مجموعات المواد والمستودعات", "استرجاع من القاعدة القديمة"])

    with t1:
        df_items = run_query("""
            SELECT i.code AS "رمز المادة", i.name AS "اسم المادة", g.name AS "المجموعة",
                   i.item_type AS "النوع", i.unit AS "الوحدة", i.cost_price AS "سعر التكلفة", i.sell_price AS "سعر المبيع",
                   COALESCE((SELECT SUM(CASE WHEN inv.invoice_type IN ('مشتريات', 'مرتجع مبيعات') THEN ii.quantity
                                            WHEN inv.invoice_type IN ('مبيعات', 'مرتجع مشتريات') THEN -ii.quantity ELSE 0 END)
                             FROM invoice_items ii JOIN invoices inv ON ii.invoice_id = inv.id WHERE ii.item_id = i.id), 0) AS "الرصيد الحالي"
            FROM items i LEFT JOIN item_groups g ON i.group_id = g.id ORDER BY i.code
        """)
        st.dataframe(df_items, use_container_width=True)
    with t2:
        groups = run_query("SELECT id, code, name FROM item_groups ORDER BY code")
        grp_map = {f"{r['code']} - {r['name']}": int(r['id']) for _, r in groups.iterrows()}
        with st.form("add_item"):
            i_code = st.text_input("رمز المادة")
            i_name = st.text_input("اسم المادة")
            i_grp = st.selectbox("المجموعة", ["بدون مجموعة"] + list(grp_map.keys()))
            i_type = st.selectbox("نوع المادة", ["مادة مخزنية", "مادة مصنعة", "خدمة"])
            i_unit = st.text_input("الوحدة", value="قطعة")
            i_cost = st.number_input("سعر التكلفة", min_value=0.0, format="%.2f")
            i_sell = st.number_input("سعر المبيع", min_value=0.0, format="%.2f")
            if st.form_submit_button("حفظ المادة"):
                execute_query("INSERT INTO items (code, name, group_id, item_type, unit, cost_price, sell_price) VALUES (:c, :n, :g, :t, :u, :cp, :sp)",
                              {"c": i_code, "n": i_name, "g": grp_map.get(i_grp), "t": i_type, "u": i_unit, "cp": i_cost, "sp": i_sell})
                st.success("تم حفظ المادة بنجاح!")
                st.rerun()
    with t3:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("إضافة مجموعة مواد")
            with st.form("add_grp"):
                g_code = st.text_input("رمز المجموعة")
                g_name = st.text_input("اسم المجموعة")
                if st.form_submit_button("حفظ المجموعة"):
                    execute_query("INSERT INTO item_groups (code, name) VALUES (:c, :n)", {"c": g_code, "n": g_name})
                    st.success("تمت إضافة المجموعة!")
                    st.rerun()
        with c2:
            st.subheader("إضافة مستودع")
                with st.form("add_wh"):
                    w_name = st.text_input("اسم المستودع")
                    w_loc = st.text_input("الموقع")
                    if st.form_submit_button("حفظ المستودع"):
                        execute_query("INSERT INTO warehouses (name, location) VALUES (:n, :l)", {"n": w_name, "l": w_loc})
                        st.success("تمت إضافة المستودع!")
                        st.rerun()
        with t4:
            import sqlite3, os
            if os.path.exists("al_aref_erp.db"):
            old_conn = sqlite3.connect("al_aref_erp.db")
            tables = pd.read_sql("SELECT name FROM sqlite_master WHERE type='table'", old_conn)
            st.write("الجداول الموجودة في الملف القديم:", tables['name'].tolist())
            for tbl in tables['name']:
                df_old = pd.read_sql(f"SELECT * FROM {tbl}", old_conn)
                if not df_old.empty:
                    st.subheader(f"بيانات جدول: {tbl}")
                    st.dataframe(df_old)
            old_conn.close()
        else:
                   st.warning("لم يتم العثور على ملف al_aref_erp.db في المستودع.")


elif menu == "🧾 الفواتير (أسلوب الأمين)":
    st.title("🧾 إدارة الفواتير والترحيل الآلي")
    inv_type = st.selectbox("اختر نمط الفاتورة", ["مبيعات", "مشتريات", "مرتجع مبيعات", "مرتجع مشتريات"])
    existing_invs = run_query("SELECT id, invoice_number FROM invoices WHERE invoice_type = :t ORDER BY invoice_number", {"t": inv_type})
    inv_nums = existing_invs['invoice_number'].tolist() if not existing_invs.empty else []
    next_num = (max(inv_nums) + 1) if inv_nums else 1
    if f"nav_{inv_type}" not in st.session_state:
        st.session_state[f"nav_{inv_type}"] = next_num
    nav_c1, nav_c2, nav_c3, nav_c4, nav_c5, nav_c6 = st.columns(6)
    if nav_c1.button("⏮️ الأول") and inv_nums:
        st.session_state[f"nav_{inv_type}"] = min(inv_nums)
    if nav_c2.button("◀️ السابق") and inv_nums:
       curr = st.session_state[f"nav_{inv_type}"]
       prevs = [n for n in inv_nums if n < curr]
       if prevs:
          st.session_state[f"nav_{inv_type}"] = max(prevs)

    current_inv_num = nav_c3.number_input("رقم الفاتورة", min_value=1, value=int(st.session_state[f"nav_{inv_type}"]), step=1)
    st.session_state[f"nav_{inv_type}"] = current_inv_num

    if nav_c4.button("▶️ التالي") and inv_nums:
        curr = st.session_state[f"nav_{inv_type}"]
        nexts = [n for n in inv_nums if n > curr]
        st.session_state[f"nav_{inv_type}"] = min(nexts) if nexts else next_num
    if nav_c5.button("⏭️ الأخير") and inv_nums:
        st.session_state[f"nav_{inv_type}"] = max(inv_nums)
    if nav_c6.button("➕ فاتورة جديدة"):
        st.session_state[f"nav_{inv_type}"] = next_num
        st.rerun()

    st.divider()
    inv_record = run_query("SELECT * FROM invoices WHERE invoice_type = :t AND invoice_number = :n", {"t": inv_type, "n": current_inv_num})

    if not inv_record.empty:
        row = inv_record.iloc[0]
        st.info(f"عرض فاتورة {inv_type} رقم ({current_inv_num}) - التاريخ: {row['invoice_date']} - الدفع: {row['payment_method']} - الإجمالي: {row['total_amount']}")
        items_df = run_query("""
            SELECT it.code AS "رمز المادة", it.name AS "اسم المادة", ii.quantity AS "الكمية",
                   ii.unit_price AS "السعر الإفرادي", ii.total AS "الإجمالي"
            FROM invoice_items ii JOIN items it ON ii.item_id = it.id WHERE ii.invoice_id = :iid
        """, {"iid": int(row['id'])})
        st.dataframe(items_df, use_container_width=True)
    else:
        st.subheader(f"إنشاء فاتورة {inv_type} جديدة رقم ({current_inv_num})")
        sub_accounts = run_query("SELECT id, code, name FROM accounts WHERE account_type = 'فرعي' ORDER BY code")
        acc_map = {f"{r['code']} - {r['name']}": int(r['id']) for _, r in sub_accounts.iterrows()}
        currencies = run_query("SELECT id, code, exchange_rate FROM currencies")
        curr_map = {r['code']: (int(r['id']), float(r['exchange_rate'])) for _, r in currencies.iterrows()}
        warehouses = run_query("SELECT id, name FROM warehouses")
        wh_map = {r['name']: int(r['id']) for _, r in warehouses.iterrows()}
        items_list = run_query("SELECT id, code, name, cost_price, sell_price FROM items ORDER BY code")

        if items_list.empty:
            st.warning("يرجى إضافة مواد في شجرة المواد أولاً.")
        else:
            c1, c2, c3, c4 = st.columns(4)
            inv_date = c1.date_input("تاريخ الفاتورة", value=date.today())
            pay_method = c2.selectbox("طريقة الدفع", ["نقدي", "آجل"])
            party_acc = c3.selectbox("حساب العميل / المورد", list(acc_map.keys()))
            cash_acc = c4.selectbox("حساب الصندوق / المصرف", list(acc_map.keys()))

            c5, c6, c7 = st.columns(3)
            sel_wh = c5.selectbox("المستودع", list(wh_map.keys()))
            sel_curr = c6.selectbox("العملة", list(curr_map.keys()))
            ex_rate = c7.number_input("سعر الصرف", value=curr_map[sel_curr][1], format="%.4f")

            item_options = {f"{r['code']} - {r['name']}": r for _, r in items_list.iterrows()}
            if "inv_lines" not in st.session_state:
                st.session_state.inv_lines = []

            lc1, lc2, lc3, lc4 = st.columns(4)
            sel_item_str = lc1.selectbox("المادة", list(item_options.keys()))
            sel_item_row = item_options[sel_item_str]
            default_p = float(sel_item_row['sell_price']) if "مبيعات" in inv_type else float(sel_item_row['cost_price'])
            qty = lc2.number_input("الكمية", min_value=0.01, value=1.0)
            price = lc3.number_input("السعر", min_value=0.0, value=default_p)
            if lc4.button("إضافة بند ➕"):
                st.session_state.inv_lines.append({
                    "item_id": int(sel_item_row['id']),
                    "code": sel_item_row['code'],
                    "name": sel_item_row['name'],
                    "quantity": qty,
                    "unit_price": price,
                    "total": qty * price
                })

            if st.session_state.inv_lines:
                lines_df = pd.DataFrame(st.session_state.inv_lines)
                st.dataframe(lines_df[["code", "name", "quantity", "unit_price", "total"]], use_container_width=True)
                discount = st.number_input("الحسم", min_value=0.0, value=0.0)
                net_total = sum(x['total'] for x in st.session_state.inv_lines) - discount
                st.metric("صافي الفاتورة", f"{net_total:,.2f} {sel_curr}")
                notes = st.text_input("ملاحظات الفاتورة")

                col_save, col_clear = st.columns(2)
                if col_clear.button("مسح البنود 🗑️"):
                    st.session_state.inv_lines = []
                    st.rerun()

                if col_save.button("💾 حفظ الفاتورة وتوليد القيد المحاسبي"):
                    res = execute_query("""
                        INSERT INTO invoices (invoice_type, invoice_number, invoice_date, warehouse_id, party_account_id,
                                              cash_account_id, payment_method, currency_id, exchange_rate, discount, total_amount, notes)
                        VALUES (:it, :inum, :idate, :wh, :pacc, :cacc, :pm, :cid, :ex, :disc, :tot, :notes) RETURNING id
                    """, {
                        "it": inv_type, "inum": current_inv_num, "idate": inv_date, "wh": wh_map[sel_wh],
                        "pacc": acc_map[party_acc], "cacc": acc_map[cash_acc], "pm": pay_method,
                        "cid": curr_map[sel_curr][0], "ex": ex_rate, "disc": discount, "tot": net_total, "notes": notes
                    })
                    new_inv_id = res.fetchone()[0]

                    for line in st.session_state.inv_lines:
                        execute_query("""
                            INSERT INTO invoice_items (invoice_id, item_id, quantity, unit_price, total)
                            VALUES (:iid, :itid, :q, :up, :tot)
                        """, {"iid": new_inv_id, "itid": line['item_id'], "q": line['quantity'], "up": line['unit_price'], "tot": line['total']})

                    base_net = net_total * ex_rate
                    debit_acc = acc_map[cash_acc] if pay_method == "نقدي" else acc_map[party_acc]
                    code_map = {"مبيعات": "51103", "مشتريات": "51101", "مرتجع مبيعات": "51104", "مرتجع مشتريات": "51102"}
                    trade_acc_id = int(run_query("SELECT id FROM accounts WHERE code = :c", {"c": code_map[inv_type]})['id'][0])

                    je_res = execute_query("""
                        INSERT INTO journal_entries (entry_date, description, source_type, source_id, currency_id, exchange_rate)
                        VALUES (:ed, :desc, :st, :sid, :cid, :ex) RETURNING id
                    """, {"ed": inv_date, "desc": f"فاتورة {inv_type} رقم {current_inv_num}", "st": inv_type, "sid": new_inv_id, "cid": curr_map[sel_curr][0], "ex": ex_rate})
                    je_id = je_res.fetchone()[0]

                    if inv_type in ["مبيعات", "مرتجع مشتريات"]:
                        execute_query("INSERT INTO journal_items (entry_id, account_id, debit, credit) VALUES (:eid, :aid, :d, 0)", {"eid": je_id, "aid": debit_acc, "d": base_net})
                        execute_query("INSERT INTO journal_items (entry_id, account_id, debit, credit) VALUES (:eid, :aid, 0, :c)", {"eid": je_id, "aid": trade_acc_id, "c": base_net})
                        execute_query("UPDATE accounts SET balance = balance + :v WHERE id = :aid", {"v": base_net, "aid": debit_acc})
                        execute_query("UPDATE accounts SET balance = balance + :v WHERE id = :aid", {"v": base_net, "aid": trade_acc_id})
                    else:
                        execute_query("INSERT INTO journal_items (entry_id, account_id, debit, credit) VALUES (:eid, :aid, :d, 0)", {"eid": je_id, "aid": trade_acc_id, "d": base_net})
                        execute_query("INSERT INTO journal_items (entry_id, account_id, debit, credit) VALUES (:eid, :aid, 0, :c)", {"eid": je_id, "aid": debit_acc, "c": base_net})
                        execute_query("UPDATE accounts SET balance = balance + :v WHERE id = :aid", {"v": base_net, "aid": trade_acc_id})
                        execute_query("UPDATE accounts SET balance = balance - :v WHERE id = :aid", {"v": base_net, "aid": debit_acc})

                    st.session_state.inv_lines = []
                    st.success("تم حفظ الفاتورة وترحيل القيد المحاسبي بنجاح!")
                    st.rerun()

elif menu == "📝 سندات القيد اليومية":
    st.title("📝 سندات القيد اليومية")
    t1, t2 = st.tabs(["سجل القيود", "إنشاء قيد يومي يدوي"])
    with t1:
        je_df = run_query("""
            SELECT je.entry_number AS "رقم القيد", je.entry_date AS "التاريخ", je.source_type AS "المصدر",
                   a.name AS "الحساب", ji.debit AS "مدين", ji.credit AS "دائن", je.description AS "البيان"
            FROM journal_items ji JOIN journal_entries je ON ji.entry_id = je.id JOIN accounts a ON ji.account_id = a.id
            ORDER BY je.entry_number DESC, ji.id
        """)
        st.dataframe(je_df, use_container_width=True)
    with t2:
        sub_accounts = run_query("SELECT id, code, name FROM accounts WHERE account_type = 'فرعي' ORDER BY code")
        acc_map = {f"{r['code']} - {r['name']}": int(r['id']) for _, r in sub_accounts.iterrows()}
        with st.form("manual_je"):
            je_date = st.date_input("تاريخ القيد", value=date.today())
            desc = st.text_input("البيان العام للقيد")
            c1, c2 = st.columns(2)
            d_acc = c1.selectbox("من حساب (الطرف المدين)", list(acc_map.keys()))
            c_acc = c2.selectbox("إلى حساب (الطرف الدائن)", list(acc_map.keys()))
            amount = st.number_input("المبلغ (بالعملة الأساسية)", min_value=0.01, format="%.2f")
            if st.form_submit_button("ترحيل القيد"):
                res = execute_query("INSERT INTO journal_entries (entry_date, description) VALUES (:d, :desc) RETURNING id", {"d": je_date, "desc": desc})
                jid = res.fetchone()[0]
                execute_query("INSERT INTO journal_items (entry_id, account_id, debit, credit) VALUES (:j, :a, :amt, 0)", {"j": jid, "a": acc_map[d_acc], "amt": amount})
                execute_query("INSERT INTO journal_items (entry_id, account_id, debit, credit) VALUES (:j, :a, 0, :amt)", {"j": jid, "a": acc_map[c_acc], "amt": amount})
                st.success("تم ترحيل القيد بنجاح!")
                st.rerun()

elif menu == "🏭 التصنيع (BOM)":
    st.title("🏭 إدارة التصنيع وقوائم المكونات (BOM)")
    t1, t2 = st.tabs(["تعريف معادلة تصنيع (BOM)", "تنفيذ أمر تصنيع"])
    items_df = run_query("SELECT id, code, name, item_type, cost_price FROM items ORDER BY code")
    item_map = {f"{r['code']} - {r['name']}": r for _, r in items_df.iterrows()}
    with t1:
        if len(item_map) < 2:
            st.warning("يرجى إضافة مادة مصنعة ومواد أولية في شجرة المواد أولاً.")
        else:
            fin_item = st.selectbox("المادة المصنعة (المنتج النهائي)", list(item_map.keys()))
            std_qty = st.number_input("الكمية القياسية المنتجة", min_value=0.01, value=1.0)
            if "bom_comps" not in st.session_state:
                st.session_state.bom_comps = []
            c1, c2, c3 = st.columns(3)
            raw_item = c1.selectbox("المادة الأولية الداخلة في التصنيع", list(item_map.keys()))
            raw_qty = c2.number_input("الكمية المطلوبة", min_value=0.0001, value=1.0, format="%.4f")
            if c3.button("إضافة مكون ➕"):
                r_row = item_map[raw_item]
                st.session_state.bom_comps.append({"id": int(r_row['id']), "name": r_row['name'], "qty": raw_qty, "cost": float(r_row['cost_price'])})
            if st.session_state.bom_comps:
                st.dataframe(pd.DataFrame(st.session_state.bom_comps), use_container_width=True)
                if st.button("💾 حفظ معادلة التصنيع"):
                    f_id = int(item_map[fin_item]['id'])
                    execute_query("DELETE FROM bom_headers WHERE finished_item_id = :fid", {"fid": f_id})
                    bh = execute_query("INSERT INTO bom_headers (finished_item_id, standard_qty) VALUES (:fid, :sq) RETURNING id", {"fid": f_id, "sq": std_qty})
                    bh_id = bh.fetchone()[0]
                    for comp in st.session_state.bom_comps:
                        execute_query("INSERT INTO bom_components (bom_id, raw_item_id, quantity) VALUES (:bid, :rid, :q)", {"bid": bh_id, "rid": comp['id'], "q": comp['qty']})
                    st.session_state.bom_comps = []
                    st.success("تم حفظ معادلة التصنيع بنجاح!")
                    st.rerun()
    with t2:
        boms = run_query("SELECT bh.id, i.id AS item_id, i.name AS item_name, bh.standard_qty FROM bom_headers bh JOIN items i ON bh.finished_item_id = i.id")
        if boms.empty:
            st.info("لا توجد معادلات تصنيع مسجلة بعد.")
        else:
            bom_choice = st.selectbox("اختر المنتج للتصنيع", boms['item_name'].tolist())
            sel_bom = boms[boms['item_name'] == bom_choice].iloc[0]
            prod_qty = st.number_input("الكمية المراد تصنيعها الآن", min_value=1.0, value=float(sel_bom['standard_qty']))
            comps = run_query("SELECT bc.raw_item_id, i.name, bc.quantity, i.cost_price FROM bom_components bc JOIN items i ON bc.raw_item_id = i.id WHERE bc.bom_id = :bid", {"bid": int(sel_bom['id'])})
            ratio = prod_qty / float(sel_bom['standard_qty'])
            comps['الكمية_المستهلكة'] = comps['quantity'] * ratio
            comps['التكلفة_الإجمالية'] = comps['الكمية_المستهلكة'] * comps['cost_price']
            st.dataframe(comps[['name', 'الكمية_المستهلكة', 'التكلفة_الإجمالية']], use_container_width=True)
            if st.button("⚙️ اعتماد وتنفيذ أمر التصنيع"):
                unit_cost = float(comps['التكلفة_الإجمالية'].sum()) / prod_qty
                execute_query("UPDATE items SET cost_price = :uc WHERE id = :iid", {"uc": unit_cost, "iid": int(sel_bom['item_id'])})
                st.success(f"تم تنفيذ أمر التصنيع بنجاح! تكلفة الوحدة المنتجة: {unit_cost:,.2f}")

elif menu == "📑 التقارير والحسابات الختامية":
    st.title("📑 الحسابات الختامية المستقلة وميزان المراجعة")
    rep_type = st.selectbox("اختر التقرير", ["ميزان المراجعة", "حساب المتاجرة", "حساب الأرباح والخسائر", "الميزانية العمومية"])
    sql = """
        SELECT a.code AS "الرمز", a.name AS "اسم الحساب", a.final_account AS "الحساب الختامي",
               COALESCE(SUM(ji.debit), 0) AS "مجموع المدين",
               COALESCE(SUM(ji.credit), 0) AS "مجموع الدائن",
               COALESCE(SUM(ji.debit), 0) - COALESCE(SUM(ji.credit), 0) AS "الرصيد الصافي"
        FROM accounts a LEFT JOIN journal_items ji ON a.id = ji.account_id WHERE a.account_type = 'فرعي'
    """
    if rep_type != "ميزان المراجعة":
        target = {"حساب المتاجرة": "متاجرة", "حساب الأرباح والخسائر": "أرباح وخسائر", "الميزانية العمومية": "ميزانية"}[rep_type]
        sql += f" AND a.final_account = '{target}'"
    sql += " GROUP BY a.id, a.code, a.name, a.final_account ORDER BY a.code"
    df_rep = run_query(sql)
    st.dataframe(df_rep, use_container_width=True)
    tot_d = df_rep["مجموع المدين"].sum()
    tot_c = df_rep["مجموع الدائن"].sum()
    c1, c2, c3 = st.columns(3)
    c1.metric("إجمالي المدين", f"{tot_d:,.2f}")
    c2.metric("إجمالي الدائن", f"{tot_c:,.2f}")
    c3.metric("الفرق (النتيجة)", f"{(tot_d - tot_c):,.2f}")

