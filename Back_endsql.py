from fastapi import FastAPI, HTTPException
import pyodbc
from datetime import datetime

app = FastAPI()

# ---------------- DATABASE CONNECTION ----------------
conn = pyodbc.connect(
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"
    "DATABASE=Game_Management_System;"
    "Trusted_Connection=yes;"
)
cursor = conn.cursor()

# ------------------ USERS CRUD + LOGIN ------------------

# CREATE
@app.post("/users/")
def create_user(user_id: int, username: str, email: str, password: str):
    # join_date will use current date
    cursor.execute(
        "INSERT INTO Users (user_id, username, email_id, password, join_date) VALUES (?, ?, ?, ?, ?)",
        (user_id, username, email, password, datetime.now().date())
    )
    conn.commit()
    return {"message": "User created"}


# READ (all users)
@app.get("/users/")
def get_users():
    cursor.execute("SELECT user_id, username, email_id, join_date FROM Users")
    rows = cursor.fetchall()
    return [{"user_id": r.user_id, "username": r.username, "email_id": r.email_id, "join_date": str(r.join_date)} for r in rows]


# UPDATE (username)
@app.put("/users/{user_id}")
def update_user(user_id: int, username: str):
    cursor.execute(
        "UPDATE Users SET username=? WHERE user_id=?",
        (username, user_id)
    )
    conn.commit()
    return {"message": "User updated"}


# DELETE
@app.delete("/users/{user_id}")
def delete_user(user_id: int):
    cursor.execute("DELETE FROM Users WHERE user_id=?", user_id)
    conn.commit()
    return {"message": "User deleted"}


# LOGIN
@app.post("/login/")
def login(email: str, password: str):
    cursor.execute(
        "SELECT user_id, username FROM Users WHERE email_id=? AND password=?",
        (email, password)
    )
    user = cursor.fetchone()

    if user is None:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    return {
        "message": "Login successful",
        "user_id": user.user_id,
        "username": user.username
    }

# ------------------ Game CRUD ------------------

def _next_id(table: str, id_col: str):
    cursor.execute(f"SELECT MAX({id_col}) as maxid FROM {table}")
    row = cursor.fetchone()
    maxid = getattr(row, 'maxid', None) if row is not None else None
    return (maxid + 1) if maxid is not None else 1


@app.post("/games/")
def create_game(game_name: str, genre: str = None, developer: str = None, patches: str = None, price: float = 0.0):
    game_id = _next_id('Game', 'game_id')
    cursor.execute(
        "INSERT INTO Game (game_id, game_name, genre, developer, patches, price) VALUES (?, ?, ?, ?, ?, ?)",
        (game_id, game_name, genre, developer, patches, price)
    )
    conn.commit()
    return {"message": "Game added", "game_id": game_id}


@app.get("/games/")
def get_games():
    cursor.execute("SELECT game_id, game_name, genre, developer, patches, price FROM Game")
    rows = cursor.fetchall()
    return [{"game_id": r.game_id, "name": r.game_name, "genre": r.genre, "developer": r.developer, "patches": r.patches, "price": r.price} for r in rows]


@app.put("/games/{game_id}")
def update_game(game_id: int, game_name: str, genre: str = None, developer: str = None, patches: str = None, price: float = 0.0):
    cursor.execute(
        "UPDATE Game SET game_name=?, genre=?, developer=?, patches=?, price=? WHERE game_id=?",
        (game_name, genre, developer, patches, price, game_id)
    )
    conn.commit()
    return {"message": "Game updated"}


@app.delete("/games/{game_id}")
def delete_game(game_id: int):
    cursor.execute("DELETE FROM Game WHERE game_id=?", (game_id,))
    conn.commit()
    return {"message": "Game deleted"}


# ------------------ User_Owns_Game endpoints ------------------

@app.post("/owns/")
def add_ownership(user_id: int, game_id: int):
    # validate user and game exist
    cursor.execute("SELECT 1 FROM Users WHERE user_id=?", (user_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="User not found")
    cursor.execute("SELECT 1 FROM Game WHERE game_id=?", (game_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="Game not found")

    # insert if not exists
    cursor.execute("SELECT 1 FROM User_Owns_Game WHERE user_id=? AND game_id=?", (user_id, game_id))
    if cursor.fetchone() is None:
        cursor.execute("INSERT INTO User_Owns_Game (user_id, game_id) VALUES (?, ?)", (user_id, game_id))
        conn.commit()
        return {"message": "Ownership added"}
    else:
        return {"message": "Ownership already exists"}


@app.get("/owns/")
def list_ownerships():
    cursor.execute("SELECT user_id, game_id FROM User_Owns_Game")
    rows = cursor.fetchall()
    return [{"user_id": r.user_id, "game_id": r.game_id} for r in rows]


@app.delete("/owns/{user_id}/{game_id}")
def remove_ownership(user_id: int, game_id: int):
    cursor.execute("DELETE FROM User_Owns_Game WHERE user_id=? AND game_id=?", (user_id, game_id))
    conn.commit()
    return {"message": "Ownership removed"}


# ------------------ Purchases CRUD ------------------

@app.post("/purchases/")
def create_purchase(user_id: int, game_id: int):
    # validate foreign keys
    cursor.execute("SELECT 1 FROM Users WHERE user_id=?", (user_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="User not found")

    # fetch game and its price from Game table
    cursor.execute("SELECT price FROM Game WHERE game_id=?", (game_id,))
    game_row = cursor.fetchone()
    if game_row is None:
        raise HTTPException(status_code=404, detail="Game not found")

    # Expect the Game table to have a 'price' column; ensure it's set
    price_value = getattr(game_row, 'price', None)
    if price_value is None:
        raise HTTPException(status_code=400, detail="Price for selected game is not set")

    purchase_id = _next_id('Purchases', 'purchase_id')
    cursor.execute(
        "INSERT INTO Purchases (purchase_id, user_id, game_id, price) VALUES (?, ?, ?, ?)",
        (purchase_id, user_id, game_id, price_value)
    )

    # ensure ownership exists
    cursor.execute("SELECT 1 FROM User_Owns_Game WHERE user_id=? AND game_id=?", (user_id, game_id))
    if cursor.fetchone() is None:
        cursor.execute("INSERT INTO User_Owns_Game (user_id, game_id) VALUES (?, ?)", (user_id, game_id))

    conn.commit()
    return {"message": "Purchase created", "purchase_id": purchase_id, "price": float(price_value)}


@app.get("/purchases/")
def get_purchases():
    cursor.execute("SELECT purchase_id, user_id, purchases.game_id, game_name, purchases.price FROM Purchases join Game on Purchases.game_id = Game.game_id")
    rows = cursor.fetchall()
    return [{"purchase_id": r.purchase_id, "user_id": r.user_id, "game_id": r.game_id, "game_name": r.game_name, "price": float(r.price)} for r in rows]


@app.put("/purchases/{purchase_id}")
def update_purchase(purchase_id: int, price: float):
    cursor.execute("UPDATE Purchases SET price=? WHERE purchase_id=?", (price, purchase_id))
    conn.commit()
    return {"message": "Purchase updated"}


@app.delete("/purchases/{purchase_id}")
def delete_purchase(purchase_id: int):
    cursor.execute("DELETE FROM Purchases WHERE purchase_id=?", (purchase_id,))
    conn.commit()
    return {"message": "Purchase deleted"}