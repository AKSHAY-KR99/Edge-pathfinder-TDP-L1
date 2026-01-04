from migrate import *
from sqlalchemy import MetaData, Table, Index


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)
    project_candidate = Table('project_candidate', metadata, autoload=True)
    Index('proj_cand_skills_idx', project_candidate.c.skills).drop()
    Index('proj_cand_skills_idx', project_candidate.c.skills, postgresql_using='hash').create()


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    project_candidate = Table('project_candidate', metadata, autoload=True)
    Index('proj_cand_skills_idx', project_candidate.c.skills).drop()
    Index('proj_cand_skills_idx', project_candidate.c.skills).create()
