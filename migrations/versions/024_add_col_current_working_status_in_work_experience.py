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
    work_experience = Table('work_experience', metadata, autoload=True)
    current_working_status = Column('current_working_status', Boolean, nullable=True)
    current_working_status.create(work_experience)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    work_experience = Table('work_experience', metadata, autoload=True)
    work_experience.c.current_working_status.drop()

