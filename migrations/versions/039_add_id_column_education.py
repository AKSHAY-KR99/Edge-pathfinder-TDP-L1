from sqlalchemy import *


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)
    education_details = Table('education', metadata, autoload=True)
    cand_education_id = Column('cand_education_id', String(100), nullable=True)
    cand_education_id.create(education_details)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    education_details = Table('education', metadata, autoload=True)
    education_details.c.cand_education_id.drop()
