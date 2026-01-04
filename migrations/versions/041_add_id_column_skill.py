from sqlalchemy import *


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)
    skill_details = Table('skill', metadata, autoload=True)
    cand_skill_id = Column('cand_skill_id', String(100), nullable=True)
    cand_skill_id.create(skill_details)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    skill_details = Table('skill', metadata, autoload=True)
    skill_details.c.cand_skill_id.drop()
