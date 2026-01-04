# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import pytz
from uuid import uuid4
from migrate import *
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import MetaData, Table, Column, String, Boolean, ForeignKey

tz = pytz.timezone('Asia/Kolkata')
metadata = MetaData()

global_user = Table(
    'user_details', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('username', String(100), unique=True, nullable=False),
    Column('password', String(100), nullable=False),
    Column('active', Boolean, nullable=True),
    Column('verification', Boolean, nullable=True),
    Column('tenant_id', String(200), nullable=False),
    Column('client_id', String(100), nullable=False),
    Column('app_id', String(50), nullable=False)
)


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata.bind = migrate_engine
    global_user.create()


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata.bind = migrate_engine
    global_user.drop()
