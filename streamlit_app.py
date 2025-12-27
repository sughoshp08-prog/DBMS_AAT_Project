import streamlit as st
import requests
import pyodbc

st.set_page_config(page_title="Game Store UI", layout="wide")

st.title("Game Management (DBMS Lab AAT)")

# --- Configuration ---
st.sidebar.header("Configuration")
sql_api = st.sidebar.text_input("SQL API base URL", "http://localhost:8000")

sql_conn_str = st.sidebar.text_area(
    "SQL Server connection string (for achievement query)",
    value=("DRIVER={ODBC Driver 17 for SQL Server};"
           "SERVER=localhost;DATABASE=Game_Management_System;Trusted_Connection=yes;")
)

if 'user' not in st.session_state:
    st.session_state.user = None

def _next_user_id_from_sql():
    try:
        res = requests.get(f"{sql_api}/users/", timeout=5)
        if not res.ok:
            return None
        users = res.json()
        max_id = 0
        for u in users:
            try:
                uid = int(u.get('user_id') or 0)
                if uid > max_id:
                    max_id = uid
            except Exception:
                continue
        return max_id + 1
    except Exception:
        return None

def register(username, email, password):
    # SQL backend requires an explicit user_id; compute next id via GET /users/
    uid = _next_user_id_from_sql()
    if uid is None:
        st.error("Could not determine next user id from SQL API")
        return None
    try:
        res = requests.post(f"{sql_api}/users/", params={
            "user_id": uid,
            "username": username,
            "email": email,
            "password": password
        }, timeout=5)
        return res
    except Exception as e:
        st.error(f"Registration request failed: {e}")

def login(email, password):
    try:
        res = requests.post(f"{sql_api}/login/", params={"email": email, "password": password}, timeout=5)
        return res
    except Exception as e:
        st.error(f"Login request failed: {e}")

def get_games():
    try:
        res = requests.get(f"{sql_api}/games/", timeout=5)
        if res.ok:
            return res.json()
        st.error(f"Failed to fetch games: {res.text}")
    except Exception as e:
        st.error(f"Error fetching games: {e}")
    return []

def get_purchases():
    try:
        res = requests.get(f"{sql_api}/purchases/", timeout=5)
        if res.ok:
            return res.json()
        st.error(f"Failed to fetch purchases: {res.text}")
    except Exception as e:
        st.error(f"Error fetching purchases: {e}")
    return []

def create_purchase(user_id, game_id, game_name):
    try:
        # backend takes price from Game table; do not send price
        res = requests.post(f"{sql_api}/purchases/", params={"user_id": user_id, "game_id": game_id, "game_name": game_name}, timeout=5)
        return res
    except Exception as e:
        st.error(f"Purchase request failed: {e}")

def delete_purchase(purchase_id):
    try:
        res = requests.delete(f"{sql_api}/purchases/{purchase_id}", timeout=5)
        return res
    except Exception as e:
        st.error(f"Delete request failed: {e}")

with st.sidebar:
    st.subheader("Account")
    if st.session_state.user is None:
        auth_sel = st.radio("Action", ["Login", "Register"])
        if auth_sel == "Register":
            r_user = st.text_input("Username", key="r_user")
            r_email = st.text_input("Email", key="r_email")
            r_pass = st.text_input("Password", type="password", key="r_pass")
            if st.button("Create account"):
                res = register(r_user, r_email, r_pass)
                if res is not None and res.ok:
                    st.success("Account created — please log in")
                elif res is not None:
                    st.error(res.text)
        else:
            l_email = st.text_input("Email", key="l_email")
            l_pass = st.text_input("Password", type="password", key="l_pass")
            if st.button("Login"):
                res = login(l_email, l_pass)
                if res is not None and res.ok:
                    data = res.json()
                    st.session_state.user = {"user_id": data.get("user_id"), "username": data.get("username")}
                    st.success(f"Welcome {data.get('username')}")
                elif res is not None:
                    st.error(res.text)
    else:
        st.markdown(f"**Logged in:** {st.session_state.user.get('username')} (id={st.session_state.user.get('user_id')})")
        if st.button("Logout"):
            st.session_state.user = None

st.header("Features")
tabs = st.tabs(["Browse Games", "Purchase Game", "My Purchases", "Delete Purchase"]) 

# --- Browse Games ---
with tabs[0]:
    st.subheader("Available Games")
    games = get_games()
    if games:
        for g in games:
            st.write(f"{g.get('game_id')}: {g.get('name')} — {g.get('genre') or ''} (price: {g.get('price')})")
    else:
        st.info("No games found or could not fetch games.")

# --- Purchase Game ---
with tabs[1]:
    st.subheader("Purchase Game")
    if st.session_state.user is None:
        st.info("Please login to purchase games.")
    else:
        games = get_games() or []
        # map label -> dict with id and price for display
        game_options = {f"{g.get('game_id')} - {g.get('name')} (₹{g.get('price')})": {"id": g.get('game_id'), "price": g.get('price')} for g in games}
        if game_options:
            sel = st.selectbox("Select game", list(game_options.keys()))

            if st.button("Buy"):
                gid = game_options[sel]["id"]
                res = create_purchase(st.session_state.user['user_id'], gid)
                if res is not None and res.ok:
                    try:
                        data = res.json()
                        st.success(f"Purchase created (price: {data.get('price')})")
                    except Exception:
                        st.success("Purchase created")
                elif res is not None:
                    st.error(res.text)
        else:
            st.info("No games available to purchase")

# --- My Purchases ---
with tabs[2]:
    st.subheader("My Purchases")
    if st.session_state.user is None:
        st.info("Login to view purchases")
    else:
        purchases = get_purchases()
        mine = [p for p in purchases if p.get('user_id') == st.session_state.user['user_id']]
        if mine:
            for p in mine:
                st.write(f"Purchase {p.get('purchase_id')}: Game {p.get('game_id')} - ({p.get('game_name')}) — Price {p.get('price')} ")
        else:
            st.info("No purchases found for this user.")

# --- Delete Purchase ---
with tabs[3]:
    st.subheader("Delete Purchase")
    if st.session_state.user is None:
        st.info("Login to delete purchases")
    else:
        purchases = get_purchases()
        mine = [p for p in purchases if p.get('user_id') == st.session_state.user['user_id']]
        if mine:
            options = {f"{p.get('purchase_id')} - Game {p.get('game_id')} (₹{p.get('price')})": p.get('purchase_id') for p in mine}
            sel = st.selectbox("Select purchase to delete", list(options.keys()))
            if st.button("Delete"):
                pid = options[sel]
                res = delete_purchase(pid)
                if res is not None and res.ok:
                    st.success("Purchase deleted")
                elif res is not None:
                    st.error(res.text)
        else:
            st.info("No purchases to delete")


