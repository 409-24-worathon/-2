from datetime import datetime
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Yupparaj Canteen Top-up", page_icon="🏫", layout="centered"
)

USERS_DB = {
    "66001": {
        "password": "1234",
        "name": "ด.ช. ยุพราช เรียนดี",
        "class_dept": "ม.3/1",
        "role": "นักเรียน",
        "status": "ปกติ",
        "balance": 150.00,
    },
    "T001": {
        "password": "admin",
        "name": "ครูสมศรี ใจดี",
        "class_dept": "กลุ่มสาระฯ วิทยาศาสตร์",
        "role": "บุคลากร",
        "status": "ปกติ",
        "balance": 320.00,
    },
}

if "logged_in" not in st.session_state:
  st.session_state.logged_in = False
if "user_id" not in st.session_state:
  st.session_state.user_id = None
if "page" not in st.session_state:
  st.session_state.page = "dashboard"
if "topup_amount" not in st.session_state:
  st.session_state.topup_amount = 100.00
if "last_topup" not in st.session_state:
  st.session_state.last_topup = 0.00
if "users_data" not in st.session_state:
  st.session_state.users_data = USERS_DB.copy()

if "transactions" not in st.session_state:
  st.session_state.transactions = [
      {
          "user_id": "66001",
          "วันที่-เวลา": "14 ธ.ค. 2026 12:15",
          "รายการ": "ซื้ออาหารกลางวัน",
          "จำนวนเงิน (บาท)": "-45.00",
          "สถานะ": "สำเร็จ",
      },
      {
          "user_id": "66001",
          "วันที่-เวลา": "13 ธ.ค. 2026 08:30",
          "รายการ": "เติมเงินออนไลน์",
          "จำนวนเงิน (บาท)": "+100.00",
          "สถานะ": "สำเร็จ",
      },
      {
          "user_id": "T001",
          "วันที่-เวลา": "14 ธ.ค. 2026 11:45",
          "รายการ": "ซื้อเครื่องดื่ม",
          "จำนวนเงิน (บาท)": "-30.00",
          "สถานะ": "สำเร็จ",
      },
  ]


def go_to_page(page_name):
  st.session_state.page = page_name


def logout():
  st.session_state.logged_in = False
  st.session_state.user_id = None
  st.session_state.page = "dashboard"


def show_login_page():
  st.markdown("##### 🏫 โรงเรียนยุพราชวิทยาลัย (Yupparaj Wittayalai)")
  st.title("ระบบเติมเงินโรงอาหารออนไลน์")
  st.caption("Yupparaj Canteen Top-up System")
  st.divider()

  with st.form("login_form"):
    user_id = st.text_input(
        "เลขประจำตัวนักเรียน / บุคลากร", placeholder="เช่น 66001 หรือ T001"
    )
    password = st.text_input(
        "รหัสผ่าน", type="password", placeholder="กรอกรหัสผ่าน (เช่น 1234)"
    )
    submitted = st.form_submit_button(
        "เข้าสู่ระบบ (Login)", type="primary", use_container_width=True
    )

    if submitted:
      if (
          user_id in st.session_state.users_data
          and st.session_state.users_data[user_id]["password"] == password
      ):
        st.session_state.logged_in = True
        st.session_state.user_id = user_id
        st.session_state.page = "dashboard"
        st.rerun()
      else:
        st.error(
            "⚠️ ข้อมูลผิดพลาด: เลขประจำตัวหรือรหัสผ่านไม่ถูกต้อง กรุณาลองใหม่อีกครั้ง"
        )

  st.info(
      "💡 **ข้อมูลสำหรับทดสอบระบบ:**\n- นักเรียน: รหัส `66001` / รหัสผ่าน"
      " `1234`\n- บุคลากร: รหัส `T001` / รหัสผ่าน `admin`"
  )


def show_dashboard_page():
  user = st.session_state.users_data[st.session_state.user_id]

  col_head1, col_head2 = st.columns([4, 1])
  with col_head1:
    st.subheader(f"👋 ยินดีต้อนรับ: {user['name']} ({user['class_dept']})")
  with col_head2:
    if st.button("ออกจากระบบ", use_container_width=True):
      logout()
      st.rerun()

  col1, col2 = st.columns(2)
  with col1:
    st.metric(label="💳 ยอดเงินคงเหลือปัจจุบัน", value=f"{user['balance']:,.2f} บาท")
  with col2:
    st.metric(label="🛡️ สถานะระบบ / บัตร", value=user["status"])

  st.divider()

  tab1, tab2, tab3 = st.tabs(["💰 เติมเงิน", "📜 ประวัติการเงิน", "👤 ข้อมูลผู้ใช้"])

  with tab1:
    st.write("ต้องการเติมเงินเข้าบัตรโรงอาหารออนไลน์ กดปุ่มด้านล่างเพื่อดำเนินการ")
    if st.button(
        "➕ เติมเงินตอนนี้ (Top-up Now)", type="primary", use_container_width=True
    ):
      go_to_page("topup")
      st.rerun()

  with tab2:
    st.write("**ประวัติการทำรายการล่าสุด (Recent Transactions)**")
    user_tx = [
        tx
        for tx in st.session_state.transactions
        if tx["user_id"] == st.session_state.user_id
    ]
    if user_tx:
      df = pd.DataFrame(user_tx).drop(columns=["user_id"])
      st.dataframe(df, use_container_width=True, hide_index=True)
    else:
      st.info("ยังไม่มีประวัติการทำรายการ")

  with tab3:
    st.write("**ข้อมูลบัญชีผู้ใช้งาน**")
    st.write(f"- **เลขประจำตัว:** {st.session_state.user_id}")
    st.write(f"- **ชื่อ-นามสกุล:** {user['name']}")
    st.write(f"- **ระดับชั้น / แผนก:** {user['class_dept']}")
    st.write(f"- **ประเภทผู้ใช้งาน:** {user['role']}")
    st.write(f"- **สถานะบัญชี:** {user['status']}")


def show_topup_page():
  if st.button("⬅️ ย้อนกลับหน้าหลัก"):
    go_to_page("dashboard")
    st.rerun()

  st.header("เติมเงินออนไลน์ (Online Top-up)")
  st.write("**เลือกจำนวนเงินด่วน (Quick Select):**")

  q1, q2, q3, q4 = st.columns(4)
  if q1.button("+20 บาท", use_container_width=True):
    st.session_state.topup_amount = 20.00
  if q2.button("+50 บาท", use_container_width=True):
    st.session_state.topup_amount = 50.00
  if q3.button("+100 บาท", use_container_width=True):
    st.session_state.topup_amount = 100.00
  if q4.button("+200 บาท", use_container_width=True):
    st.session_state.topup_amount = 200.00

  amount = st.number_input(
      "หรือป้อนจำนวนเงินที่ต้องการเติม (บาท):",
      min_value=10.0,
      max_value=5000.0,
      value=float(st.session_state.topup_amount),
      step=10.0,
      format="%.2f",
  )
  st.session_state.topup_amount = amount

  with st.expander("📱 แสดง QR Code สำหรับชำระเงิน (PromptPay)", expanded=True):
    st.info(
        f"กรุณาสแกน QR Code เพื่อชำระเงินจำนวน **{amount:,.2f} บาท** เข้าบัญชี"
        " โรงอาหารโรงเรียนยุพราชวิทยาลัย"
    )
    st.image(
        f"https://api.qrserver.com/v1/create-qr-code/?size=180x180&data=YupparajCanteenTopup_{amount}",
        width=180,
    )

  confirm_check = st.checkbox("ฉันได้ทำการโอนเงินและตรวจสอบยอดเงินถูกต้องแล้ว")

  col_btn1, col_btn2 = st.columns(2)
  with col_btn1:
    if st.button(
        "✅ ยืนยันการเติมเงิน (Confirm Top-up)",
        type="primary",
        use_container_width=True,
    ):
      if not confirm_check:
        st.warning(
            "⚠️ กรุณาติ๊กถูกช่องยืนยันการโอนเงินก่อนกดปุ่มยืนยัน"
        )
      else:
        uid = st.session_state.user_id
        st.session_state.users_data[uid]["balance"] += amount
        st.session_state.last_topup = amount

        now_str = datetime.now().strftime("%d ธ.ค. %Y %H:%M")
        st.session_state.transactions.insert(
            0,
            {
                "user_id": uid,
                "วันที่-เวลา": now_str,
                "รายการ": "เติมเงินออนไลน์",
                "จำนวนเงิน (บาท)": f"+{amount:,.2f}",
                "สถานะ": "สำเร็จ",
            },
        )
        go_to_page("success")
        st.rerun()

  with col_btn2:
    if st.button("❌ ยกเลิก / กลับหน้าหลัก", use_container_width=True):
      go_to_page("dashboard")
      st.rerun()


def show_success_page():
  user = st.session_state.users_data[st.session_state.user_id]

  st.success("### ✅ เติมเงินสำเร็จ! (Top-up Success)")
  st.write(
      f"ระบบได้ทำการเพิ่มยอดเงินจำนวน **{st.session_state.last_topup:,.2f} บาท**"
      " เข้าบัญชีเรียบร้อยแล้ว"
  )

  st.metric(
      label="ยอดเงินคงเหลือล่าสุดของคุณ",
      value=f"{user['balance']:,.2f} บาท",
      delta=f"+{st.session_state.last_topup:,.2f} บาท",
  )

  st.info("💳 ยอดเงินใหม่พร้อมใช้งานที่โรงอาหารทันที")

  if st.button(
      "🏠 กลับสู่หน้าหลัก (Back to Dashboard)", type="primary", use_container_width=True
  ):
    go_to_page("dashboard")
    st.rerun()


if not st.session_state.logged_in:
  show_login_page()
else:
  with st.sidebar:
    st.title("🏫 Yupparaj Canteen")
    st.write(
        f"ผู้ใช้งาน:"
        f" **{st.session_state.users_data[st.session_state.user_id]['name']}**"
    )
    st.divider()
    if st.button("🏠 หน้าหลัก (Dashboard)", use_container_width=True):
      go_to_page("dashboard")
      st.rerun()
    if st.button("💰 เติมเงินออนไลน์ (Top-up)", use_container_width=True):
      go_to_page("topup")
      st.rerun()
    st.divider()
    if st.button("🚪 ออกจากระบบ (Logout)", use_container_width=True):
      logout()
      st.rerun()

  if st.session_state.page == "dashboard":
    show_dashboard_page()
  elif st.session_state.page == "topup":
    show_topup_page()
  elif st.session_state.page == "success":
    show_success_page()
