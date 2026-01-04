from sqlalchemy import *


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)
    cand_project_details = Table('project_candidate', metadata, autoload=True)
    cand_proj_id = Column('cand_proj_id', String(100), nullable=True)
    cand_proj_id.create(cand_project_details)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    cand_project_details = Table('project_candidate', metadata, autoload=True)
    cand_project_details.c.cand_proj_id.drop()

