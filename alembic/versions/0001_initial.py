"""initial

Revision ID: 0001
Revises: 
Create Date: 2026-12-29 10:21:36.820818
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('reference_values',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('kind', sa.Enum('sector', 'city', 'contract', name='referencekind'), nullable=False),
    sa.Column('label', sa.String(length=80), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reference_values')),
    sa.UniqueConstraint('kind', 'label', name=op.f('uq_reference_values_kind_label'))
    )
    op.create_table('users',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('role', sa.Enum('personal', 'company', 'admin', name='role'), nullable=False),
    sa.Column('email', sa.String(length=190), nullable=False),
    sa.Column('password_hash', sa.String(length=255), nullable=False),
    sa.Column('first_name', sa.String(length=80), nullable=False),
    sa.Column('last_name', sa.String(length=80), nullable=False),
    sa.Column('phone', sa.String(length=25), nullable=False),
    sa.Column('city', sa.String(length=80), nullable=False),
    sa.Column('status', sa.Enum('active', 'suspended', name='accountstatus'), nullable=False),
    sa.Column('suspension_reason', sa.String(length=500), nullable=False),
    sa.Column('suspended_at', mysql.DATETIME(fsp=6), nullable=True),
    sa.Column('suspended_by_id', sa.BigInteger(), nullable=True),
    sa.Column('token_version', sa.Integer(), nullable=False),
    sa.Column('last_login_at', mysql.DATETIME(fsp=6), nullable=True),
    sa.Column('updated_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.Column('created_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.ForeignKeyConstraint(['suspended_by_id'], ['users.id'], name=op.f('fk_users_suspended_by_id'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
    sa.UniqueConstraint('email', name=op.f('uq_users_email'))
    )
    op.create_index(op.f('ix_users_city'), 'users', ['city'], unique=False)
    op.create_index(op.f('ix_users_created_at'), 'users', ['created_at'], unique=False)
    op.create_index(op.f('ix_users_role_status'), 'users', ['role', 'status'], unique=False)
    op.create_table('activity_events',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('category', sa.String(length=30), nullable=False),
    sa.Column('type', sa.String(length=40), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=True),
    sa.Column('actor_id', sa.BigInteger(), nullable=True),
    sa.Column('description', sa.String(length=800), nullable=False),
    sa.Column('created_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.ForeignKeyConstraint(['actor_id'], ['users.id'], name=op.f('fk_activity_events_actor_id'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_activity_events_user_id'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_activity_events'))
    )
    op.create_index(op.f('ix_activity_events_actor_id'), 'activity_events', ['actor_id'], unique=False)
    op.create_index(op.f('ix_activity_events_category_created_at'), 'activity_events', ['category', 'created_at'], unique=False)
    op.create_index(op.f('ix_activity_events_created_at'), 'activity_events', ['created_at'], unique=False)
    op.create_index(op.f('ix_activity_events_user_id'), 'activity_events', ['user_id'], unique=False)
    op.create_table('companies',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('name', sa.String(length=150), nullable=False),
    sa.Column('legal_name', sa.String(length=180), nullable=False),
    sa.Column('email', sa.String(length=190), nullable=False),
    sa.Column('phone', sa.String(length=25), nullable=False),
    sa.Column('sector', sa.String(length=80), nullable=False),
    sa.Column('city', sa.String(length=80), nullable=False),
    sa.Column('address', sa.String(length=255), nullable=False),
    sa.Column('legal_form', sa.String(length=60), nullable=False),
    sa.Column('rccm', sa.String(length=80), nullable=False),
    sa.Column('niu', sa.String(length=80), nullable=False),
    sa.Column('representative', sa.String(length=150), nullable=False),
    sa.Column('representative_role', sa.String(length=100), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('presentation', sa.Text(), nullable=False),
    sa.Column('missions', sa.Text(), nullable=False),
    sa.Column('size', sa.String(length=60), nullable=False),
    sa.Column('website', sa.String(length=200), nullable=False),
    sa.Column('socials', sa.String(length=200), nullable=False),
    sa.Column('logo_file_id', sa.BigInteger(), nullable=True),
    sa.Column('cover_file_id', sa.BigInteger(), nullable=True),
    sa.Column('verification_status', sa.Enum('unverified', 'verified', 'rejected', name='verificationstatus'), nullable=False),
    sa.Column('rejection_reason', sa.String(length=500), nullable=False),
    sa.Column('verification_decided_at', mysql.DATETIME(fsp=6), nullable=True),
    sa.Column('verification_decided_by_id', sa.BigInteger(), nullable=True),
    sa.Column('updated_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.Column('created_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_companies_user_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['verification_decided_by_id'], ['users.id'], name=op.f('fk_companies_verification_decided_by_id'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_companies')),
    sa.UniqueConstraint('user_id', name=op.f('uq_companies_user_id'))
    )
    op.create_index(op.f('ix_companies_city'), 'companies', ['city'], unique=False)
    op.create_index(op.f('ix_companies_sector'), 'companies', ['sector'], unique=False)
    op.create_index(op.f('ix_companies_verification_status'), 'companies', ['verification_status'], unique=False)
    op.create_table('files',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('owner_id', sa.BigInteger(), nullable=False),
    sa.Column('kind', sa.Enum('photo', 'logo', 'cover', 'cv', 'attachment', 'document', 'verification', name='filekind'), nullable=False),
    sa.Column('original_name', sa.String(length=200), nullable=False),
    sa.Column('storage_path', sa.String(length=255), nullable=False),
    sa.Column('content_type', sa.String(length=100), nullable=False),
    sa.Column('size_bytes', sa.BigInteger(), nullable=False),
    sa.Column('deleted_at', mysql.DATETIME(fsp=6), nullable=True),
    sa.Column('created_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.ForeignKeyConstraint(['owner_id'], ['users.id'], name=op.f('fk_files_owner_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_files')),
    sa.UniqueConstraint('storage_path', name=op.f('uq_files_storage_path'))
    )
    op.create_index(op.f('ix_files_owner_id_kind'), 'files', ['owner_id', 'kind'], unique=False)
    op.create_table('notification_preferences',
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('type', sa.Enum('application', 'status', 'interaction', 'comment', 'info', 'offer', 'verification', 'moderation', 'admin', name='notificationtype'), nullable=False),
    sa.Column('enabled', sa.Boolean(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_notification_preferences_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', 'type', name=op.f('pk_notification_preferences'))
    )
    op.create_table('personal_profiles',
    sa.Column('user_id', sa.BigInteger(), autoincrement=False, nullable=False),
    sa.Column('headline', sa.String(length=120), nullable=False),
    sa.Column('bio', sa.Text(), nullable=False),
    sa.Column('skills', sa.JSON(), nullable=False),
    sa.Column('certifications', sa.JSON(), nullable=False),
    sa.Column('photo_file_id', sa.BigInteger(), nullable=True),
    sa.Column('cv_file_id', sa.BigInteger(), nullable=True),
    sa.Column('phone_public', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('email_public', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('profile_searchable', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('verified_badge', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('updated_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.Column('created_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_personal_profiles_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', name=op.f('pk_personal_profiles'))
    )
    op.create_table('profile_entries',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('kind', sa.String(length=12), nullable=False),
    sa.Column('title', sa.String(length=150), nullable=False),
    sa.Column('place', sa.String(length=150), nullable=False),
    sa.Column('period', sa.String(length=60), nullable=False),
    sa.Column('details', sa.Text(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_profile_entries_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_profile_entries'))
    )
    op.create_index(op.f('ix_profile_entries_user_id_kind'), 'profile_entries', ['user_id', 'kind'], unique=False)
    op.create_table('refresh_tokens',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('token_hash', sa.String(length=64), nullable=False),
    sa.Column('expires_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.Column('revoked_at', mysql.DATETIME(fsp=6), nullable=True),
    sa.Column('rotated', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('created_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_refresh_tokens_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_refresh_tokens')),
    sa.UniqueConstraint('token_hash', name=op.f('uq_refresh_tokens_token_hash'))
    )
    op.create_index(op.f('ix_refresh_tokens_user_id'), 'refresh_tokens', ['user_id'], unique=False)
    op.create_table('posts',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('type', sa.Enum('offer', 'request', name='posttype'), nullable=False),
    sa.Column('author_id', sa.BigInteger(), nullable=False),
    sa.Column('company_id', sa.BigInteger(), nullable=True),
    sa.Column('title', sa.String(length=150), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('sector', sa.String(length=80), nullable=False),
    sa.Column('city', sa.String(length=80), nullable=False),
    sa.Column('location', sa.String(length=150), nullable=False),
    sa.Column('contract', sa.String(length=60), nullable=False),
    sa.Column('experience', sa.String(length=60), nullable=False),
    sa.Column('salary_min', sa.Integer(), nullable=True),
    sa.Column('salary_max', sa.Integer(), nullable=True),
    sa.Column('views', sa.Integer(), nullable=False),
    sa.Column('status', sa.Enum('draft', 'active', 'closed', name='poststatus'), nullable=False),
    sa.Column('moderation_status', sa.Enum('visible', 'hidden', name='moderationstatus'), nullable=False),
    sa.Column('moderation_reason', sa.String(length=500), nullable=False),
    sa.Column('moderated_at', mysql.DATETIME(fsp=6), nullable=True),
    sa.Column('moderated_by_id', sa.BigInteger(), nullable=True),
    sa.Column('qualifications', sa.Text(), nullable=False),
    sa.Column('responsibilities', sa.Text(), nullable=False),
    sa.Column('benefits', sa.Text(), nullable=False),
    sa.Column('contact', sa.Text(), nullable=False),
    sa.Column('deadline', sa.Date(), nullable=True),
    sa.Column('positions', sa.Integer(), nullable=False),
    sa.Column('study_level', sa.String(length=60), nullable=False),
    sa.Column('background', sa.Text(), nullable=False),
    sa.Column('education', sa.String(length=200), nullable=False),
    sa.Column('mobility', sa.String(length=150), nullable=False),
    sa.Column('availability', sa.String(length=60), nullable=False),
    sa.Column('cv_file_id', sa.BigInteger(), nullable=True),
    sa.Column('published_at', mysql.DATETIME(fsp=6), nullable=True),
    sa.Column('updated_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.Column('created_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.CheckConstraint('positions >= 1', name=op.f('ck_posts_positions')),
    sa.CheckConstraint('salary_min IS NULL OR salary_max IS NULL OR salary_min <= salary_max', name=op.f('ck_posts_salary')),
    sa.ForeignKeyConstraint(['author_id'], ['users.id'], name=op.f('fk_posts_author_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_posts_company_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['cv_file_id'], ['files.id'], name=op.f('fk_posts_cv_file_id'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['moderated_by_id'], ['users.id'], name=op.f('fk_posts_moderated_by_id'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_posts'))
    )
    op.create_index(op.f('ix_posts_author_id_created_at'), 'posts', ['author_id', 'created_at'], unique=False)
    op.create_index(op.f('ix_posts_city_status'), 'posts', ['city', 'status'], unique=False)
    op.create_index(op.f('ix_posts_company_id'), 'posts', ['company_id'], unique=False)
    op.create_index(op.f('ix_posts_sector_status'), 'posts', ['sector', 'status'], unique=False)
    op.create_index(op.f('ix_posts_status_moderation_status_created_at'), 'posts', ['status', 'moderation_status', 'created_at'], unique=False)
    op.create_index(op.f('ix_posts_type_status_created_at'), 'posts', ['type', 'status', 'created_at'], unique=False)
    op.create_table('applications',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('post_id', sa.BigInteger(), nullable=False),
    sa.Column('applicant_id', sa.BigInteger(), nullable=False),
    sa.Column('message', sa.String(length=800), nullable=False),
    sa.Column('cv_file_id', sa.BigInteger(), nullable=True),
    sa.Column('status', sa.Enum('pending', 'review', 'interview', 'rejected', 'accepted', name='applicationstatus'), nullable=False),
    sa.Column('updated_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.Column('created_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.ForeignKeyConstraint(['applicant_id'], ['users.id'], name=op.f('fk_applications_applicant_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['cv_file_id'], ['files.id'], name=op.f('fk_applications_cv_file_id'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['post_id'], ['posts.id'], name=op.f('fk_applications_post_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_applications')),
    sa.UniqueConstraint('post_id', 'applicant_id', name=op.f('uq_applications_post_id_applicant_id'))
    )
    op.create_index(op.f('ix_applications_applicant_id_created_at'), 'applications', ['applicant_id', 'created_at'], unique=False)
    op.create_index(op.f('ix_applications_cv_file_id'), 'applications', ['cv_file_id'], unique=False)
    op.create_index(op.f('ix_applications_status'), 'applications', ['status'], unique=False)
    op.create_table('comments',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('post_id', sa.BigInteger(), nullable=False),
    sa.Column('author_id', sa.BigInteger(), nullable=False),
    sa.Column('body', sa.String(length=500), nullable=False),
    sa.Column('created_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.ForeignKeyConstraint(['author_id'], ['users.id'], name=op.f('fk_comments_author_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['post_id'], ['posts.id'], name=op.f('fk_comments_post_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_comments'))
    )
    op.create_index(op.f('ix_comments_author_id'), 'comments', ['author_id'], unique=False)
    op.create_index(op.f('ix_comments_post_id_created_at'), 'comments', ['post_id', 'created_at'], unique=False)
    op.create_table('favorites',
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('post_id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.ForeignKeyConstraint(['post_id'], ['posts.id'], name=op.f('fk_favorites_post_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_favorites_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', 'post_id', name=op.f('pk_favorites'))
    )
    op.create_index(op.f('ix_favorites_post_id'), 'favorites', ['post_id'], unique=False)
    op.create_table('notifications',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('type', sa.Enum('application', 'status', 'interaction', 'comment', 'info', 'offer', 'verification', 'moderation', 'admin', name='notificationtype'), nullable=False),
    sa.Column('title', sa.String(length=150), nullable=False),
    sa.Column('body', sa.String(length=800), nullable=False),
    sa.Column('route', sa.String(length=150), nullable=True),
    sa.Column('actor_id', sa.BigInteger(), nullable=True),
    sa.Column('post_id', sa.BigInteger(), nullable=True),
    sa.Column('application_status', sa.Enum('pending', 'review', 'interview', 'rejected', 'accepted', name='applicationstatus'), nullable=True),
    sa.Column('read_at', mysql.DATETIME(fsp=6), nullable=True),
    sa.Column('created_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.ForeignKeyConstraint(['actor_id'], ['users.id'], name=op.f('fk_notifications_actor_id'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['post_id'], ['posts.id'], name=op.f('fk_notifications_post_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_notifications_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_notifications'))
    )
    op.create_index(op.f('ix_notifications_actor_id'), 'notifications', ['actor_id'], unique=False)
    op.create_index(op.f('ix_notifications_post_id'), 'notifications', ['post_id'], unique=False)
    op.create_index(op.f('ix_notifications_user_id_created_at'), 'notifications', ['user_id', 'created_at'], unique=False)
    op.create_index(op.f('ix_notifications_user_id_read_at'), 'notifications', ['user_id', 'read_at'], unique=False)
    op.create_table('post_likes',
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('post_id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.ForeignKeyConstraint(['post_id'], ['posts.id'], name=op.f('fk_post_likes_post_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_post_likes_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', 'post_id', name=op.f('pk_post_likes'))
    )
    op.create_index(op.f('ix_post_likes_post_id'), 'post_likes', ['post_id'], unique=False)
    op.create_table('post_skills',
    sa.Column('post_id', sa.BigInteger(), nullable=False),
    sa.Column('position', sa.Integer(), autoincrement=False, nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.ForeignKeyConstraint(['post_id'], ['posts.id'], name=op.f('fk_post_skills_post_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('post_id', 'position', name=op.f('pk_post_skills'))
    )
    op.create_table('reports',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('post_id', sa.BigInteger(), nullable=False),
    sa.Column('reporter_id', sa.BigInteger(), nullable=False),
    sa.Column('reason', sa.String(length=80), nullable=False),
    sa.Column('details', sa.String(length=800), nullable=False),
    sa.Column('status', sa.Enum('open', 'dismissed', name='reportstatus'), nullable=False),
    sa.Column('handled_by_id', sa.BigInteger(), nullable=True),
    sa.Column('handled_at', mysql.DATETIME(fsp=6), nullable=True),
    sa.Column('updated_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.Column('created_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.ForeignKeyConstraint(['handled_by_id'], ['users.id'], name=op.f('fk_reports_handled_by_id'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['post_id'], ['posts.id'], name=op.f('fk_reports_post_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['reporter_id'], ['users.id'], name=op.f('fk_reports_reporter_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reports')),
    sa.UniqueConstraint('post_id', 'reporter_id', name=op.f('uq_reports_post_id_reporter_id'))
    )
    op.create_index(op.f('ix_reports_reporter_id'), 'reports', ['reporter_id'], unique=False)
    op.create_index(op.f('ix_reports_status_created_at'), 'reports', ['status', 'created_at'], unique=False)
    op.create_table('application_events',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('application_id', sa.BigInteger(), nullable=False),
    sa.Column('status', sa.Enum('pending', 'review', 'interview', 'rejected', 'accepted', name='applicationstatus'), nullable=False),
    sa.Column('note', sa.String(length=500), nullable=False),
    sa.Column('changed_by_id', sa.BigInteger(), nullable=True),
    sa.Column('created_at', mysql.DATETIME(fsp=6), nullable=False),
    sa.ForeignKeyConstraint(['application_id'], ['applications.id'], name=op.f('fk_application_events_application_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['changed_by_id'], ['users.id'], name=op.f('fk_application_events_changed_by_id'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_application_events'))
    )
    op.create_index(op.f('ix_application_events_application_id'), 'application_events', ['application_id'], unique=False)
    # Ajoutées après coup : la table files référence users, et les profils référencent files.
    op.create_foreign_key('fk_companies_cover_file_id', 'companies', 'files', ['cover_file_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_companies_logo_file_id', 'companies', 'files', ['logo_file_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_personal_profiles_cv_file_id', 'personal_profiles', 'files', ['cv_file_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_personal_profiles_photo_file_id', 'personal_profiles', 'files', ['photo_file_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    op.drop_constraint('fk_companies_cover_file_id', 'companies', type_='foreignkey')
    op.drop_constraint('fk_companies_logo_file_id', 'companies', type_='foreignkey')
    op.drop_constraint('fk_personal_profiles_cv_file_id', 'personal_profiles', type_='foreignkey')
    op.drop_constraint('fk_personal_profiles_photo_file_id', 'personal_profiles', type_='foreignkey')
    op.drop_table('application_events')
    op.drop_table('reports')
    op.drop_table('post_skills')
    op.drop_table('post_likes')
    op.drop_table('notifications')
    op.drop_table('favorites')
    op.drop_table('comments')
    op.drop_table('applications')
    op.drop_table('posts')
    op.drop_table('refresh_tokens')
    op.drop_table('profile_entries')
    op.drop_table('personal_profiles')
    op.drop_table('notification_preferences')
    op.drop_table('files')
    op.drop_table('companies')
    op.drop_table('activity_events')
    op.drop_table('users')
    op.drop_table('reference_values')
