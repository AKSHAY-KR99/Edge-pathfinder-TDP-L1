# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from migrate import *
from sqlalchemy import MetaData, Table, Column, Boolean


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    meta = MetaData(bind=migrate_engine)
    candidate = Table('candidate', meta, autoload=True)
    walkthrough_required = Column('walkthrough_required', Boolean)
    walkthrough_required.create(candidate)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    meta = MetaData(bind=migrate_engine)
    candidate = Table('candidate', meta, autoload=True)
    candidate.c.walkthrough_required.drop()
