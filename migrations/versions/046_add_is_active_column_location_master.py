from sqlalchemy import *


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)
    location = Table('location', metadata, autoload=True)
    is_active = Column('is_active', Boolean, nullable=True)
    is_active.create(location)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    location = Table('location', metadata, autoload=True)
    location.c.is_active.drop()
