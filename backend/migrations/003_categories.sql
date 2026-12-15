DROP TABLE IF EXISTS categories;

CREATE TABLE categories (
    id CHAR(3) PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO categories (id, name)
VALUES ('001', 'Medical'),
    ('002', 'Emergency'),
    ('003', 'Education'),
    ('004', 'Community'),
    ('005', 'Creative');