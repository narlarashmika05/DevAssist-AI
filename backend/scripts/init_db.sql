-- Run ONCE as MySQL root. Replace YOUR_STRONG_PASSWORD before running
-- (use the same value as DB_PASSWORD in backend/.env).

CREATE DATABASE IF NOT EXISTS devassist
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Test database used by pytest from Module 2 onwards
CREATE DATABASE IF NOT EXISTS devassist_test
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'devassist_user'@'localhost' IDENTIFIED BY 'Rashmika@123';

-- Least privilege: only these two databases, not the whole server.
GRANT ALL PRIVILEGES ON devassist.*      TO 'devassist_user'@'localhost';
GRANT ALL PRIVILEGES ON devassist_test.* TO 'devassist_user'@'localhost';
FLUSH PRIVILEGES;
