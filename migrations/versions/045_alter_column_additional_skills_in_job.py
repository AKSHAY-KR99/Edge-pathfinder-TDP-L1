from sqlalchemy import *


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)
    job = Table('job', metadata, autoload=True)
    job.c.additional_skills.alter(type=String(3000))


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    job = Table('job', metadata, autoload=True)
    job.c.additional_skills.alter(type=String(300))
