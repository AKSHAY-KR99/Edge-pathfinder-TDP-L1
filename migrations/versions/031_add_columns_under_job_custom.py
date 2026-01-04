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
    job_custom = Table('job_custom', metadata, autoload=True)
    job_flag = Column('job_flag', String, nullable=False, default="Y")
    job_flag.create(job_custom)
    job_allocation_percent = Column('job_allocation_percent', Integer, nullable=False, default=100)
    job_allocation_percent.create(job_custom)
    group_working_atc = Column('group_working_atc', String(100), nullable=True)
    group_working_atc.create(job_custom)
    designation = Column('designation', String(100), nullable=True)
    designation.create(job_custom)
    constructs = Column('constructs', JSONB(), nullable=False, default=[{}])
    constructs.create(job_custom)

def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    job = Table('job_custom', metadata, autoload=True)
    job.c.job_flag.drop()
    job.c.job_allocation_percent.drop()
    job.c.group_working_atc.drop()
    job.c.designation.drop()
    job.c.constructs.drop()

