from sqlalchemy import *
from migrate import *

from sqlalchemy import MetaData, Table

def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)

    candidate = Table('candidate', metadata, autoload=True)
    candidate.c.email.alter(nullable=False)
    candidate.c.location_id.alter(nullable=False)
    candidate.c.title.alter(nullable=False)
    candidate.c.date_of_joining.alter(nullable=False)
    candidate.c.role_id.alter(nullable=False)
    candidate.c.grade_id.alter(nullable=False)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)

    candidate = Table('candidate', metadata, autoload=True)
    candidate.c.email.alter(nullable=True)
    candidate.c.location_id.alter(nullable=True)
    candidate.c.title.alter(nullable=True)
    candidate.c.date_of_joining.alter(nullable=True)
    candidate.c.role_id.alter(nullable=True)
    candidate.c.grade_id.alter(nullable=True)
