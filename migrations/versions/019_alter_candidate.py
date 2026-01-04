from sqlalchemy import *
from migrate import *
from sqlalchemy import MetaData, Table


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    meta = MetaData(bind=migrate_engine)
    candidate = Table('candidate', meta, autoload=True)
    candidate.c.email.alter(nullable=True)
    candidate.c.grade_id.alter(nullable=True)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    meta = MetaData(bind=migrate_engine)
    candidate = Table('candidate', meta, autoload=True)
    candidate.c.email.alter(nullable=False)
    candidate.c.grade_id.alter(nullable=False)
