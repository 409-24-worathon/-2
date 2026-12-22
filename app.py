"""ระบบเติมเงินโรงอาหารออนไลน์ (Yupparaj Canteen Top-up) - การเติมเงินเป็นการจำลอง"""
import base64
import hashlib
import hmac
import io
import secrets
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

import qrcode
import streamlit as st
from PIL import Image

from logo_data import LOGO_B64

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "canteen.db"
LOGO_BYTES = base64.b64decode(LOGO_B64)
TH_TIME = timezone(timedelta(hours=7))  # เวลาประเทศไทย
MAX_TOPUP = 5000.0                      # เติมได้สูงสุดต่อครั้ง

st.set_page_config(page_title="Yupparaj Canteen Top-up", page_icon=Image.open(io.BytesIO(LOGO_BYTES)), layout="centered")


# ---------- ฐานข้อมูล ----------
def connect():
    return sqlite3.connect(DB_PATH, timeout=10)


def init_db():
    # เก็บเงินเป็นหน่วยสตางค์ (จำนวนเต็ม) เพื่อไม่ให้ทศนิยมคลาดเคลื่อน
    with closing(connect()) as con, con:
        con.execute("""CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY, full_name TEXT NOT NULL, class_role TEXT NOT NULL,
            salt BLOB NOT NULL, password_hash BLOB NOT NULL,
            balance INTEGER NOT NULL DEFAULT 0, card_status TEXT NOT NULL DEFAULT 'ใช้งานได้')""")
        # request_id ห้ามซ้ำ ใช้กันเงินเข้าสองครั้ง
        con.execute("""CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, request_id TEXT UNIQUE NOT NULL,
            user_id TEXT NOT NULL REFERENCES users(user_id), created_at TEXT NOT NULL,
            description TEXT NOT NULL, amount INTEGER NOT NULL, status TEXT NOT NULL)""")


def hash_password(password, salt):
    # PBKDF2 + salt ไม่เก็บรหัสผ่านจริงลงฐานข้อมูล
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600_000)


def create_user(user_id, name, class_role, password):
    salt = secrets.token_bytes(16)
    try:
        with closing(connect()) as con, con:
            con.execute(
                "INSERT INTO users (user_id, full_name, class_role, salt, password_hash) VALUES (?,?,?,?,?)",
                (user_id, name, class_role, salt, hash_password(password, salt)))
        return True
    except sqlite3.IntegrityError:  # เลขประจำตัวซ้ำ
        return False


def check_login(user_id, password):
    with closing(connect()) as con:
        row = con.execute("SELECT salt, password_hash FROM users WHERE user_id=?", (user_id,)).fetchone()
    return bool(row) and hmac.compare_digest(hash_password(password, row[0]), row[1])


def get_user(user_id):
    with closing(connect()) as con:
        con.row_factory = sqlite3.Row
        return con.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()


def add_money(user_id, satang, request_id):
    """บันทึกรายการและเพิ่มยอดเงินพร้อมกัน ถ้า request_id ซ้ำจะไม่เพิ่มเงิน"""
    now = datetime.now(TH_TIME).strftime("%d/%m/%Y %H:%M")
    try:
        with closing(connect()) as con, con:
            con.execute(
                "INSERT INTO transactions (request_id, user_id, created_at, description, amount, status) "
                "VALUES (?,?,?,?,?,?)",
                (request_id, user_id, now, "เติมเงินออนไลน์", satang, "สำเร็จ"))
            con.execute("UPDATE users SET balance = balance + ? WHERE user_id=?", (satang, user_id))
        return True
    except sqlite3.IntegrityError:
        return False


def get_history(user_id, limit=-1):  # -1 = ทั้งหมด
    with closing(connect()) as con:
        rows = con.execute(
            "SELECT created_at, description, amount, status FROM transactions "
            "WHERE user_id=? ORDER BY id DESC LIMIT ?", (user_id, limit)).fetchall()
    return [{"วันที่/เวลา": t, "รายการ": d, "จำนวนเงิน": f"+{a / 100:,.2f} บาท", "สถานะ": s}
            for t, d, a, s in rows]


# ---------- การเปลี่ยนหน้า (ใช้ st.session_state) ----------
def go(page):
    if page == "topup":
        st.session_state.amount = 0.0
        st.session_state.request_id = str(uuid.uuid4())  # รหัสใหม่สำหรับการเติมครั้งนี้
    st.session_state.page = page


def logout():
    st.session_state.clear()


def add_quick(value):
    st.session_state.amount = min(st.session_state.amount + value, MAX_TOPUP)


def clear_amount():
    st.session_state.amount = 0.0


def make_qr():
    satang = round(st.session_state.amount * 100)
    if satang <= 0:
        st.session_state.topup_error = True
        return
    st.session_state.pay_satang = satang
    st.session_state.page = "qr"


def confirm_payment():
    # กดซ้ำจะได้ request_id เดิม ฐานข้อมูลจึงปฏิเสธรายการที่สอง
    if add_money(st.session_state.user_id, st.session_state.pay_satang, st.session_state.request_id):
        st.session_state.last_amount = st.session_state.pay_satang
    st.session_state.page = "success"


# ---------- ส่วนประกอบหน้าจอ ----------
def centered(text):
    with st.container(horizontal_alignment="center"):
        st.markdown(text, width="content")


# แบนเนอร์หัวเว็บ (รูปภาพ SVG)
BANNER = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 700 280">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#E91E84"/><stop offset="1" stop-color="#A80058"/></linearGradient></defs>
<rect width="700" height="280" rx="28" fill="url(#g)"/>
<circle cx="640" cy="30" r="90" fill="#fff" opacity=".10"/>
<circle cx="55" cy="220" r="70" fill="#fff" opacity=".10"/>
<circle cx="350" cy="88" r="68" fill="#fff"/>
{LOGO}
<g fill="#fff" text-anchor="middle" font-family="Prompt, Tahoma, sans-serif">
<text x="350" y="204" font-size="36" font-weight="700">Yupparaj Canteen Top-up</text>
<text x="350" y="244" font-size="22">โรงเรียนยุพราชวิทยาลัย</text></g></svg>"""


def header():
    # ฝังตราโรงเรียนลงในแบนเนอร์
    logo = f'<image x="302" y="40" width="96" height="96" href="data:image/png;base64,{LOGO_B64}"/>'
    st.image(BANNER.replace("{LOGO}", logo), width="stretch")


def sidebar():
    with st.sidebar:
        st.image(LOGO_BYTES, width=80)
        st.subheader("🏫 ยุพราชวิทยาลัย")
        st.caption("ระบบเติมเงินโรงอาหารออนไลน์")
        if "user_id" in st.session_state:
            st.button("หน้าหลัก", icon=":material/home:", on_click=go, args=("home",), width="stretch")
            st.button("เติมเงิน", icon=":material/add_card:", on_click=go, args=("topup",), width="stretch")
            st.button("ออกจากระบบ", icon=":material/logout:", on_click=logout,
                      key="side_logout", width="stretch")
        else:
            st.button("เข้าสู่ระบบ", icon=":material/login:", on_click=go, args=("login",), width="stretch")
            st.button("สมัครสมาชิก", icon=":material/person_add:", on_click=go, args=("register",),
                      key="side_register", width="stretch")


# ---------- หน้าที่ 1: เข้าสู่ระบบ ----------
def login_page():
    header()
    if st.session_state.pop("registered", False):
        st.success("สมัครสมาชิกสำเร็จ กรุณาเข้าสู่ระบบ")
    with st.container(border=True):
        with st.form("login_form", border=False):
            user_id = st.text_input("เลขประจำตัวนักเรียน/บุคลากร", icon=":material/badge:")
            password = st.text_input("รหัสผ่าน", type="password", icon=":material/lock:")
            submitted = st.form_submit_button("เข้าสู่ระบบ (Login)", type="primary", icon=":material/login:", width="stretch")
        st.button("สมัครสมาชิก", on_click=go, args=("register",), icon=":material/person_add:", width="stretch")
    if submitted:
        if check_login(user_id.strip(), password):
            st.session_state.user_id = user_id.strip()
            go("home")
            st.rerun()
        else:
            st.error("เลขประจำตัวหรือรหัสผ่านไม่ถูกต้อง")


# ---------- หน้าที่ 2: สมัครสมาชิก ----------
def register_page():
    header()
    with st.container(border=True):
        st.subheader("สมัครสมาชิก")
        with st.form("register_form", border=False):
            user_id = st.text_input("เลขประจำตัว", max_chars=20).strip()
            name = st.text_input("ชื่อ-นามสกุล", max_chars=80).strip()
            class_role = st.text_input("ชั้น/ห้อง หรือตำแหน่ง", max_chars=40).strip()
            password = st.text_input("รหัสผ่าน (อย่างน้อย 8 ตัว)", type="password")
            confirm = st.text_input("ยืนยันรหัสผ่าน", type="password")
            submitted = st.form_submit_button("ยืนยันการสมัคร", type="primary", width="stretch")
        st.button("กลับไปหน้าเข้าสู่ระบบ", on_click=go, args=("login",), width="stretch")
    if submitted:
        if not all([user_id, name, class_role, password, confirm]):
            st.error("กรุณากรอกข้อมูลให้ครบทุกช่อง")
        elif len(password) < 8:
            st.error("รหัสผ่านต้องมีอย่างน้อย 8 ตัว")
        elif password != confirm:
            st.error("รหัสผ่านทั้งสองช่องไม่ตรงกัน")
        elif not create_user(user_id, name, class_role, password):
            st.error("เลขประจำตัวนี้สมัครสมาชิกแล้ว")
        else:
            st.session_state.registered = True
            go("login")
            st.rerun()


# ---------- หน้าที่ 3: หน้าหลัก ----------
def show_table(rows):
    if rows:
        st.dataframe(rows, hide_index=True, width="stretch")
    else:
        st.info("ยังไม่มีรายการ กดเติมเงินเพื่อเริ่มใช้งาน")


def home_page(user):
    header()
    st.subheader(f"ยินดีต้อนรับ {user['full_name']}")
    st.write(f"ชั้น/ตำแหน่ง: {user['class_role']}")
    with st.container(border=True):
        st.metric("ยอดเงินคงเหลือ", f"{user['balance'] / 100:,.2f} บาท")
        st.badge(f"สถานะบัตร: {user['card_status']}", icon=":material/check_circle:", color="green")

    tab_topup, tab_history, tab_profile = st.tabs(["เติมเงิน", "ประวัติการเติม", "ข้อมูลผู้ใช้"])
    with tab_topup:
        st.button("เติมเงินออนไลน์ (Top-up Now)", type="primary", on_click=go, args=("topup",), width="stretch")
        st.markdown("**รายการล่าสุด**")
        show_table(get_history(user["user_id"], 5))
    with tab_history:
        show_table(get_history(user["user_id"]))
    with tab_profile:
        with st.container(border=True):
            st.write(f"เลขประจำตัว: {user['user_id']}")
            st.write(f"ชื่อ-นามสกุล: {user['full_name']}")
            st.write(f"ชั้น/ห้อง หรือตำแหน่ง: {user['class_role']}")

    st.button("ออกจากระบบ", on_click=logout, key="main_logout", width="stretch")


# ---------- หน้าที่ 4: เติมเงิน ----------
def topup_page(user):
    header()
    with st.container(border=True):
        st.subheader("เติมเงิน")
        st.write(f"ยอดเงินคงเหลือ: **{user['balance'] / 100:,.2f} บาท**")
        st.caption("เลือกด่วน (กดซ้ำเพื่อบวกเพิ่มได้)")
        with st.container(horizontal=True, horizontal_alignment="center"):
            for value in (20, 50, 100, 200):
                st.button(f"+{value} บาท", on_click=add_quick, args=(value,))
        st.number_input("จำนวนเงิน (บาท)", min_value=0.0, max_value=MAX_TOPUP, step=1.0,
                        format="%.2f", key="amount")
        st.button("ล้างจำนวนเงิน", on_click=clear_amount, type="tertiary")
        if st.session_state.pop("topup_error", False):
            st.error("จำนวนเงินต้องมากกว่า 0 บาท")
        st.button("ยืนยันการเติมเงิน", type="primary", on_click=make_qr, icon=":material/qr_code_2:", width="stretch")
        st.button("ย้อนกลับหน้าหลัก", on_click=go, args=("home",), width="stretch")


# ---------- หน้าสแกน QR (จำลองการชำระเงิน) ----------
def qr_page():
    header()
    satang = st.session_state.pay_satang
    ref = st.session_state.request_id[:8].upper()
    # ข้อความใน QR เป็นข้อมูลทดสอบ ไม่ใช่พร้อมเพย์ โอนเงินจริงไม่ได้
    image = io.BytesIO()
    qrcode.make(f"DEMO|YUPPARAJ-CANTEEN|REF={ref}|THB={satang / 100:.2f}").save(image, format="PNG")
    with st.container(border=True, horizontal_alignment="center"):
        st.subheader("สแกน QR Code", width="content")
        st.image(image.getvalue(), width=260)
        st.metric("ยอดชำระ", f"{satang / 100:,.2f} บาท", width="content")
        st.caption(f"รหัสอ้างอิง {ref}", width="content")
        st.warning("QR จำลองสำหรับสาธิต ไม่มีการตัดเงินจริง")
        st.button("ฉันชำระเงินแล้ว (จำลอง)", type="primary", on_click=confirm_payment, width="stretch")
        st.button("ยกเลิก", on_click=go, args=("topup",), width="stretch")


# ---------- หน้าที่ 5: เติมเงินสำเร็จ ----------
def success_page(user):
    header()
    with st.container(border=True):
        centered("# ✅")
        st.success("เติมเงินสำเร็จ!")
        st.metric("ยอดที่เติม", f"{st.session_state.get('last_amount', 0) / 100:,.2f} บาท")
        st.metric("ยอดคงเหลือใหม่", f"{user['balance'] / 100:,.2f} บาท")
        st.button("กลับสู่หน้าหลัก", type="primary", on_click=go, args=("home",), width="stretch")


# ---------- โปรแกรมหลัก ----------
def main():
    init_db()
    st.session_state.setdefault("page", "login")
    sidebar()

    user_id = st.session_state.get("user_id")
    user = get_user(user_id) if user_id else None
    page = st.session_state.page

    if user is None:  # ยังไม่ล็อกอิน เข้าได้แค่ 2 หน้านี้
        if page == "register":
            register_page()
        else:
            login_page()
    elif page == "topup":
        topup_page(user)
    elif page == "qr":
        qr_page()
    elif page == "success":
        success_page(user)
    else:
        home_page(user)


main()
