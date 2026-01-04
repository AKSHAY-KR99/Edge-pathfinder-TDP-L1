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
    project_candidate = Table('project_candidate', metadata, autoload=True)
    is_company_project = Column('is_company_project', Boolean, nullable=True)
    is_company_project.create(project_candidate)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    project_candidate = Table('project_candidate', metadata, autoload=True)
    project_candidate.c.is_company_project.drop()
