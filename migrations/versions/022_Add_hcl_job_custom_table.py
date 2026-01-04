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
    metadata = MetaData(bind=migrate_engine)
    job_custom = Table(
        'job_custom', metadata,
        Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
        Column('job_id', String(50), nullable=False),
        Column('low_grade', String(10), nullable=True),
        Column('high_grade', String(10), nullable=True),
        Column('low_subgrade', String(10), nullable=True),
        Column('high_subgrade', String(10), nullable=True)
    )
    candidate_custom = Table('candidate_custom', metadata, autoload=True)
    cwl = Column('cwl', String(128))
    cwl.create(candidate_custom)
    job_custom.create()


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    job_custom = Table('job_custom', metadata, autoload=True)
    candidate_custom = Table('candidate_custom', metadata, autoload=True)
    job_custom.drop()
    candidate_custom.c.cwl.drop()

