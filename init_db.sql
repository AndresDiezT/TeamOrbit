-- ============================================
-- SCHEMA: TEAMORBIT_DB
-- Creates all tables manually to match SQLAlchemy models
-- ============================================

CREATE DATABASE IF NOT EXISTS teamorbit_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE teamorbit_db;

-- ============================================
-- USERS
-- ============================================
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    full_name VARCHAR(255),
    hashed_password VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    role VARCHAR(20) NOT NULL DEFAULT 'Usuario',
    joined_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP NOT NULL,
    last_login DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL,
    INDEX idx_users_email (email)
);

INSERT INTO users (email, full_name, hashed_password, role)
SELECT 'admin@teamorbit.com', 'Andres Diez', '$2b$12$77XJqz5/OyvFFVHwK0X6juO2yWS8yXUcAuhq0THrKxFnjHUJaZLVK', 'Administrador'
WHERE NOT EXISTS (SELECT 1 FROM users);

-- ============================================
-- BOARDS
-- ============================================
CREATE TABLE IF NOT EXISTS boards (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description VARCHAR(1024),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP NOT NULL,
    owner_id INT,
    FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ============================================
-- TABLES (BoardTable)
-- ============================================
CREATE TABLE IF NOT EXISTS tables (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    `order` INT DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP NOT NULL,
    board_id INT NOT NULL,
    FOREIGN KEY (board_id) REFERENCES boards(id) ON DELETE CASCADE
);

-- ============================================
-- TASKS
-- ============================================
CREATE TABLE IF NOT EXISTS tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    description VARCHAR(1024),
    priority ENUM('Bajo', 'Medio', 'Alto') DEFAULT 'Medio' NOT NULL,
    is_completed BOOLEAN DEFAULT FALSE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP NOT NULL,
    due_date DATETIME NULL,
    table_id INT,
    assigned_id INT,
    FOREIGN KEY (table_id) REFERENCES tables(id) ON DELETE CASCADE,
    FOREIGN KEY (assigned_id) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================
-- BOARD COLLABORATORS
-- ============================================
CREATE TABLE IF NOT EXISTS board_collaborators (
    id INT AUTO_INCREMENT PRIMARY KEY,
    role ENUM('Administrador', 'Editor', 'Espectador') DEFAULT 'Editor' NOT NULL,
    added_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    user_id INT,
    board_id INT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (board_id) REFERENCES boards(id) ON DELETE CASCADE
);
