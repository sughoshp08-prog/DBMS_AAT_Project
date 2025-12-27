create database Game_Management_System;
use Game_Management_System;
Go

--Create Tables


CREATE TABLE Users (
    user_id INT PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    password VARCHAR(100) NOT NULL,
    email_id VARCHAR(100) UNIQUE NOT NULL,
    join_date DATE
);
CREATE TABLE Game (
    game_id INT PRIMARY KEY,
    game_name VARCHAR(100) NOT NULL,
    genre VARCHAR(50),
    developer VARCHAR(100),
    patches VARCHAR(100)
);
CREATE TABLE User_Owns_Game (
    user_id INT,
    game_id INT,
    PRIMARY KEY (user_id, game_id),
    FOREIGN KEY (user_id) REFERENCES Users(user_id),
    FOREIGN KEY (game_id) REFERENCES Game(game_id)
);
CREATE TABLE Purchases (
    purchase_id INT PRIMARY KEY,
    user_id INT,
    game_id INT,
    price DECIMAL(10,2),
    FOREIGN KEY (user_id) REFERENCES Users(user_id),
    FOREIGN KEY (game_id) REFERENCES Game(game_id)
);

CREATE TABLE Achievements (
    achiev_id INT,
    game_id INT,
    description VARCHAR(200),
    PRIMARY KEY (achiev_id, game_id),
    FOREIGN KEY (game_id) REFERENCES Game(game_id)
);

CREATE TABLE User_Gets_Acheivements(
	user_id INT,
	achiev_id INT,
    game_id INT,
    description VARCHAR(200),
    PRIMARY KEY (user_id, achiev_id, game_id),
	FOREIGN KEY (user_id) REFERENCES Users(user_id),
    FOREIGN KEY (game_id) REFERENCES Game(game_id)
);
Go


alter table game add price DECIMAL(10,2);