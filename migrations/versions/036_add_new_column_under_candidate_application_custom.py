from sqlalchemy import *
from migrate import *
from sqlalchemy import (
    MetaData, Table, Column, Integer, String, Date,
    Text, ARRAY, Boolean, DateTime, JSON
)
from uuid import uuid4
from sqlalchemy.dialects.postgresql import UUID, JSONB


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)
    candidate_application_custom = Table('candidate_application_custom', metadata, autoload=True)
    change_in_iwo = Column('change_in_iwo', Boolean, default=None, nullable=True)
    change_in_iwo.create(candidate_application_custom)

def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    candidate_application_custom = Table('candidate_application_custom', metadata, autoload=True)
    candidate_application_custom.c.change_in_iwo.drop()