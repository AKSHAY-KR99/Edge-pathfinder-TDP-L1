from sqlalchemy import *
from migrate import *
from sqlalchemy import (
    MetaData, Table, Column, Integer, String, Date,
    Text, ARRAY, Boolean, DateTime
)
from uuid import uuid4
from sqlalchemy.dialects.postgresql import UUID


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    meta = MetaData(bind=migrate_engine)
    candidate_application_custom = Table(
        'candidate_application_custom', meta,
        Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
        Column('candidate_id', String(128), nullable=False),
        Column('job_id',String(50), nullable=False),
        Column('release_date', Date, nullable=True),
        Column('rejected_date', Date, nullable=True)
    )
    candidate_application_custom.create()


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    meta = MetaData(bind=migrate_engine)
    candidate_application_custom = Table('candidate_application_custom', meta, autoload=True)
    candidate_application_custom.drop()