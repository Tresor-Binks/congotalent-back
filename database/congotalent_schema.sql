-- CongoTalent : base de données MySQL 8 (structure et listes de référence, sans aucun compte).
-- Import : mysql -u UTILISATEUR -p NOM_DE_LA_BASE < congotalent_schema.sql   (base vide, utf8mb4)


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;
DROP TABLE IF EXISTS `activity_events`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `activity_events` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `category` varchar(30) NOT NULL,
  `type` varchar(40) NOT NULL,
  `user_id` bigint DEFAULT NULL,
  `actor_id` bigint DEFAULT NULL,
  `description` varchar(800) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_activity_events_actor_id` (`actor_id`),
  KEY `ix_activity_events_category_created_at` (`category`,`created_at`),
  KEY `ix_activity_events_created_at` (`created_at`),
  KEY `ix_activity_events_user_id` (`user_id`),
  CONSTRAINT `fk_activity_events_actor_id` FOREIGN KEY (`actor_id`) REFERENCES `users` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_activity_events_user_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `alembic_version`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `alembic_version` (
  `version_num` varchar(32) NOT NULL,
  PRIMARY KEY (`version_num`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `application_events`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `application_events` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `application_id` bigint NOT NULL,
  `status` enum('pending','review','interview','rejected','accepted') NOT NULL,
  `note` varchar(500) NOT NULL,
  `changed_by_id` bigint DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `fk_application_events_changed_by_id` (`changed_by_id`),
  KEY `ix_application_events_application_id` (`application_id`),
  CONSTRAINT `fk_application_events_application_id` FOREIGN KEY (`application_id`) REFERENCES `applications` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_application_events_changed_by_id` FOREIGN KEY (`changed_by_id`) REFERENCES `users` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `applications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `applications` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `post_id` bigint NOT NULL,
  `applicant_id` bigint NOT NULL,
  `message` varchar(800) NOT NULL,
  `cv_file_id` bigint DEFAULT NULL,
  `status` enum('pending','review','interview','rejected','accepted') NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_applications_post_id_applicant_id` (`post_id`,`applicant_id`),
  KEY `ix_applications_applicant_id_created_at` (`applicant_id`,`created_at`),
  KEY `ix_applications_cv_file_id` (`cv_file_id`),
  KEY `ix_applications_status` (`status`),
  CONSTRAINT `fk_applications_applicant_id` FOREIGN KEY (`applicant_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_applications_cv_file_id` FOREIGN KEY (`cv_file_id`) REFERENCES `files` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_applications_post_id` FOREIGN KEY (`post_id`) REFERENCES `posts` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `comments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `comments` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `post_id` bigint NOT NULL,
  `author_id` bigint NOT NULL,
  `body` varchar(500) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_comments_author_id` (`author_id`),
  KEY `ix_comments_post_id_created_at` (`post_id`,`created_at`),
  CONSTRAINT `fk_comments_author_id` FOREIGN KEY (`author_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_comments_post_id` FOREIGN KEY (`post_id`) REFERENCES `posts` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `companies`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `companies` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` bigint NOT NULL,
  `name` varchar(150) NOT NULL,
  `legal_name` varchar(180) NOT NULL,
  `email` varchar(190) NOT NULL,
  `phone` varchar(25) NOT NULL,
  `sector` varchar(80) NOT NULL,
  `city` varchar(80) NOT NULL,
  `address` varchar(255) NOT NULL,
  `legal_form` varchar(60) NOT NULL,
  `rccm` varchar(80) NOT NULL,
  `niu` varchar(80) NOT NULL,
  `representative` varchar(150) NOT NULL,
  `representative_role` varchar(100) NOT NULL,
  `description` text NOT NULL,
  `presentation` text NOT NULL,
  `missions` text NOT NULL,
  `size` varchar(60) NOT NULL,
  `website` varchar(200) NOT NULL,
  `socials` varchar(200) NOT NULL,
  `logo_file_id` bigint DEFAULT NULL,
  `cover_file_id` bigint DEFAULT NULL,
  `verification_status` enum('unverified','verified','rejected') NOT NULL,
  `rejection_reason` varchar(500) NOT NULL,
  `verification_decided_at` datetime(6) DEFAULT NULL,
  `verification_decided_by_id` bigint DEFAULT NULL,
  `updated_at` datetime(6) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_companies_user_id` (`user_id`),
  KEY `fk_companies_verification_decided_by_id` (`verification_decided_by_id`),
  KEY `ix_companies_city` (`city`),
  KEY `ix_companies_sector` (`sector`),
  KEY `ix_companies_verification_status` (`verification_status`),
  KEY `fk_companies_cover_file_id` (`cover_file_id`),
  KEY `fk_companies_logo_file_id` (`logo_file_id`),
  CONSTRAINT `fk_companies_cover_file_id` FOREIGN KEY (`cover_file_id`) REFERENCES `files` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_companies_logo_file_id` FOREIGN KEY (`logo_file_id`) REFERENCES `files` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_companies_user_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_companies_verification_decided_by_id` FOREIGN KEY (`verification_decided_by_id`) REFERENCES `users` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `favorites`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `favorites` (
  `user_id` bigint NOT NULL,
  `post_id` bigint NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`user_id`,`post_id`),
  KEY `ix_favorites_post_id` (`post_id`),
  CONSTRAINT `fk_favorites_post_id` FOREIGN KEY (`post_id`) REFERENCES `posts` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_favorites_user_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `files`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `files` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `owner_id` bigint NOT NULL,
  `kind` enum('photo','logo','cover','cv','attachment','document','verification') NOT NULL,
  `original_name` varchar(200) NOT NULL,
  `storage_path` varchar(255) NOT NULL,
  `content_type` varchar(100) NOT NULL,
  `size_bytes` bigint NOT NULL,
  `deleted_at` datetime(6) DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_files_storage_path` (`storage_path`),
  KEY `ix_files_owner_id_kind` (`owner_id`,`kind`),
  CONSTRAINT `fk_files_owner_id` FOREIGN KEY (`owner_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `notification_preferences`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `notification_preferences` (
  `user_id` bigint NOT NULL,
  `type` enum('application','status','interaction','comment','info','offer','verification','moderation','admin') NOT NULL,
  `enabled` tinyint(1) NOT NULL,
  PRIMARY KEY (`user_id`,`type`),
  CONSTRAINT `fk_notification_preferences_user_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `notifications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `notifications` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` bigint NOT NULL,
  `type` enum('application','status','interaction','comment','info','offer','verification','moderation','admin') NOT NULL,
  `title` varchar(150) NOT NULL,
  `body` varchar(800) NOT NULL,
  `route` varchar(150) DEFAULT NULL,
  `actor_id` bigint DEFAULT NULL,
  `post_id` bigint DEFAULT NULL,
  `application_status` enum('pending','review','interview','rejected','accepted') DEFAULT NULL,
  `read_at` datetime(6) DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_notifications_actor_id` (`actor_id`),
  KEY `ix_notifications_post_id` (`post_id`),
  KEY `ix_notifications_user_id_created_at` (`user_id`,`created_at`),
  KEY `ix_notifications_user_id_read_at` (`user_id`,`read_at`),
  CONSTRAINT `fk_notifications_actor_id` FOREIGN KEY (`actor_id`) REFERENCES `users` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_notifications_post_id` FOREIGN KEY (`post_id`) REFERENCES `posts` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_notifications_user_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `password_resets`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `password_resets` (
  `user_id` bigint NOT NULL,
  `code_hash` varchar(64) NOT NULL,
  `expires_at` datetime(6) NOT NULL,
  `sent_at` datetime(6) NOT NULL,
  `attempts` int NOT NULL,
  PRIMARY KEY (`user_id`),
  CONSTRAINT `fk_password_resets_user_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `personal_profiles`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `personal_profiles` (
  `user_id` bigint NOT NULL,
  `headline` varchar(120) NOT NULL,
  `bio` text NOT NULL,
  `skills` json NOT NULL,
  `certifications` json NOT NULL,
  `photo_file_id` bigint DEFAULT NULL,
  `cv_file_id` bigint DEFAULT NULL,
  `phone_public` tinyint(1) NOT NULL DEFAULT '0',
  `email_public` tinyint(1) NOT NULL DEFAULT '0',
  `profile_searchable` tinyint(1) NOT NULL DEFAULT '1',
  `verified_badge` tinyint(1) NOT NULL DEFAULT '0',
  `updated_at` datetime(6) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `gender` enum('male','female') DEFAULT NULL,
  PRIMARY KEY (`user_id`),
  KEY `fk_personal_profiles_cv_file_id` (`cv_file_id`),
  KEY `fk_personal_profiles_photo_file_id` (`photo_file_id`),
  CONSTRAINT `fk_personal_profiles_cv_file_id` FOREIGN KEY (`cv_file_id`) REFERENCES `files` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_personal_profiles_photo_file_id` FOREIGN KEY (`photo_file_id`) REFERENCES `files` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_personal_profiles_user_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `post_likes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `post_likes` (
  `user_id` bigint NOT NULL,
  `post_id` bigint NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`user_id`,`post_id`),
  KEY `ix_post_likes_post_id` (`post_id`),
  CONSTRAINT `fk_post_likes_post_id` FOREIGN KEY (`post_id`) REFERENCES `posts` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_post_likes_user_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `post_skills`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `post_skills` (
  `post_id` bigint NOT NULL,
  `position` int NOT NULL,
  `name` varchar(80) NOT NULL,
  PRIMARY KEY (`post_id`,`position`),
  CONSTRAINT `fk_post_skills_post_id` FOREIGN KEY (`post_id`) REFERENCES `posts` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `posts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `posts` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `type` enum('offer','request') NOT NULL,
  `author_id` bigint NOT NULL,
  `company_id` bigint DEFAULT NULL,
  `title` varchar(150) NOT NULL,
  `description` text NOT NULL,
  `sector` varchar(80) NOT NULL,
  `city` varchar(80) NOT NULL,
  `location` varchar(150) NOT NULL,
  `contract` varchar(60) NOT NULL,
  `experience` varchar(60) NOT NULL,
  `salary_min` int DEFAULT NULL,
  `salary_max` int DEFAULT NULL,
  `views` int NOT NULL,
  `status` enum('draft','active','closed') NOT NULL,
  `moderation_status` enum('visible','hidden') NOT NULL,
  `moderation_reason` varchar(500) NOT NULL,
  `moderated_at` datetime(6) DEFAULT NULL,
  `moderated_by_id` bigint DEFAULT NULL,
  `qualifications` text NOT NULL,
  `responsibilities` text NOT NULL,
  `benefits` text NOT NULL,
  `contact` text NOT NULL,
  `deadline` date DEFAULT NULL,
  `positions` int NOT NULL,
  `study_level` varchar(60) NOT NULL,
  `background` text NOT NULL,
  `education` varchar(200) NOT NULL,
  `mobility` varchar(150) NOT NULL,
  `availability` varchar(60) NOT NULL,
  `cv_file_id` bigint DEFAULT NULL,
  `published_at` datetime(6) DEFAULT NULL,
  `updated_at` datetime(6) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `fk_posts_cv_file_id` (`cv_file_id`),
  KEY `fk_posts_moderated_by_id` (`moderated_by_id`),
  KEY `ix_posts_author_id_created_at` (`author_id`,`created_at`),
  KEY `ix_posts_city_status` (`city`,`status`),
  KEY `ix_posts_company_id` (`company_id`),
  KEY `ix_posts_sector_status` (`sector`,`status`),
  KEY `ix_posts_status_moderation_status_created_at` (`status`,`moderation_status`,`created_at`),
  KEY `ix_posts_type_status_created_at` (`type`,`status`,`created_at`),
  CONSTRAINT `fk_posts_author_id` FOREIGN KEY (`author_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_posts_company_id` FOREIGN KEY (`company_id`) REFERENCES `companies` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_posts_cv_file_id` FOREIGN KEY (`cv_file_id`) REFERENCES `files` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_posts_moderated_by_id` FOREIGN KEY (`moderated_by_id`) REFERENCES `users` (`id`) ON DELETE SET NULL,
  CONSTRAINT `ck_posts_positions` CHECK ((`positions` >= 1)),
  CONSTRAINT `ck_posts_salary` CHECK (((`salary_min` is null) or (`salary_max` is null) or (`salary_min` <= `salary_max`)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `profile_entries`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `profile_entries` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` bigint NOT NULL,
  `kind` varchar(12) NOT NULL,
  `title` varchar(150) NOT NULL,
  `place` varchar(150) NOT NULL,
  `period` varchar(60) NOT NULL,
  `details` text NOT NULL,
  `position` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_profile_entries_user_id_kind` (`user_id`,`kind`),
  CONSTRAINT `fk_profile_entries_user_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `push_subscriptions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `push_subscriptions` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` bigint NOT NULL,
  `endpoint` varchar(700) NOT NULL,
  `p256dh` varchar(120) NOT NULL,
  `auth` varchar(50) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_push_subscriptions_endpoint` (`endpoint`),
  KEY `ix_push_subscriptions_user_id` (`user_id`),
  CONSTRAINT `fk_push_subscriptions_user_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `reference_values`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `reference_values` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `kind` enum('sector','city','contract') NOT NULL,
  `label` varchar(80) NOT NULL,
  `position` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_reference_values_kind_label` (`kind`,`label`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `refresh_tokens`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `refresh_tokens` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` bigint NOT NULL,
  `token_hash` varchar(64) NOT NULL,
  `expires_at` datetime(6) NOT NULL,
  `revoked_at` datetime(6) DEFAULT NULL,
  `rotated` tinyint(1) NOT NULL DEFAULT '0',
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_refresh_tokens_token_hash` (`token_hash`),
  KEY `ix_refresh_tokens_user_id` (`user_id`),
  CONSTRAINT `fk_refresh_tokens_user_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `reports`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `reports` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `post_id` bigint NOT NULL,
  `reporter_id` bigint NOT NULL,
  `reason` varchar(80) NOT NULL,
  `details` varchar(800) NOT NULL,
  `status` enum('open','dismissed') NOT NULL,
  `handled_by_id` bigint DEFAULT NULL,
  `handled_at` datetime(6) DEFAULT NULL,
  `updated_at` datetime(6) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_reports_post_id_reporter_id` (`post_id`,`reporter_id`),
  KEY `fk_reports_handled_by_id` (`handled_by_id`),
  KEY `ix_reports_reporter_id` (`reporter_id`),
  KEY `ix_reports_status_created_at` (`status`,`created_at`),
  CONSTRAINT `fk_reports_handled_by_id` FOREIGN KEY (`handled_by_id`) REFERENCES `users` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_reports_post_id` FOREIGN KEY (`post_id`) REFERENCES `posts` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_reports_reporter_id` FOREIGN KEY (`reporter_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `users` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `role` enum('personal','company','admin') NOT NULL,
  `email` varchar(190) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `first_name` varchar(80) NOT NULL,
  `last_name` varchar(80) NOT NULL,
  `phone` varchar(25) NOT NULL,
  `city` varchar(80) NOT NULL,
  `status` enum('active','suspended') NOT NULL,
  `suspension_reason` varchar(500) NOT NULL,
  `suspended_at` datetime(6) DEFAULT NULL,
  `suspended_by_id` bigint DEFAULT NULL,
  `token_version` int NOT NULL,
  `last_login_at` datetime(6) DEFAULT NULL,
  `updated_at` datetime(6) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_users_email` (`email`),
  KEY `fk_users_suspended_by_id` (`suspended_by_id`),
  KEY `ix_users_city` (`city`),
  KEY `ix_users_created_at` (`created_at`),
  KEY `ix_users_role_status` (`role`,`status`),
  CONSTRAINT `fk_users_suspended_by_id` FOREIGN KEY (`suspended_by_id`) REFERENCES `users` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

LOCK TABLES `alembic_version` WRITE;
/*!40000 ALTER TABLE `alembic_version` DISABLE KEYS */;
INSERT INTO `alembic_version` VALUES ('0003');
/*!40000 ALTER TABLE `alembic_version` ENABLE KEYS */;
UNLOCK TABLES;

LOCK TABLES `reference_values` WRITE;
/*!40000 ALTER TABLE `reference_values` DISABLE KEYS */;
INSERT INTO `reference_values` VALUES (1,'sector','Informatique et technologie',0),(2,'sector','Administration',1),(3,'sector','Commerce et vente',2),(4,'sector','Transport et logistique',3),(5,'sector','Bâtiment et travaux publics',4),(6,'sector','Industrie',5),(7,'sector','Santé',6),(8,'sector','Éducation',7),(9,'sector','Hôtellerie et restauration',8),(10,'sector','Énergie et Oil & Gas',9),(11,'sector','Maintenance',10),(12,'sector','Services à la personne',11),(13,'sector','Autres secteurs',12),(14,'city','Pointe-Noire',0),(15,'city','Brazzaville',1),(16,'city','Dolisie',2),(17,'city','Nkayi',3),(18,'city','Ouesso',4),(19,'city','Oyo',5),(20,'city','Autre localité',6),(21,'contract','CDI',0),(22,'contract','CDD',1),(23,'contract','Stage',2),(24,'contract','Freelance',3),(25,'contract','Temps partiel',4),(26,'contract','Journalier',5);
/*!40000 ALTER TABLE `reference_values` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

