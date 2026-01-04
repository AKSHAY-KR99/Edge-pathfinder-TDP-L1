# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from migrate import *
from uuid import uuid4
from sqlalchemy import MetaData, Table, Column, String, ARRAY, Index
from sqlalchemy.dialects.postgresql import UUID


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    meta = MetaData(bind=migrate_engine)
    candidate_role_skills = Table(
        'candidate_role_skills', meta,
        Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
        Column('candidate_id', String(50), nullable=False),
        Column('title', String(128), nullable=False),
        Column('role_id', UUID(as_uuid=True), nullable=False),
        Column('skills', ARRAY(String(200)), nullable=True)
    )
    candidate_role_skills.create()
    role = Table('role', meta, autoload=True)
    candidate = Table('candidate', meta, autoload=True)
    ForeignKeyConstraint([candidate_role_skills.c.role_id], [role.c.id]).create()
    ForeignKeyConstraint([candidate_role_skills.c.candidate_id], [candidate.c.candidate_id]).create()
    Index('candidate_id_role_skills_idx', candidate_role_skills.c.candidate_id).create()
    Index('role_id_role_skills_idx', candidate_role_skills.c.role_id).create()


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    meta = MetaData(bind=migrate_engine)
    candidate_role_skills = Table('candidate_role_skills', meta, autoload=True)
    role = Table('role', meta, autoload=True)
    candidate = Table('candidate', meta, autoload=True)
    ForeignKeyConstraint([candidate_role_skills.c.role_id], [role.c.id]).drop()
    ForeignKeyConstraint([candidate_role_skills.c.candidate_id], [candidate.c.candidate_id]).drop()
    Index('candidate_id_role_skills_idx', candidate_role_skills.c.candidate_id).drop()
    Index('role_id_role_skills_idx', candidate_role_skills.c.role_id).drop()
    candidate_role_skills.drop()
