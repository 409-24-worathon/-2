"""ระบบเติมเงินโรงอาหารออนไลน์ (Yupparaj Canteen Top-up) - การเติมเงินเป็นการจำลอง"""
import base64
import hashlib
import hmac
import html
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

st.set_page_config(
    page_title="Yupparaj Canteen Top-up",
    page_icon=Image.open(io.BytesIO(LOGO_BYTES)),
    layout="centered",
    initial_sidebar_state="expanded"
)

# ---------- THEME ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Prompt:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Prompt', sans-serif;
}

.stApp {
    background: #fff7fb;
}

[data-testid="stHeader"] {
    background: rgba(255,255,255,0);
}

.block-container {
    max-width: 850px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

h1, h2, h3 {
    color: #a80058;
    font-weight: 700;
}

p, label, span {
    font-family: 'Prompt', sans-serif;
}

[data-testid="stSidebar"] {
    background: #fff0f7;
    border-right: 1px solid #f5c5dc;
}

[data-testid="stSidebar"] h2 {
    color: #a80058;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: white;
    border: 1px solid #f3c5dc;
    border-radius: 20px;
    padding: 18px;
    box-shadow: 0 5px 20px rgba(168,0,88,0.06);
}

.stButton > button {
    border-radius: 12px;
    border: 1px solid #e7a4c5;
    background: white;
    color: #a80058;
    font-weight: 600;
    min-height: 42px;
    transition: 0.2s;
}

.stButton > button:hover {
    border-color: #a80058;
    color: white;
    background: #c21870;
}

.stButton > button[kind="primary"],
.stFormSubmitButton > button {
    background: linear-gradient(135deg, #e91e84, #a80058);
    color: white;
    border: none;
    border-radius: 12px;
    font-weight: 600;
    min-height: 45px;
}

.stButton > button[kind="primary"]:hover,
.stFormSubmitButton > button:hover {
    background: #92004d;
    color: white;
}

input, textarea {
    border-radius: 10px !important;
}

[data-testid="stMetric"] {
    background: #fff0f7;
    border: 1px solid #f4c4db;
    padding: 18px;
    border-radius: 16px;
}

[data-testid="stMetricValue"] {
    color: #a80058;
    font-weight: 700;
}

[data-testid="stTabs"] button {
    color: #a80058;
    font-weight: 600;
}

[data-testid="stDataFrame"] {
    border-radius: 12px;
}

.stAlert {
    border-radius: 12px;
}

</style>
""", unsafe_allow_html=True)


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
def header():
    st.markdown(f"""
    <div style="
        background: linear-gradient(135deg,#e91e84,#a80058);
        padding: 28px 20px;
        border-radius: 22px;
        text-align: center;
        color: white;
        margin-bottom: 25px;
        box-shadow: 0 8px 25px rgba(168,0,88,0.18);
    ">
        <div style="width: 110px; height: 110px; margin: 0 auto 12px; background: white;
            border-radius: 50%; display: flex; align-items: center; justify-content: center;">
            <img src="data:image/png;base64,{LOGO_B64}" alt="ตราโรงเรียนยุพราชวิทยาลัย"
                style="width: 88px; height: 88px; object-fit: contain;">
        </div>
        <div style="font-size: 30px; font-weight: 700; letter-spacing: .3px;">
            YUPPARAJ
        </div>
        <div style="font-size: 21px; font-weight: 600;">
            CANTEEN TOP-UP
        </div>
        <div style="font-size: 14px; margin-top: 7px; opacity: .9;">
            ระบบเติมเงินโรงอาหารออนไลน์
        </div>
        <div style="font-size: 13px; margin-top: 3px; opacity: .85;">
            โรงเรียนยุพราชวิทยาลัย
        </div>
    </div>
    """, unsafe_allow_html=True)


def sidebar():
    with st.sidebar:
        st.image(LOGO_BYTES, width=100)
        st.markdown("<h3 style='color:#a80058'>Yupparaj Canteen</h3>", unsafe_allow_html=True)
        st.caption("ระบบเติมเงินโรงอาหารออนไลน์")
        st.divider()

        if "user_id" in st.session_state:
            st.button("🏠  หน้าหลัก", on_click=go, args=("home",), width="stretch")
            st.button("💳  เติมเงิน", on_click=go, args=("topup",), width="stretch")
            st.button("🚪  ออกจากระบบ", on_click=logout, key="side_logout", width="stretch")
        else:
            st.button("🔐  เข้าสู่ระบบ", on_click=go, args=("login",), width="stretch")
            st.button("📝  สมัครสมาชิก", on_click=go, args=("register",),
                      key="side_register", width="stretch")


# ---------- หน้าเข้าสู่ระบบ ----------
def login_page():
    header()

    if st.session_state.pop("registered", False):
        st.success("สมัครสมาชิกสำเร็จ กรุณาเข้าสู่ระบบ")

    st.markdown(
        "<h2 style='text-align:center'>ยินดีต้อนรับ</h2>"
        "<p style='text-align:center;color:#888'>เข้าสู่ระบบเติมเงินโรงอาหาร</p>",
        unsafe_allow_html=True
    )

    with st.container(border=True):
        st.markdown("### 🔐 เข้าสู่ระบบ")

        with st.form("login_form", border=False):
            user_id = st.text_input("เลขประจำตัวนักเรียน/บุคลากร", placeholder="กรอกเลขประจำตัว")
            password = st.text_input("รหัสผ่าน", type="password", placeholder="กรอกรหัสผ่าน")
            submitted = st.form_submit_button("เข้าสู่ระบบ", type="primary", width="stretch")

        st.button("ยังไม่มีบัญชี? สมัครสมาชิก", on_click=go, args=("register",), width="stretch")

    if submitted:
        if check_login(user_id.strip(), password):
            st.session_state.user_id = user_id.strip()
            go("home")
            st.rerun()
        else:
            st.error("เลขประจำตัวหรือรหัสผ่านไม่ถูกต้อง")


# ---------- หน้าสมัครสมาชิก ----------
def register_page():
    header()

    st.markdown(
        "<h2 style='text-align:center'>สร้างบัญชีผู้ใช้</h2>"
        "<p style='text-align:center;color:#888'>สมัครสมาชิกเพื่อเริ่มใช้งาน</p>",
        unsafe_allow_html=True
    )

    with st.container(border=True):
        with st.form("register_form", border=False):
            user_id = st.text_input("เลขประจำตัว", max_chars=20).strip()
            name = st.text_input("ชื่อ-นามสกุล", max_chars=80).strip()
            class_role = st.text_input("ชั้น/ห้อง หรือตำแหน่ง", max_chars=40).strip()
            password = st.text_input("รหัสผ่าน (อย่างน้อย 8 ตัว)", type="password")
            confirm = st.text_input("ยืนยันรหัสผ่าน", type="password")
            submitted = st.form_submit_button("ยืนยันการสมัครสมาชิก", type="primary", width="stretch")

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


# ---------- ตารางประวัติ ----------
def show_table(rows):
    if rows:
        st.dataframe(rows, hide_index=True, width="stretch")
    else:
        st.info("ยังไม่มีรายการเติมเงิน")


# ---------- หน้าหลัก Dashboard ----------
def home_page(user):
    header()

    # html.escape กันไม่ให้ชื่อที่ผู้ใช้กรอกถูกตีความเป็นโค้ด HTML
    st.markdown(
        f"<h2>สวัสดี, {html.escape(user['full_name'])}</h2>"
        f"<p style='color:#888'>ชั้น/ตำแหน่ง: {html.escape(user['class_role'])}</p>",
        unsafe_allow_html=True
    )

    with st.container(border=True):
        st.metric("ยอดเงินคงเหลือ", f"{user['balance'] / 100:,.2f} บาท")
        st.badge(f"สถานะบัตร: {user['card_status']}", icon=":material/check_circle:", color="green")

    st.markdown("### เมนูการใช้งาน")

    tab_topup, tab_history, tab_profile = st.tabs(["💳 เติมเงิน", "📋 ประวัติ", "👤 ข้อมูลผู้ใช้"])

    with tab_topup:
        st.markdown("#### เติมเงินเข้าบัญชี")
        st.write("เติมเงินเข้าระบบโรงอาหารได้ง่าย ๆ")
        st.button("＋ เติมเงินออนไลน์", type="primary", on_click=go, args=("topup",), width="stretch")
        st.markdown("#### รายการล่าสุด")
        show_table(get_history(user["user_id"], 5))

    with tab_history:
        st.markdown("#### ประวัติการเติมเงินทั้งหมด")
        show_table(get_history(user["user_id"]))

    with tab_profile:
        st.markdown("#### ข้อมูลบัญชี")
        with st.container(border=True):
            st.write(f"**เลขประจำตัว:** {user['user_id']}")
            st.write(f"**ชื่อ-นามสกุล:** {user['full_name']}")
            st.write(f"**ชั้น/ห้อง:** {user['class_role']}")
            st.write(f"**สถานะบัตร:** {user['card_status']}")

    st.button("ออกจากระบบ", on_click=logout, key="main_logout", width="stretch")


# ---------- หน้าเติมเงิน ----------
def topup_page(user):
    header()

    st.markdown(
        "<h2 style='text-align:center'>เติมเงินเข้าบัญชี</h2>"
        "<p style='text-align:center;color:#888'>เลือกจำนวนเงินที่ต้องการเติม</p>",
        unsafe_allow_html=True
    )

    with st.container(border=True):
        st.metric("ยอดเงินปัจจุบัน", f"{user['balance'] / 100:,.2f} บาท")

        st.markdown("### เลือกจำนวนเงินด่วน")
        st.caption("สามารถกดหลายครั้งเพื่อบวกจำนวนเงินได้")

        cols = st.columns(4)
        for col, value in zip(cols, (20, 50, 100, 200)):
            with col:
                st.button(f"+{value}", on_click=add_quick, args=(value,), width="stretch")

        st.markdown("### ระบุจำนวนเงิน")
        st.number_input("จำนวนเงิน (บาท)", min_value=0.0, max_value=MAX_TOPUP, step=1.0,
                        format="%.2f", key="amount")
        st.caption("เติมเงินได้สูงสุด 5,000 บาทต่อครั้ง")
        st.button("ล้างจำนวนเงิน", on_click=clear_amount, type="tertiary")

        if st.session_state.pop("topup_error", False):
            st.error("จำนวนเงินต้องมากกว่า 0 บาท")

        st.divider()

        st.button("ยืนยันจำนวนเงินและสร้าง QR Code", type="primary", on_click=make_qr,
                  icon=":material/qr_code_2:", width="stretch")
        st.button("ย้อนกลับหน้าหลัก", on_click=go, args=("home",), width="stretch")


# ---------- หน้า QR Code ----------
def qr_page():
    header()

    satang = st.session_state.pay_satang
    ref = st.session_state.request_id[:8].upper()

    # ข้อความใน QR เป็นข้อมูลทดสอบ ไม่ใช่พร้อมเพย์ โอนเงินจริงไม่ได้
    image = io.BytesIO()
    qrcode.make(f"DEMO|YUPPARAJ-CANTEEN|REF={ref}|THB={satang / 100:.2f}").save(image, format="PNG")

    st.markdown(
        "<h2 style='text-align:center'>QR Code</h2>"
        "<p style='text-align:center;color:#888'>ตรวจสอบยอดเงินก่อนยืนยัน</p>",
        unsafe_allow_html=True
    )

    with st.container(border=True, horizontal_alignment="center"):
        st.subheader("สแกน QR Code", width="content")
        st.image(image.getvalue(), width=250)
        st.metric("ยอดที่ต้องชำระ", f"{satang / 100:,.2f} บาท", width="content")
        st.caption(f"รหัสอ้างอิง: {ref}", width="content")
        st.info("QR Code นี้เป็นข้อมูลจำลอง ไม่ใช่ QR สำหรับโอนเงินจริง")
        st.button("ยืนยันการชำระเงิน (จำลอง)", type="primary", on_click=confirm_payment, width="stretch")
        st.button("ยกเลิก", on_click=go, args=("topup",), width="stretch")


# ---------- หน้าเติมเงินสำเร็จ ----------
def success_page(user):
    header()

    with st.container(border=True, horizontal_alignment="center"):
        st.markdown(
            "<div style='font-size:65px;text-align:center'>✅</div>"
            "<h2 style='text-align:center;color:#a80058'>เติมเงินสำเร็จ!</h2>"
            "<p style='text-align:center;color:#888'>บันทึกรายการลงในระบบเรียบร้อย</p>",
            unsafe_allow_html=True
        )
        st.metric("ยอดเงินที่เติม", f"{st.session_state.get('last_amount', 0) / 100:,.2f} บาท")
        st.metric("ยอดเงินคงเหลือใหม่", f"{user['balance'] / 100:,.2f} บาท")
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
