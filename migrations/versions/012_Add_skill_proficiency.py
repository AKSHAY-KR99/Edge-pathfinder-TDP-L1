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
    skill_proficiency = Table(
        'skill_proficiency', meta,
        Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
        Column('proficiency', String(128), nullable=False),
        Column('skill_experience_min', Integer, nullable=True),
        Column('skill_experience_max', Integer, nullable=True),
        Column('customer_label',String(128),nullable=False)
    )
    skill_proficiency.create()



def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    meta = MetaData(bind=migrate_engine)
    skill_proficiency = Table('skill_proficiency', meta, autoload=True)
    skill_proficiency.drop()
