    st.subheader("สแกน QR Code")
    amount = st.session_state.topup_amount
    reference = f"DEMO-YRC-{st.session_state.student_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    st.markdown('<div class="panel" style="text-align:center">', unsafe_allow_html=True)
    st.write("สแกน QR Code เพื่อชำระเงิน")
    st.image(qr_image(f"DEMO PAYMENT ONLY | {reference} | {amount} THB"), width=230)
    st.markdown(f'<div class="balance-label">ยอดชำระ</div><div class="balance-value">{amount:,.2f} บาท</div>', unsafe_allow_html=True)
    st.caption(f"เลขอ้างอิง: {reference}")
    st.warning("QR นี้เป็น QR จำลองสำหรับทดสอบหน้าจอเท่านั้น ไม่สามารถใช้ชำระเงินจริงได้")
    st.markdown('</div>', unsafe_allow_html=True)
    if st.button("ยืนยันการชำระเงิน (โหมดทดลอง)", type="primary", use_container_width=True):
        st.session_state.balance += amount
        st.session_state.last_topup = amount
        st.session_state.history.insert(0, {
            "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "detail": "เติมเงินเข้าระบบ",
            "amount": float(amount),
            "status": "สำเร็จ (ทดลอง)",
        })
        go("success")
    if st.button("ยกเลิก / กลับไปแก้ไขจำนวนเงิน", use_container_width=True):
        go("topup")

# ---------- Success ----------
elif st.session_state.page == "success":
    st.subheader("ทำรายการสำเร็จ")
    st.markdown('<div class="panel" style="text-align:center;padding:28px 18px">', unsafe_allow_html=True)
    st.markdown('<div class="success-circle">✓</div>', unsafe_allow_html=True)
    st.markdown('<h2 style="color:#16834b;margin-bottom:4px">เติมเงินสำเร็จ</h2>', unsafe_allow_html=True)
    st.write(f"ยอดเติมเงิน {st.session_state.last_topup:,.2f} บาท")
    st.markdown(f'<div class="balance-label">ยอดเงินคงเหลือใหม่</div><div class="balance-value">{st.session_state.balance:,.2f} บาท</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
    if st.button("กลับสู่หน้าหลัก", type="primary", use_container_width=True):
        go("dashboard")

# ---------- History ----------
elif st.session_state.page == "history":
    st.subheader("ประวัติการทำรายการ")
    for item in st.session_state.history:
        amount = item["amount"]
        sign = "+" if amount >= 0 else ""
        st.markdown(f"""
        <div class="panel" style="padding:14px 16px">
          <div style="display:flex;justify-content:space-between;gap:10px">
            <b>{item['detail']}</b><b>{sign}{amount:,.2f} บาท</b>
          </div>
          <div class="muted">{item['date']} · {item['status']}</div>
        </div>
        """, unsafe_allow_html=True)
