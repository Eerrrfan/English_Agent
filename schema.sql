CREATE DATABASE IF NOT EXISTS english_agent CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE english_agent;

CREATE TABLE IF NOT EXISTS exams (
    id CHAR(36) NOT NULL PRIMARY KEY,
    student VARCHAR(100) NOT NULL,
    model VARCHAR(150) NOT NULL,
    status ENUM('active','finished','abandoned') NOT NULL DEFAULT 'active',
    payload JSON NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_student_updated (student, updated_at),
    INDEX idx_status_updated (status, updated_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- One active exam per exact student name is enforced by application logic.
-- Finished exams remain as historical records. The JSON payload stores the current
-- question, pending answer, all five answers, evaluations, reviews and final report.
