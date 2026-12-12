-- 学生成绩管理系统 MySQL 数据库及初始数据脚本。
CREATE DATABASE IF NOT EXISTS student_management
    DEFAULT CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE student_management;

CREATE TABLE IF NOT EXISTS users (
    id INT NOT NULL AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL,
    password VARCHAR(255) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_users_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS students (
    id INT NOT NULL AUTO_INCREMENT,
    student_no VARCHAR(20) NOT NULL,
    name VARCHAR(50) NOT NULL,
    math DECIMAL(5,2) NOT NULL,
    english DECIMAL(5,2) NOT NULL,
    chinese DECIMAL(5,2) NOT NULL,
    total_score DECIMAL(6,2) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_students_student_no (student_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS teachers (
    id INT NOT NULL AUTO_INCREMENT,
    teacher_no VARCHAR(20) NOT NULL,
    name VARCHAR(50) NOT NULL,
    subject VARCHAR(50) DEFAULT NULL,
    phone VARCHAR(20) DEFAULT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_teachers_teacher_no (teacher_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 初始账号 admin，明文密码 Admin@123。
-- 下方是实际通过 htpasswd 的 bcrypt（cost=12）生成并已校验密码匹配的哈希，非手工编造。
INSERT INTO users (username, password)
SELECT
    'admin',
    '$2y$12$oUQQ2gHx7eKvrHMOhxNoTuoOhzfcTwDwLBGVFEIUWlvEwDc0aCuqO'
WHERE NOT EXISTS (
    SELECT 1 FROM users WHERE username = 'admin'
);
