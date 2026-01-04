from sqlalchemy import *
from migrate import *
from sqlalchemy import (
    MetaData, Table, Column, Integer, String, Date,
    Text, ARRAY, Boolean, DateTime
)

def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)
    candidate_application_custom = Table('candidate_application_custom', metadata, autoload=True)
    rejected = Column('rejected', String(128))
    application_status = Column('application_status', String(128))
    iwo_status = Column('iwo_status', String(128))
    rejected.create(candidate_application_custom)
    application_status.create(candidate_application_custom)
    iwo_status.create(candidate_application_custom)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    candidate_application_custom = Table('candidate_application_custom', metadata, autoload=True)
    candidate_application_custom.c.rejected.drop()
    candidate_application_custom.c.application_status.drop()
    candidate_application_custom.c.iwo_status.drop()

