from sqlalchemy import *
from migrate import *

from sqlalchemy import MetaData, Table

def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)

    candidate = Table('candidate', metadata, autoload=True)
    candidate.c.applying_jobs.alter(default=True)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)

    candidate = Table('candidate', metadata, autoload=True)
    candidate.c.applying_jobs.alter(default=False)
