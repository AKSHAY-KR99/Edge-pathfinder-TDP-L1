from sqlalchemy import *
from migrate import *
from sqlalchemy import (
    MetaData, Table, Column, Integer, String, Date,
    Text, ARRAY, Boolean, DateTime
)
from datetime import datetime
import pytz

tz = pytz.timezone('Asia/Kolkata')


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    meta = MetaData(bind=migrate_engine)
    skill = Table('skill', meta, autoload=True)
    update_time = Column('update_time', DateTime(timezone=True), nullable=True, default=datetime.now(tz))
    update_time.create(skill)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    meta = MetaData(bind=migrate_engine)
    skill = Table('skill', meta, autoload=True)
    skill.c.update_time.drop()
