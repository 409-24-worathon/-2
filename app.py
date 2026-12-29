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
