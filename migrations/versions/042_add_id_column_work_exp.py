from sqlalchemy import *


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)
    work_experience_details = Table('work_experience', metadata, autoload=True)
    cand_work_exp_id = Column('cand_work_exp_id', String(100), nullable=True)
    cand_work_exp_id.create(work_experience_details)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    work_experience_details = Table('work_experience', metadata, autoload=True)
    work_experience_details.c.cand_work_exp_id.drop()
