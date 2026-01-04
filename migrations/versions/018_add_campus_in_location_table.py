from sqlalchemy import *
from migrate import *


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    meta = MetaData(bind=migrate_engine)
    location = Table('location', meta, autoload=True)
    campus_column = Column('campus', String(50), nullable=True)
    campus_column.create(location)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    meta = MetaData(bind=migrate_engine)
    location = Table('location', meta, autoload=True)
    location.c.campus.drop()

