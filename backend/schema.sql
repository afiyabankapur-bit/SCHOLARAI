-- SCHOLARAI MySQL 8.0 / 9.x Database Schema
CREATE DATABASE IF NOT EXISTS scholarai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE scholarai;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(150) NOT NULL,
  email VARCHAR(190) NOT NULL UNIQUE,
  mobile VARCHAR(20) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(20) NOT NULL DEFAULT 'student',
  state VARCHAR(80) NOT NULL DEFAULT 'Karnataka',
  category VARCHAR(40) NOT NULL DEFAULT 'General',
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  reset_code VARCHAR(32) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS student_profiles (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  full_name VARCHAR(150) NOT NULL,
  age INT NULL,
  gender VARCHAR(30) NULL,
  state VARCHAR(80) NOT NULL,
  district VARCHAR(100) NULL,
  category VARCHAR(40) NOT NULL,
  family_annual_income DOUBLE NULL,
  education_level VARCHAR(80) NULL,
  course_name VARCHAR(140) NULL,
  college_university VARCHAR(180) NULL,
  previous_exam_marks VARCHAR(80) NULL,
  percentage_cgpa DOUBLE NULL,
  academic_year VARCHAR(30) NULL,
  current_semester VARCHAR(40) NULL,
  disability_status VARCHAR(60) NULL DEFAULT 'None',
  residence_type VARCHAR(40) NULL DEFAULT 'Day Scholar',
  institution_type VARCHAR(40) NULL DEFAULT 'Government',
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_profile_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS scholarships (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(220) NOT NULL,
  organization VARCHAR(180) NOT NULL,
  amount VARCHAR(100) NOT NULL,
  category_type VARCHAR(80) NOT NULL,
  state_eligibility VARCHAR(80) NOT NULL DEFAULT 'All India',
  allowed_categories VARCHAR(200) NOT NULL DEFAULT 'All',
  education_level VARCHAR(120) NOT NULL DEFAULT 'All',
  allowed_courses VARCHAR(250) NOT NULL DEFAULT 'All',
  min_percentage DOUBLE NOT NULL DEFAULT 0,
  max_income DOUBLE NOT NULL DEFAULT 0,
  institution_type VARCHAR(60) NOT NULL DEFAULT 'All',
  gender_requirement VARCHAR(40) NOT NULL DEFAULT 'All',
  disability_requirement VARCHAR(40) NOT NULL DEFAULT 'All',
  eligibility_criteria TEXT NOT NULL,
  required_documents TEXT NOT NULL,
  last_date VARCHAR(20) NOT NULL,
  description TEXT NOT NULL,
  official_link VARCHAR(300) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS saved_scholarships (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  scholarship_id INT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_saved_user_sch UNIQUE (user_id, scholarship_id),
  CONSTRAINT fk_saved_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_saved_sch FOREIGN KEY (scholarship_id) REFERENCES scholarships(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS applications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  scholarship_id INT NOT NULL,
  status VARCHAR(40) NOT NULL DEFAULT 'Application Started',
  application_date VARCHAR(20) NULL,
  application_reference VARCHAR(100) NULL,
  notes TEXT NULL,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX ix_applications_user_updated_at (user_id, updated_at),
  UNIQUE INDEX uq_application_user_sch (user_id, scholarship_id),
  CONSTRAINT fk_app_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_app_sch FOREIGN KEY (scholarship_id) REFERENCES scholarships(id) ON DELETE CASCADE
);

-- Hash-only replay protection survives document deletion. Startup imports legacy hashes.
CREATE TABLE IF NOT EXISTS document_fingerprints (
  file_hash VARCHAR(64) PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS document_verifications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  document_type VARCHAR(60) NOT NULL,
  document_label VARCHAR(120) NOT NULL,
  filename VARCHAR(220) NOT NULL,
  file_hash VARCHAR(64) NOT NULL,
  encrypted_path VARCHAR(300) NULL,
  status VARCHAR(40) NOT NULL,
  anomaly_score DOUBLE NOT NULL DEFAULT 0.0,
  ocr_engine VARCHAR(60) NOT NULL,
  extracted_text_preview TEXT NULL,
  issues_json TEXT NOT NULL,
  manual_review_requested BOOLEAN NOT NULL DEFAULT FALSE,
  admin_decision VARCHAR(40) NULL,
  admin_notes TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_document_verifications_user_created_at (user_id, created_at),
  CONSTRAINT fk_doc_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS notifications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  notification_type VARCHAR(50) NOT NULL,
  title VARCHAR(180) NOT NULL,
  message TEXT NOT NULL,
  is_read BOOLEAN NOT NULL DEFAULT FALSE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_notifications_user_created_at (user_id, created_at),
  CONSTRAINT fk_notif_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chat_messages (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  sender VARCHAR(20) NOT NULL,
  text TEXT NOT NULL,
  provider VARCHAR(40) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_chat_messages_user_id (user_id, id),
  CONSTRAINT fk_chat_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chat_states (
  user_id INT PRIMARY KEY,
  enabled BOOLEAN NOT NULL DEFAULT FALSE,
  active VARCHAR(32),
  expires DATETIME,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chat_receipts (
  user_id INT NOT NULL,
  request_id VARCHAR(36) NOT NULL,
  fingerprint VARCHAR(64) NOT NULL,
  reply_id INT NOT NULL,
  PRIMARY KEY (user_id, request_id),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY (reply_id) REFERENCES chat_messages(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS activity_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NULL,
  action VARCHAR(80) NOT NULL,
  details TEXT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS contact_inquiries (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(190) NOT NULL,
  message TEXT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
