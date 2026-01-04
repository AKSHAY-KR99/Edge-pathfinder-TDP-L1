from sqlalchemy import *
from migrate import *


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)

    project_candidate = Table('project_candidate', metadata, autoload=True)
    project_candidate.c.project_id.alter(type=String(100))

    courses = Table('courses', metadata, autoload=True)
    courses.c.image_url.alter(type=Text)

    certificate_master = Table('certificate_master', metadata, autoload=True)
    certificate_master.c.certification_url.alter(type=Text)

    role = Table('role', metadata, autoload=True)
    role.c.role_description.alter(type=String(7000))

    skill_feedback = Table('skill_feedback', metadata, autoload=True)
    skill_feedback.c.feedback.alter(nullable=True)

    specialization_feedback = Table('specialization_feedback', metadata, autoload=True)
    specialization_feedback.c.feedback.alter(nullable=True)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)

    project_candidate = Table('project_candidate', metadata, autoload=True)
    project_candidate.c.project_id.alter(type=String(50))

    courses = Table('courses', metadata, autoload=True)
    courses.c.image_url.alter(type=String(200))

    certificate_master = Table('certificate_master', metadata, autoload=True)
    certificate_master.c.certification_url.alter(type=String(200))

    role = Table('role', metadata, autoload=True)
    role.c.role_description.alter(type=String(5000))

    skill_feedback = Table('skill_feedback', metadata, autoload=True)
    skill_feedback.c.feedback.alter(nullable=False)

    specialization_feedback = Table('specialization_feedback', metadata, autoload=True)
    specialization_feedback.c.feedback.alter(nullable=False)
