from sqlalchemy import *


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)
    role_master_details = Table('role', metadata, autoload=True)
    role_type = Column('role_type', String(100), nullable=True)
    role_type.create(role_master_details)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    role_master_details = Table('role', metadata, autoload=True)
    role_master_details.c.role_type.drop()
