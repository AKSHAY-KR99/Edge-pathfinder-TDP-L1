from sqlalchemy import *
from migrate import *
from sqlalchemy.dialects.postgresql import UUID


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    meta = MetaData(bind=migrate_engine)
    candidate = Table('candidate', meta, autoload=True)
    job = Table('job', meta, autoload=True)
    sub_grade = Table('sub_grade', meta, autoload=True)
    candidate_sub_grade_col = Column('sub_grade_id', UUID(as_uuid=True), ForeignKey(sub_grade.c.id), nullable=True)
    job_sub_grade_col = Column('sub_grade_id', UUID(as_uuid=True), ForeignKey(sub_grade.c.id), nullable=True)
    candidate_sub_grade_col.create(candidate)
    job_sub_grade_col.create(job)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    meta = MetaData(bind=migrate_engine)
    candidate = Table('candidate', meta, autoload=True)
    job = Table('job', meta, autoload=True)
    candidate.c.sub_grade_id.drop()
    job.c.sub_grade_id.drop()
