-- ============================================================================
-- Medicine Overdose Risk Prediction System (Academic Demonstration)
-- MySQL Database Schema Reference
-- Note: Django migrations (`python manage.py migrate`) create and manage these
-- exact tables automatically once the database exists.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS `medicine_overdose_db`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `medicine_overdose_db`;

CREATE TABLE IF NOT EXISTS `users` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
  `password` VARCHAR(128) NOT NULL,
  `last_login` DATETIME(6) NULL,
  `is_superuser` TINYINT(1) NOT NULL DEFAULT 0,
  `username` VARCHAR(150) NOT NULL UNIQUE,
  `first_name` VARCHAR(150) NOT NULL DEFAULT '',
  `last_name` VARCHAR(150) NOT NULL DEFAULT '',
  `email` VARCHAR(254) NOT NULL UNIQUE,
  `is_staff` TINYINT(1) NOT NULL DEFAULT 0,
  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
  `date_joined` DATETIME(6) NOT NULL,
  `role` VARCHAR(20) NOT NULL DEFAULT 'patient',
  `phone` VARCHAR(20) NOT NULL DEFAULT '',
  `created_at` DATETIME(6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `patients` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
  `user_id` BIGINT NOT NULL UNIQUE,
  `age` INT UNSIGNED NOT NULL,
  `weight_kg` DECIMAL(6,2) NOT NULL,
  `gender` VARCHAR(20) NOT NULL DEFAULT 'Prefer not to say',
  `blood_group` VARCHAR(10) NOT NULL DEFAULT '',
  `allergies` TEXT NOT NULL,
  `liver_disease` TINYINT(1) NOT NULL DEFAULT 0,
  `kidney_disease` TINYINT(1) NOT NULL DEFAULT 0,
  `alcohol_use` TINYINT(1) NOT NULL DEFAULT 0,
  `chronic_conditions` TEXT NOT NULL,
  `current_medications` TEXT NOT NULL,
  `emergency_contact` VARCHAR(120) NOT NULL DEFAULT '',
  `created_at` DATETIME(6) NOT NULL,
  `updated_at` DATETIME(6) NOT NULL,
  CONSTRAINT `fk_patients_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `doctors` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
  `user_id` BIGINT NOT NULL UNIQUE,
  `specialization` VARCHAR(120) NOT NULL,
  `license_number` VARCHAR(60) NOT NULL UNIQUE,
  `hospital_affiliation` VARCHAR(160) NOT NULL DEFAULT '',
  `years_experience` INT UNSIGNED NOT NULL DEFAULT 0,
  `is_verified` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME(6) NOT NULL,
  CONSTRAINT `fk_doctors_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `prediction_records` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
  `patient_id` BIGINT NOT NULL,
  `age` INT UNSIGNED NOT NULL,
  `weight_kg` DECIMAL(6,2) NOT NULL,
  `medicine_name` VARCHAR(120) NOT NULL,
  `medicine_category` VARCHAR(80) NOT NULL,
  `dosage_mg` DECIMAL(10,3) NOT NULL,
  `frequency_per_day` INT UNSIGNED NOT NULL,
  `duration_days` INT UNSIGNED NOT NULL,
  `concurrent_medications_count` INT UNSIGNED NOT NULL DEFAULT 0,
  `liver_impairment` TINYINT(1) NOT NULL DEFAULT 0,
  `kidney_impairment` TINYINT(1) NOT NULL DEFAULT 0,
  `alcohol_use` TINYINT(1) NOT NULL DEFAULT 0,
  `medical_history_notes` TEXT NOT NULL,
  `total_daily_dose_mg` DECIMAL(12,3) NOT NULL,
  `dose_per_kg` DECIMAL(10,4) NOT NULL,
  `predicted_risk` VARCHAR(20) NOT NULL,
  `confidence_score` DECIMAL(5,2) NOT NULL,
  `prob_low` DECIMAL(5,2) NOT NULL,
  `prob_moderate` DECIMAL(5,2) NOT NULL,
  `prob_high` DECIMAL(5,2) NOT NULL,
  `explanation_json` JSON NOT NULL,
  `safety_alert_message` TEXT NOT NULL,
  `model_version` VARCHAR(60) NOT NULL,
  `created_at` DATETIME(6) NOT NULL,
  CONSTRAINT `fk_predictions_patient` FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`) ON DELETE CASCADE,
  INDEX `idx_predictions_risk` (`predicted_risk`),
  INDEX `idx_predictions_created` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `consultations` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
  `prediction_record_id` BIGINT NOT NULL,
  `patient_id` BIGINT NOT NULL,
  `doctor_id` BIGINT NULL,
  `status` VARCHAR(30) NOT NULL DEFAULT 'Pending Review',
  `patient_note` TEXT NOT NULL,
  `doctor_comments` TEXT NOT NULL,
  `recommendation_summary` TEXT NOT NULL,
  `reviewed_at` DATETIME(6) NULL,
  `created_at` DATETIME(6) NOT NULL,
  `updated_at` DATETIME(6) NOT NULL,
  CONSTRAINT `fk_consultations_prediction` FOREIGN KEY (`prediction_record_id`) REFERENCES `prediction_records` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_consultations_patient` FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_consultations_doctor` FOREIGN KEY (`doctor_id`) REFERENCES `doctors` (`id`) ON DELETE SET NULL,
  INDEX `idx_consultations_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
