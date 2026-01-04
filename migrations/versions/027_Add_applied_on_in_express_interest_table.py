from sqlalchemy import *
from migrate import *
from sqlalchemy import (
    MetaData, Table, Column, Integer, String, Date,
    Text, ARRAY, Boolean, DateTime
)
from uuid import uuid4
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import pytz


tz = pytz.timezone('Asia/Kolkata')

def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)
    express_interest = Table('express_interest', metadata, autoload=True)
    applied_on = Column('applied_on', DateTime(timezone=True), nullable=true, default=datetime.now(tz))
    applied_on.create(express_interest)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    express_interest = Table('express_interest', metadata, autoload=True)
    express_interest.c.applied_on.drop()

