from sqlalchemy import *
from migrate import *

from sqlalchemy import MetaData, Table

def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)

    job = Table('job', metadata, autoload=True)
    job.c.primary_skills.alter(nullable=False)
    job.c.secondary_skills.alter(nullable=False)
    job.c.location_id.alter(nullable=False)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)

    job = Table('job', metadata, autoload=True)
    job.c.primary_skills.alter(nullable=True)
    job.c.secondary_skills.alter(nullable=True)
    job.c.location_id.alter(nullable=True)
