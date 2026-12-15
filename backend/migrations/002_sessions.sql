DROP TABLE IF EXISTS sessions;

CREATE TABLE sessions (
    id CHAR(36) PRIMARY KEY,
    session_token VARCHAR(128) UNIQUE NOT NULL,
    user_id CHAR(36) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL,
    INDEX idx_sessions_user_id (user_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);