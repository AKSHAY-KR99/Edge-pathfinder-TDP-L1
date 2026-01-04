from sqlalchemy import *


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)
    visa_details = Table('visa_details', metadata, autoload=True)
    cand_visa_id = Column('cand_visa_id', String(100), nullable=True)
    cand_visa_id.create(visa_details)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    visa_details = Table('visa_details', metadata, autoload=True)
    visa_details.c.cand_visa_id.drop()
